"""Tests for HomzDoctor Piece 2: model draft guidance on synthetic intakes.

The model draft is a request-only add-on: it never changes the deterministic
safety state, never produces a diagnosis, and fails explicitly (unavailable)
when the model cannot be reached. No network, no token, no real patient data
— every case is synthetic and the model client is faked.
"""

from __future__ import annotations

import asyncio
import io
import json
import os
import sqlite3
import urllib.error
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

# Same isolated-DB preamble as the Piece 1 suite: the application engine
# binds to the DATABASE_URL set when ``main`` was first imported.
_db_path = Path(tempfile.gettempdir()) / "homzdoctor-contract-tests.db"
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_db_path}"
os.environ["DEBUG"] = "false"
os.environ["ENVIRONMENT"] = "test"
os.environ["SEED_DEMO_DATA"] = "false"
_db_path.unlink(missing_ok=True)

from fastapi.testclient import TestClient  # noqa: E402

from main import app  # noqa: E402
from services import model_guidance as guidance  # noqa: E402


def _symptom(key: str, name: str, onset=None, severity=None) -> dict:
    return {"key": key, "name": name, "onsetDays": onset, "severity": severity}


class _FakeChoice:
    def __init__(self, text: str) -> None:
        self.message = SimpleNamespace(content=text)


class _FakeCompletion:
    def __init__(self, text: str) -> None:
        self.choices = [_FakeChoice(text)]


class _FakeClient:
    """Stand-in for an OpenAI-compatible chat_completion client."""

    def __init__(self, text: str = "General information draft.", fail=None, sleep=0.0) -> None:
        self.text = text
        self.fail = fail
        self.sleep = sleep
        self.calls: list = []

    def chat_completion(self, **kwargs):
        self.calls.append(kwargs)
        if self.sleep:
            import time

            time.sleep(self.sleep)
        if self.fail is not None:
            raise self.fail
        return _FakeCompletion(self.text)


class ModelGuidanceServiceTests(unittest.TestCase):
    def test_prompt_states_the_guardrails_and_the_safety_state(self):
        messages = guidance.build_guidance_messages(
            intake={
                "symptoms": [_symptom("sore_throat", "sore throat", 1, 3)],
                "vitals": {},
                "riskFactors": [],
                "notes": "",
            },
            state="LOW_RISK_INFORMATION_ONLY",
            matched_rules=[],
            language="en",
        )
        system = messages[0]["content"]
        user = messages[1]["content"]
        self.assertIn("Do NOT give a diagnosis", system)
        self.assertIn("Do NOT prescribe", system)
        self.assertIn("LOW_RISK_INFORMATION_ONLY", user)
        self.assertIn("sore throat", user)
        self.assertIn("Answer in English.", user)

    def test_prompt_asks_for_the_intake_language(self):
        messages = guidance.build_guidance_messages(
            intake={"symptoms": [], "vitals": {}, "riskFactors": [], "notes": ""},
            state="INSUFFICIENT_DATA",
            matched_rules=[],
            language="ar",
        )
        self.assertIn("Answer in Arabic.", messages[1]["content"])

    def test_success_returns_ok_with_model_and_text(self):
        client = _FakeClient("Drink fluids and rest; ask your doctor.")
        service = guidance.ModelGuidanceService(
            token="test-token", model="test/model", timeout=10, client=client
        )
        result = asyncio.run(
            service.generate_draft(
                intake={"symptoms": [_symptom("cough", "cough", 2, 4)], "vitals": {}, "riskFactors": [], "notes": ""},
                state="HUMAN_REVIEW_REQUIRED",
                matched_rules=[],
            )
        )
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["model"], "test/model")
        self.assertIn("Drink fluids", result["text"])
        self.assertIn("latencyMs", result)
        self.assertEqual(len(client.calls), 1)
        self.assertEqual(client.calls[0]["model"], "test/model")
        self.assertLessEqual(client.calls[0]["max_tokens"], 400)

    def test_missing_token_is_unavailable_without_calling_a_model(self):
        client = _FakeClient()
        service = guidance.ModelGuidanceService(token="", client=client)
        result = asyncio.run(
            service.generate_draft(
                intake={"symptoms": [], "vitals": {}, "riskFactors": [], "notes": ""},
                state="LOW_RISK_INFORMATION_ONLY",
            )
        )
        self.assertEqual(result["status"], "unavailable")
        self.assertEqual(result["reason"], "model_not_configured")
        self.assertEqual(client.calls, [])

    def test_provider_error_is_unavailable(self):
        client = _FakeClient(fail=RuntimeError("provider 503"))
        service = guidance.ModelGuidanceService(token="test-token", client=client)
        result = asyncio.run(
            service.generate_draft(
                intake={"symptoms": [], "vitals": {}, "riskFactors": [], "notes": ""},
                state="LOW_RISK_INFORMATION_ONLY",
            )
        )
        self.assertEqual(result["status"], "unavailable")
        self.assertEqual(result["reason"], "model_error")
        self.assertIsNone(result["text"])
        self.assertIn("provider 503", result["detail"])

    def test_not_served_error_is_distinct_from_transient_errors(self):
        client = _FakeClient(
            fail=RuntimeError("Model is not deployed on any Inference Provider")
        )
        service = guidance.ModelGuidanceService(token="test-token", client=client)
        result = asyncio.run(
            service.generate_draft(
                intake={"symptoms": [], "vitals": {}, "riskFactors": [], "notes": ""},
                state="LOW_RISK_INFORMATION_ONLY",
            )
        )
        self.assertEqual(result["status"], "unavailable")
        self.assertEqual(result["reason"], "model_not_served")
        self.assertIn("not deployed", result["detail"])

    def test_404_provider_error_is_not_served(self):
        class _NotFoundError(RuntimeError):
            def __init__(self):
                super().__init__("404 Client Error")
                self.response = SimpleNamespace(status_code=404)

        client = _FakeClient(fail=_NotFoundError())
        service = guidance.ModelGuidanceService(token="test-token", client=client)
        result = asyncio.run(
            service.generate_draft(
                intake={"symptoms": [], "vitals": {}, "riskFactors": [], "notes": ""},
                state="LOW_RISK_INFORMATION_ONLY",
            )
        )
        self.assertEqual(result["reason"], "model_not_served")

    def test_empty_provider_mapping_is_not_served(self):
        # huggingface_hub auto selection does next(iter(mapping)) on the
        # model's inferenceProviderMapping; an empty mapping raises
        # StopIteration, which asyncio surfaces as this RuntimeError.
        client = _FakeClient(
            fail=RuntimeError(
                "StopIteration interacts badly with generators and cannot "
                "be raised into a Future"
            )
        )
        service = guidance.ModelGuidanceService(token="test-token", client=client)
        result = asyncio.run(
            service.generate_draft(
                intake={"symptoms": [], "vitals": {}, "riskFactors": [], "notes": ""},
                state="LOW_RISK_INFORMATION_ONLY",
            )
        )
        self.assertEqual(result["reason"], "model_not_served")

    def test_unsupported_provider_error_is_not_served(self):
        # Auto selection takes the FIRST provider in the mapping; if the
        # installed client does not know it (e.g. amazon-bedrock on
        # gpt-oss-20b), the call fails before any inference happens.
        client = _FakeClient(
            fail=ValueError("Provider 'amazon-bedrock' not supported.")
        )
        service = guidance.ModelGuidanceService(token="test-token", client=client)
        result = asyncio.run(
            service.generate_draft(
                intake={"symptoms": [], "vitals": {}, "riskFactors": [], "notes": ""},
                state="LOW_RISK_INFORMATION_ONLY",
            )
        )
        self.assertEqual(result["reason"], "model_not_served")

    def test_openrouter_call_returns_ok_without_a_client_library(self):
        # Production path: no injected client, plain HTTPS to OpenRouter's
        # OpenAI-compatible endpoint.
        body = json.dumps(
            {"choices": [{"message": {"content": "  General information draft. "}}]}
        ).encode()
        seen = {}

        class _Resp:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self):
                return body

        def _fake_urlopen(req, timeout=None):
            seen["url"] = req.full_url
            seen["model"] = json.loads(req.data.decode())["model"]
            seen["auth"] = req.get_header("Authorization")
            return _Resp()

        service = guidance.ModelGuidanceService(token="test-token")
        with mock.patch("urllib.request.urlopen", _fake_urlopen):
            result = asyncio.run(
                service.generate_draft(
                    intake={"symptoms": [], "vitals": {}, "riskFactors": [], "notes": ""},
                    state="LOW_RISK_INFORMATION_ONLY",
                )
            )
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["text"], "General information draft.")
        self.assertEqual(seen["url"], "https://openrouter.ai/api/v1/chat/completions")
        self.assertEqual(seen["model"], "openai/gpt-oss-120b:free")
        self.assertEqual(seen["auth"], "Bearer test-token")

    def test_openrouter_http_error_surfaces_status_in_detail(self):
        def _fail(req, timeout=None):
            raise urllib.error.HTTPError(
                req.full_url,
                429,
                "Too Many Requests",
                {},
                io.BytesIO(
                    b'{"error": {"message": "Rate limit reached", "code": "rate_limit_exceeded"}}'
                ),
            )

        service = guidance.ModelGuidanceService(token="test-token")
        with mock.patch("urllib.request.urlopen", _fail):
            result = asyncio.run(
                service.generate_draft(
                    intake={"symptoms": [], "vitals": {}, "riskFactors": [], "notes": ""},
                    state="LOW_RISK_INFORMATION_ONLY",
                )
            )
        self.assertEqual(result["status"], "unavailable")
        self.assertEqual(result["reason"], "model_error")
        self.assertIn("429", result["detail"])

    def test_openrouter_404_is_not_served(self):
        def _fail(req, timeout=None):
            raise urllib.error.HTTPError(
                req.full_url,
                404,
                "Not Found",
                {},
                io.BytesIO(
                    b'{"error": {"message": "The model `openai/gpt-oss-120b:free` does not exist", "code": "model_not_found"}}'
                ),
            )

        service = guidance.ModelGuidanceService(token="test-token")
        with mock.patch("urllib.request.urlopen", _fail):
            result = asyncio.run(
                service.generate_draft(
                    intake={"symptoms": [], "vitals": {}, "riskFactors": [], "notes": ""},
                    state="LOW_RISK_INFORMATION_ONLY",
                )
            )
        self.assertEqual(result["reason"], "model_not_served")

    def test_openrouter_model_not_found_message_is_not_served(self):
        client = _FakeClient(
            fail=RuntimeError(
                "The model `openai/gpt-oss-120b:free` does not exist (model_not_found)"
            )
        )
        service = guidance.ModelGuidanceService(token="test-token", client=client)
        result = asyncio.run(
            service.generate_draft(
                intake={"symptoms": [], "vitals": {}, "riskFactors": [], "notes": ""},
                state="LOW_RISK_INFORMATION_ONLY",
            )
        )
        self.assertEqual(result["reason"], "model_not_served")

    def test_openrouter_401_invalid_key_is_model_error(self):
        def _fail(req, timeout=None):
            raise urllib.error.HTTPError(
                req.full_url,
                401,
                "Unauthorized",
                {},
                io.BytesIO(
                    b'{"error": {"message": "Invalid API Key", "code": "invalid_api_key"}}'
                ),
            )

        service = guidance.ModelGuidanceService(token="bad-token")
        with mock.patch("urllib.request.urlopen", _fail):
            result = asyncio.run(
                service.generate_draft(
                    intake={"symptoms": [], "vitals": {}, "riskFactors": [], "notes": ""},
                    state="LOW_RISK_INFORMATION_ONLY",
                )
            )
        self.assertEqual(result["status"], "unavailable")
        self.assertEqual(result["reason"], "model_error")
        self.assertIn("401", result["detail"])

    def test_default_model_is_a_served_chat_model(self):
        # The default must be a model OpenRouter serves on the free tier:
        # openai/gpt-oss-120b:free (the ":free" suffix is the free
        # variant; the paid ID without it needs credits). Verify live
        # with a real chat completion — a docs list alone is not proof
        # (the HF round taught that `inference: "warm"` is not proof of
        # serving either).
        service = guidance.ModelGuidanceService(token="test-token", client=_FakeClient())
        self.assertEqual(service.model, "openai/gpt-oss-120b:free")

    def test_fallback_model_is_a_served_openrouter_model(self):
        # The built-in fallback must be a free model OpenRouter serves:
        # meta-llama/llama-3.3-70b-instruct:free.
        self.assertEqual(
            guidance.FALLBACK_MEDICAL_MODEL, "meta-llama/llama-3.3-70b-instruct:free"
        )

    def test_timeout_is_unavailable(self):
        client = _FakeClient(sleep=2.0)
        service = guidance.ModelGuidanceService(token="test-token", timeout=1, client=client)
        result = asyncio.run(
            service.generate_draft(
                intake={"symptoms": [], "vitals": {}, "riskFactors": [], "notes": ""},
                state="LOW_RISK_INFORMATION_ONLY",
            )
        )
        self.assertEqual(result["status"], "unavailable")
        self.assertEqual(result["reason"], "model_timeout")

    def test_empty_response_is_unavailable(self):
        client = _FakeClient(text="   ")
        service = guidance.ModelGuidanceService(token="test-token", client=client)
        result = asyncio.run(
            service.generate_draft(
                intake={"symptoms": [], "vitals": {}, "riskFactors": [], "notes": ""},
                state="LOW_RISK_INFORMATION_ONLY",
            )
        )
        self.assertEqual(result["status"], "unavailable")
        self.assertEqual(result["reason"], "model_empty_response")


class ModelDraftApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client_context = TestClient(app)
        cls.client = cls.client_context.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.client_context.__exit__(None, None, None)
        try:
            _db_path.unlink()
        except FileNotFoundError:
            pass

    def _register_and_login(self, email: str) -> dict[str, str]:
        registered = self.client.post(
            "/api/v1/auth/register",
            json={"email": email, "fullName": "Synthetic Patient", "password": "patient-password"},
        )
        self.assertEqual(registered.status_code, 201, registered.text)
        login = self.client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": "patient-password"},
        )
        self.assertEqual(login.status_code, 200, login.text)
        return {"Authorization": f"Bearer {login.json()['access_token']}"}

    def _create_doctor_and_login(self, email: str) -> dict[str, str]:
        from core.security import hash_password

        with sqlite3.connect(_db_path) as db:
            db.execute(
                """INSERT INTO users (email, hashed_password, full_name, role, is_active)
                   VALUES (?, ?, ?, ?, ?)""",
                (email, hash_password("doctor-test-password"), "Review Doctor", "doctor", 1),
            )
        login = self.client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": "doctor-test-password"},
        )
        self.assertEqual(login.status_code, 200, login.text)
        return {"Authorization": f"Bearer {login.json()['access_token']}"}

    def _submit_intake(self, headers, symptoms, language="en"):
        response = self.client.post(
            "/api/v1/intake",
            headers=headers,
            json={"symptoms": symptoms, "language": language},
        )
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    def test_anonymous_model_draft_is_rejected(self):
        self.assertEqual(
            self.client.post("/api/v1/intake/1/model-draft").status_code, 401
        )

    def test_unconfigured_model_is_explicitly_unavailable(self):
        headers = self._register_and_login("draft-unconfigured@example.test")
        created = self._submit_intake(
            headers, [_symptom("sore_throat", "sore throat", 1, 3)], language="ar"
        )
        self.assertEqual(created["modelDraft"]["status"], "not_requested")
        response = self.client.post(
            f"/api/v1/intake/{created['recordId']}/model-draft", headers=headers
        )
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(body["modelDraft"]["status"], "unavailable")
        self.assertEqual(body["modelDraft"]["reason"], "model_not_configured")
        self.assertEqual(body["state"], "LOW_RISK_INFORMATION_ONLY")
        self.assertNotIn("AI DRAFT GUIDANCE", body["summary"])

        stored = self.client.get(f"/api/v1/intake/{created['recordId']}", headers=headers)
        self.assertEqual(stored.json()["modelDraft"]["status"], "unavailable")

    def test_emergency_intake_skips_the_model_entirely(self):
        headers = self._register_and_login("draft-emergency@example.test")
        created = self._submit_intake(
            headers, [_symptom("chest_pain", "chest pain", 0, 9)]
        )
        self.assertEqual(created["state"], "EMERGENCY_NOW")
        with mock.patch(
            "api.routes.get_model_guidance_service",
            side_effect=AssertionError("model must not be called for emergencies"),
        ):
            response = self.client.post(
                f"/api/v1/intake/{created['recordId']}/model-draft", headers=headers
            )
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(body["modelDraft"]["status"], "skipped")
        self.assertEqual(body["modelDraft"]["reason"], "emergency_state")
        self.assertEqual(body["state"], "EMERGENCY_NOW")

    def test_mocked_draft_is_stored_labelled_and_state_unchanged(self):
        headers = self._register_and_login("draft-mocked@example.test")

        class _FakeService:
            async def generate_draft(self, **kwargs):
                return {
                    "status": "ok",
                    "model": "test/model",
                    "text": "General information draft for the doctor to check.",
                    "reason": None,
                    "latencyMs": 42,
                }

        created = self._submit_intake(
            headers, [_symptom("headache", "headache", 1, 8)], language="en"
        )
        self.assertEqual(created["state"], "HUMAN_REVIEW_REQUIRED")
        with mock.patch(
            "api.routes.get_model_guidance_service", return_value=_FakeService()
        ):
            first = self.client.post(
                f"/api/v1/intake/{created['recordId']}/model-draft", headers=headers
            )
            second = self.client.post(
                f"/api/v1/intake/{created['recordId']}/model-draft", headers=headers
            )
        self.assertEqual(first.status_code, 200, first.text)
        body = first.json()
        self.assertEqual(body["modelDraft"]["status"], "ok")
        self.assertEqual(body["modelDraft"]["model"], "test/model")
        self.assertEqual(body["state"], "HUMAN_REVIEW_REQUIRED")
        self.assertIn("AI DRAFT GUIDANCE (UNVERIFIED", body["summary"])
        self.assertIn("General information draft", body["summary"])
        self.assertIn("not a diagnosis", body["summary"])
        # Re-requesting replaces the section instead of duplicating it.
        self.assertEqual(second.json()["summary"].count("AI DRAFT GUIDANCE"), 1)

        doctor = self._create_doctor_and_login("draft-doctor@example.test")
        pending = self.client.get("/api/v1/doctors/records/pending", headers=doctor)
        queued = [r for r in pending.json() if r["id"] == created["recordId"]]
        self.assertEqual(len(queued), 1)
        self.assertIn("General information draft", queued[0]["findings"])

    def test_other_patient_cannot_request_a_draft(self):
        owner = self._register_and_login("draft-owner@example.test")
        created = self._submit_intake(
            owner, [_symptom("cough", "cough", 2, 4)]
        )
        other = self._register_and_login("draft-other@example.test")
        self.assertEqual(
            self.client.post(
                f"/api/v1/intake/{created['recordId']}/model-draft", headers=other
            ).status_code,
            404,
        )

    def test_doctor_can_request_a_draft(self):
        owner = self._register_and_login("draft-doctor-owner@example.test")
        created = self._submit_intake(
            owner, [_symptom("headache", "headache", 1, 5)]
        )
        doctor = self._create_doctor_and_login("draft-doctor-req@example.test")
        response = self.client.post(
            f"/api/v1/intake/{created['recordId']}/model-draft", headers=doctor
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertIn(response.json()["modelDraft"]["status"], ("ok", "unavailable"))

    def test_missing_intake_is_404(self):
        headers = self._register_and_login("draft-missing@example.test")
        self.assertEqual(
            self.client.post("/api/v1/intake/999999/model-draft", headers=headers).status_code,
            404,
        )


if __name__ == "__main__":
    unittest.main()
