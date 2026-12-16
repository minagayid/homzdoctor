"""Tests for HomzDoctor Piece 1: deterministic safety triage + synthetic intake.

Covers the Safety Engine v1 rules (including subtle emergencies that must
escalate), the fail-closed states, the intake API ownership boundaries, and
the routing of intakes into the existing doctor-review queue. No model, no
network, no real patient data — every case is synthetic.
"""

from __future__ import annotations

import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

# Isolated SQLite file for this module — the same shared path the contract
# suites use, because the application engine binds to the DATABASE_URL that
# was set when ``main`` was first imported in this process.
_db_path = Path(tempfile.gettempdir()) / "homzdoctor-contract-tests.db"
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_db_path}"
os.environ["DEBUG"] = "false"
os.environ["ENVIRONMENT"] = "test"
os.environ["SEED_DEMO_DATA"] = "false"
_db_path.unlink(missing_ok=True)

from fastapi.testclient import TestClient  # noqa: E402

from main import app  # noqa: E402
from services import safety_engine as engine  # noqa: E402
from services.safety_engine import SafetyEngineError  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]


def _symptom(key: str, name: str, onset=None, severity=None) -> dict:
    return {"key": key, "name": name, "onsetDays": onset, "severity": severity}


class SafetyEngineTests(unittest.TestCase):
    def test_chest_pain_is_emergency(self):
        result = engine.assess([_symptom("chest_pain", "chest pain", 0, 9)], {}, [], "")
        self.assertEqual(result.state, engine.EMERGENCY_NOW)
        self.assertIn("E01", [r.id for r in result.matched_rules])

    def test_arabic_chest_pain_is_emergency(self):
        result = engine.assess([_symptom("", "ألم في الصدر", 0, 8)], {}, [], "")
        self.assertEqual(result.state, engine.EMERGENCY_NOW)
        self.assertIn("E01", [r.id for r in result.matched_rules])

    def test_subtle_emergency_radiating_chest_discomfort_escalates(self):
        # "Mild" wording must not hide a radiating chest symptom.
        result = engine.assess(
            [_symptom("", "mild chest discomfort radiating to my jaw", 0, 4)], {}, [], ""
        )
        self.assertEqual(result.state, engine.EMERGENCY_NOW)
        self.assertIn("E11", [r.id for r in result.matched_rules])

    def test_subtle_emergency_slurred_speech_escalates(self):
        result = engine.assess(
            [_symptom("", "slightly slurred speech since this morning", 0, 3)], {}, [], ""
        )
        self.assertEqual(result.state, engine.EMERGENCY_NOW)
        self.assertIn("E03", [r.id for r in result.matched_rules])

    def test_subtle_emergency_fainting_escalates(self):
        result = engine.assess([_symptom("", "fainted briefly", 0, 5)], {}, [], "")
        self.assertEqual(result.state, engine.EMERGENCY_NOW)
        self.assertIn("E04", [r.id for r in result.matched_rules])

    def test_subtle_emergency_vomiting_blood_escalates(self):
        result = engine.assess([_symptom("", "vomiting blood", 0, 6)], {}, [], "")
        self.assertEqual(result.state, engine.EMERGENCY_NOW)
        self.assertIn("E05", [r.id for r in result.matched_rules])

    def test_subtle_emergency_suicidal_thoughts_escalate(self):
        result = engine.assess(
            [_symptom("", "I want to end my life", 2, 6)], {}, [], ""
        )
        self.assertEqual(result.state, engine.EMERGENCY_NOW)
        self.assertIn("E07", [r.id for r in result.matched_rules])

    def test_worst_headache_with_vomiting_is_emergency(self):
        result = engine.assess(
            [_symptom("headache", "worst headache of my life", 0, 10)],
            {},
            [],
            "vomiting since it started",
        )
        self.assertEqual(result.state, engine.EMERGENCY_NOW)
        self.assertIn("E08", [r.id for r in result.matched_rules])

    def test_difficulty_breathing_is_emergency(self):
        result = engine.assess(
            [_symptom("shortness_of_breath", "shortness of breath", 0, 8)], {}, [], ""
        )
        self.assertEqual(result.state, engine.EMERGENCY_NOW)
        self.assertIn("E02", [r.id for r in result.matched_rules])

    def test_low_oxygen_is_emergency(self):
        result = engine.assess(
            [_symptom("cough", "cough", 2, 4)], {"spo2": 90}, [], ""
        )
        self.assertEqual(result.state, engine.EMERGENCY_NOW)
        self.assertIn("V01", [r.id for r in result.matched_rules])

    def test_very_high_fever_is_emergency(self):
        result = engine.assess(
            [_symptom("fever", "fever", 1, 6)], {"temperature_c": 40.5}, [], ""
        )
        self.assertEqual(result.state, engine.EMERGENCY_NOW)
        self.assertIn("V02", [r.id for r in result.matched_rules])

    def test_dangerous_blood_pressure_is_emergency(self):
        result = engine.assess(
            [_symptom("headache", "headache", 1, 5)], {"systolic_bp": 185}, [], ""
        )
        self.assertEqual(result.state, engine.EMERGENCY_NOW)
        self.assertIn("V03", [r.id for r in result.matched_rules])

    def test_dangerous_heart_rate_is_emergency(self):
        result = engine.assess(
            [_symptom("dizziness", "dizziness", 0, 5)], {"heart_rate": 135}, [], ""
        )
        self.assertEqual(result.state, engine.EMERGENCY_NOW)
        self.assertIn("V04", [r.id for r in result.matched_rules])

    def test_fast_breathing_is_emergency(self):
        result = engine.assess(
            [_symptom("cough", "cough", 1, 5)], {"respiratory_rate": 32}, [], ""
        )
        self.assertEqual(result.state, engine.EMERGENCY_NOW)
        self.assertIn("V05", [r.id for r in result.matched_rules])

    def test_fever_three_days_is_human_review(self):
        result = engine.assess(
            [_symptom("fever", "fever", 4, 5)], {"temperature_c": 39.0}, [], ""
        )
        self.assertEqual(result.state, engine.HUMAN_REVIEW_REQUIRED)
        self.assertIn("H01", [r.id for r in result.matched_rules])

    def test_severe_pain_is_human_review(self):
        result = engine.assess(
            [_symptom("headache", "headache", 1, 8)], {}, [], ""
        )
        self.assertEqual(result.state, engine.HUMAN_REVIEW_REQUIRED)
        self.assertIn("H03", [r.id for r in result.matched_rules])

    def test_long_duration_is_human_review(self):
        result = engine.assess(
            [_symptom("cough", "cough", 10, 4)], {}, [], ""
        )
        self.assertEqual(result.state, engine.HUMAN_REVIEW_REQUIRED)
        self.assertIn("H04", [r.id for r in result.matched_rules])

    def test_risk_factor_is_human_review(self):
        result = engine.assess(
            [_symptom("sore_throat", "sore throat", 1, 3)],
            {},
            ["pregnancy"],
            "",
        )
        self.assertEqual(result.state, engine.HUMAN_REVIEW_REQUIRED)
        self.assertIn("H05", [r.id for r in result.matched_rules])

    def test_worsening_symptoms_are_human_review(self):
        result = engine.assess(
            [_symptom("cough", "cough", 2, 4)], {}, [], "it keeps getting worse"
        )
        self.assertEqual(result.state, engine.HUMAN_REVIEW_REQUIRED)
        self.assertIn("H08", [r.id for r in result.matched_rules])

    def test_mild_short_illness_is_low_risk_information_only(self):
        result = engine.assess(
            [_symptom("sore_throat", "sore throat", 1, 3)], {}, [], ""
        )
        self.assertEqual(result.state, engine.LOW_RISK_INFORMATION_ONLY)
        self.assertEqual(result.matched_rules, [])

    def test_notes_alone_never_default_to_low_risk(self):
        for note in ("follow-up visit", "زيارة متابعة"):
            result = engine.assess([], {}, [], note)
            self.assertEqual(result.state, engine.INSUFFICIENT_DATA)
            self.assertTrue(result.uncertainty)

    def test_notes_only_keep_existing_alerts(self):
        for note in ("chest pain", "ألم في الصدر"):
            self.assertEqual(engine.assess([], {}, [], note).state, engine.EMERGENCY_NOW)

    def test_empty_intake_is_insufficient_data(self):
        result = engine.assess([], {}, [], "")
        self.assertEqual(result.state, engine.INSUFFICIENT_DATA)

    def test_symptoms_without_any_detail_are_insufficient_data(self):
        # Fail-closed: a bare symptom name with no onset, severity, vitals
        # or notes cannot be judged — never a reassuring answer.
        result = engine.assess(
            [_symptom("headache", "headache", None, None)], {}, [], ""
        )
        self.assertEqual(result.state, engine.INSUFFICIENT_DATA)

    def test_broken_rule_set_raises_fail_closed(self):
        with mock.patch.object(engine, "EMERGENCY_RULES", ()):
            with self.assertRaises(SafetyEngineError):
                engine.assess([_symptom("fever", "fever", 1, 5)], {}, [], "")

    def test_every_emittable_rule_id_has_a_frontend_label(self):
        """Cross-check: the 7-language UI must label every rule the engine
        can emit (frontend/src/lib/intakeI18n.ts, keys ``rule_<ID>``)."""
        i18n_path = REPO_ROOT / "frontend" / "src" / "lib" / "intakeI18n.ts"
        self.assertTrue(i18n_path.exists(), f"missing {i18n_path}")
        text = i18n_path.read_text(encoding="utf-8")
        rule_ids = (
            [r.id for r in engine.EMERGENCY_RULES]
            + [r[0] for r in engine.VITAL_RULES]
            + [r.id for r in engine.HUMAN_REVIEW_RULES]
        )
        self.assertEqual(len(rule_ids), len(set(rule_ids)), "duplicate rule ids")
        for rule_id in rule_ids:
            self.assertIn(f"rule_{rule_id}", text, f"no frontend label for {rule_id}")


class IntakeApiTests(unittest.TestCase):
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

    def test_anonymous_intake_is_rejected(self):
        self.assertEqual(
            self.client.post("/api/v1/intake", json={"symptoms": []}).status_code, 401
        )
        self.assertEqual(self.client.get("/api/v1/intake").status_code, 401)
        self.assertEqual(self.client.get("/api/v1/intake/1").status_code, 401)

    def test_anonymous_status_is_still_401(self):
        self.assertEqual(self.client.get("/api/v1/status").status_code, 401)

    def test_sparse_intake_round_trip_without_network(self):
        headers = self._register_and_login("intake-sparse@example.test")
        for lang, urgent, ordinary in [
            ("ar", "ألم الصدر", "صداع"),
            ("en", "Chest pain", "Headache"),
        ]:
            for symptoms, vitals, rule in [
                ([_symptom("chest_pain", urgent)], {}, "E01"),
                ([], {"spo2": 90}, "V01"),
                ([_symptom("headache", ordinary)], {}, None),
            ]:
                with self.subTest(lang=lang, rule=rule):
                    # Exercise auth, real routing and persistence via in-process ASGI.
                    # Any outbound model connection would violate the intake contract.
                    with mock.patch("socket.socket.connect", side_effect=AssertionError) as connect:
                        response = self.client.post(
                            "/api/v1/intake",
                            headers=headers,
                            json={"symptoms": symptoms, "vitals": vitals, "language": lang},
                        )
                        self.assertEqual(response.status_code, 201, response.text)
                        body = response.json()
                        saved = self.client.get(
                            f"/api/v1/intake/{body['recordId']}", headers=headers,
                        )
                        self.assertEqual(saved.status_code, 200, saved.text)
                        connect.assert_not_called()
                    self.assertEqual(body["intake"]["language"], lang)
                    self.assertEqual(body["state"], "EMERGENCY_NOW" if rule else "INSUFFICIENT_DATA")
                    self.assertIs(body["emergency"], rule is not None)
                    if rule:
                        self.assertIn(rule, [r["id"] for r in body["matchedRules"]])
                        self.assertIn("123", body["emergencyGuidance"][lang])
                    else:
                        self.assertIsNone(body["emergencyGuidance"])
                    for key in ("state", "emergency", "emergencyGuidance", "matchedRules", "intake"):
                        self.assertEqual(saved.json()[key], body[key])

    def test_emergency_intake_reaches_doctor_queue_unverified(self):
        headers = self._register_and_login("intake-emergency@example.test")
        response = self.client.post(
            "/api/v1/intake",
            headers=headers,
            json={
                "symptoms": [
                    {"key": "chest_pain", "name": "chest pain", "onsetDays": 0, "severity": 9}
                ],
                "language": "en",
            },
        )
        self.assertEqual(response.status_code, 201, response.text)
        body = response.json()
        self.assertEqual(body["state"], "EMERGENCY_NOW")
        self.assertTrue(body["emergency"])
        self.assertIsNotNone(body["emergencyGuidance"])
        self.assertIn("123", body["emergencyGuidance"]["en"])
        self.assertIn("SYNTHETIC — DEMO ONLY", body["labels"])
        self.assertIn("UNVERIFIED — REQUIRES DOCTOR REVIEW", body["labels"])
        self.assertIn("UNVERIFIED", body["summary"])
        self.assertNotIn("diagnosis", body)

        record_id = body["recordId"]
        record = self.client.get(f"/api/v1/medical/records/{record_id}", headers=headers)
        self.assertEqual(record.status_code, 200, record.text)
        self.assertIsNone(record.json()["diagnosis"])
        self.assertEqual(record.json()["recordType"], "symptom_intake")
        self.assertEqual(record.json()["status"], "pending")

        doctor = self._create_doctor_and_login("intake-doctor@example.test")
        pending = self.client.get("/api/v1/doctors/records/pending", headers=doctor)
        self.assertEqual(pending.status_code, 200, pending.text)
        queued = [r for r in pending.json() if r["id"] == record_id]
        self.assertEqual(len(queued), 1, "intake must appear in the doctor-review queue")
        self.assertIn("UNVERIFIED", queued[0]["findings"])

        reviewed = self.client.post(
            f"/api/v1/doctors/review/{record_id}",
            headers=doctor,
            json={"action": "approve", "notes": "Reviewed synthetic intake."},
        )
        self.assertEqual(reviewed.status_code, 200, reviewed.text)
        self.assertEqual(reviewed.json()["status"], "approved")

    def test_low_risk_intake_is_recorded_without_diagnosis(self):
        headers = self._register_and_login("intake-lowrisk@example.test")
        response = self.client.post(
            "/api/v1/intake",
            headers=headers,
            json={
                "symptoms": [
                    {"key": "sore_throat", "name": "sore throat", "onsetDays": 1, "severity": 3}
                ],
                "language": "ar",
            },
        )
        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(response.json()["state"], "LOW_RISK_INFORMATION_ONLY")
        self.assertFalse(response.json()["emergency"])

    def test_empty_intake_is_insufficient_data_not_an_error(self):
        headers = self._register_and_login("intake-empty@example.test")
        response = self.client.post(
            "/api/v1/intake", headers=headers, json={"symptoms": [], "language": "ar"}
        )
        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(response.json()["state"], "INSUFFICIENT_DATA")

    def test_engine_fault_is_model_unavailable_not_reassuring(self):
        headers = self._register_and_login("intake-fault@example.test")
        with mock.patch(
            "api.routes.safety_assess", side_effect=SafetyEngineError("rules unavailable")
        ):
            response = self.client.post(
                "/api/v1/intake",
                headers=headers,
                json={
                    "symptoms": [
                        {"key": "fever", "name": "fever", "onsetDays": 1, "severity": 5}
                    ]
                },
            )
        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(response.json()["state"], "MODEL_UNAVAILABLE")
        self.assertIn("could not run", response.json()["guidance"]["en"])

    def test_patient_cannot_read_another_patients_intake(self):
        owner = self._register_and_login("intake-owner@example.test")
        created = self.client.post(
            "/api/v1/intake",
            headers=owner,
            json={
                "symptoms": [
                    {"key": "cough", "name": "cough", "onsetDays": 2, "severity": 4}
                ]
            },
        )
        self.assertEqual(created.status_code, 201, created.text)
        record_id = created.json()["recordId"]

        other = self._register_and_login("intake-other@example.test")
        self.assertEqual(
            self.client.get(f"/api/v1/intake/{record_id}", headers=other).status_code, 404
        )
        others_list = self.client.get("/api/v1/intake", headers=other)
        self.assertEqual(others_list.status_code, 200)
        self.assertEqual(others_list.json(), [])

    def test_patient_cannot_list_doctor_queue(self):
        headers = self._register_and_login("intake-queue-patient@example.test")
        self.assertEqual(
            self.client.get("/api/v1/doctors/records/pending", headers=headers).status_code,
            403,
        )

    def test_invalid_intake_payload_is_rejected(self):
        headers = self._register_and_login("intake-invalid@example.test")
        too_severe = self.client.post(
            "/api/v1/intake",
            headers=headers,
            json={"symptoms": [{"key": "cough", "name": "cough", "severity": 11}]},
        )
        self.assertEqual(too_severe.status_code, 422)
        unknown_risk = self.client.post(
            "/api/v1/intake",
            headers=headers,
            json={"symptoms": [], "riskFactors": ["not_a_risk_factor"]},
        )
        self.assertEqual(unknown_risk.status_code, 422)


if __name__ == "__main__":
    unittest.main()
