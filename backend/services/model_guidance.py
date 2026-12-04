"""Piece 2 — model draft guidance for HomzDoctor intake.

Calls a hosted medical-tuned text model through Hugging Face Inference
Providers and returns a short *draft* of general health information for the
doctor-review queue. The draft is never a diagnosis, never a treatment
decision, and never overrides the deterministic Safety Engine v1: triage
still comes only from ``services.safety_engine``.

Model choice (verified 2026-12-04 against the live HF API, using the
expanded ``inferenceProviderMapping`` — the field huggingface_hub's auto
provider selection actually reads):
- ``google/medgemma-4b-it`` is NOT deployed by any Inference Provider
  (``inference: null``) and Mina's account has not accepted its gated
  licence (file resolve → 403). It cannot run hosted, free or otherwise,
  without a self-hosted GPU — out of scope.
- None of Mina's own models fits medical intake guidance (ELLM is a
  calibration/abstention model, NCBI is a genomics MLM, the patent adapter
  is patents, ProCAD is dental 3D reconstruction).
- ``inference: "warm"`` is NOT proof a model is served: the expanded
  mapping is EMPTY for ``aaditya/Llama3-OpenBioLLM-8B`` and for
  ``Qwen/Qwen2.5-7B/14B/32B-Instruct`` (and for Phi-3, Mistral-7B,
  BioMistral, Meditron, Gemma-2, SmolLM2). With an empty mapping,
  huggingface_hub's auto selection does ``next(iter(mapping))`` and raises
  ``StopIteration`` — that is the 0.6 s ``model_error`` both earlier live
  tests hit. (The earlier chat-template theory was wrong.)
- Even a NON-EMPTY mapping is not enough: auto selection takes the FIRST
  provider in the mapping, and the installed client (huggingface_hub
  0.36.2) only supports 20 providers — it does NOT know amazon-bedrock,
  coreweave, deepinfra, parasail or primeintellect. ``openai/gpt-oss-20b``
  (five live providers) failed live for exactly this reason: auto picked
  amazon-bedrock first and the client raised ``Provider 'amazon-bedrock'
  not supported``. The client must therefore be given an EXPLICIT provider
  that is both live for the model and supported by the installed client.
- Llama-3.1/3.2/3.3-Instruct DO have live providers — but the account has
  NOT accepted the Llama licence (file resolve → 403), so they are
  unusable until Mina accepts it on huggingface.co.
- The default is therefore ``openai/gpt-oss-120b``: ungated (Apache-2.0),
  live on ten conversational providers (amazon-bedrock, baseten,
  cerebras, coreweave, deepinfra, digitalocean, nebius, parasail,
  primeintellect, together), verified 2026-12-04. It is a general
  instruct model, not medical-tuned — the prompt below already restricts
  it to general information only, no diagnosis.
- The call goes DIRECTLY to the router's OpenAI-compatible endpoint
  (``https://router.huggingface.co/v1/chat/completions``) over plain
  HTTPS with the HF token; the router auto-selects a healthy provider
  from the model's live mapping. The installed huggingface_hub 0.36.2
  is NOT used for this call: it builds stale ``/{provider}`` router
  URLs (``https://router.huggingface.co/together/...``) that the live
  router rejects ("Direct requests to /together are no longer
  supported"), and its auto selection is broken as described above.

Failure mode is always explicit: no token, router error, provider error
or timeout all return ``status: "unavailable"`` — never a silent fallback
and never a reassuring answer. A provider error that means "this model is
not served at all" gets the distinct reason ``model_not_served`` plus the
provider message in ``detail``, so a bad model choice is visible instead
of hiding behind generic ``model_error``. The route skips the model
entirely for ``EMERGENCY_NOW`` intakes (emergency guidance already given).
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional

from core.config import settings

logger = logging.getLogger(__name__)

DEFAULT_MEDICAL_MODEL = "openai/gpt-oss-120b"

LANGUAGE_NAMES = {
    "en": "English",
    "ar": "Arabic",
    "es": "Spanish",
    "de": "German",
    "ru": "Russian",
    "zh": "Chinese (Simplified)",
    "hi": "Hindi",
}

_SYSTEM_PROMPT = (
    "You are a medical information assistant helping a clinician prepare for "
    "a consultation. Provide general health information ONLY.\n"
    "Strict rules:\n"
    "- Do NOT give a diagnosis and do NOT name a specific disease as the "
    "patient's condition.\n"
    "- Do NOT prescribe medication, give dosages, or recommend a specific "
    "treatment plan.\n"
    "- Do NOT contradict the safety triage state given below.\n"
    "Write at most 250 words, in four short parts: (1) general information "
    "about the reported symptoms, (2) general self-care information with a "
    "note to confirm it with the doctor, (3) questions the patient may want "
    "to ask the doctor, (4) warning signs that mean seek care urgently."
)


def build_guidance_messages(
    *,
    intake: Dict[str, Any],
    state: str,
    matched_rules: List[Dict[str, Any]],
    language: str = "en",
) -> List[Dict[str, str]]:
    """Build the chat messages for a draft, from intake facts only.

    The model sees only what the patient reported plus the deterministic
    safety state. It never sees other patients' data and is never asked to
    judge risk — that is the safety engine's job.
    """
    lang_name = LANGUAGE_NAMES.get(language, "English")
    symptoms = intake.get("symptoms") or []
    symptom_lines = []
    for symptom in symptoms[:20]:
        name = symptom.get("name") or symptom.get("key") or "unspecified symptom"
        onset = symptom.get("onsetDays")
        severity = symptom.get("severity")
        detail = f"- {name}"
        if onset is not None:
            detail += f", onset {onset:g} days ago"
        if severity is not None:
            detail += f", severity {severity}/10"
        symptom_lines.append(detail)
    vitals = {k: v for k, v in (intake.get("vitals") or {}).items() if v is not None}
    risk_factors = intake.get("riskFactors") or []
    notes = (intake.get("notes") or "").strip()[:1000]
    rules = "; ".join(
        f"{r.get('id', '?')} — {r.get('labelEn', '')}" for r in (matched_rules or [])
    ) or "none"

    user_text = (
        f"Patient-reported intake (synthetic demo case).\n"
        f"Safety triage state (deterministic engine, do not re-judge): {state}\n"
        f"Matched safety rules: {rules}\n"
        f"Symptoms:\n" + ("\n".join(symptom_lines) if symptom_lines else "- none reported")
        + "\n"
        f"Vitals reported: "
        + (", ".join(f"{k}={v}" for k, v in vitals.items()) if vitals else "none")
        + "\n"
        f"Risk factors: " + (", ".join(risk_factors) if risk_factors else "none reported")
        + "\n"
        f"Patient notes: {notes if notes else 'none'}\n"
        f"Answer in {lang_name}."
    )
    return [
        {"role": "system", "content": _SYSTEM_PROMPT},
        {"role": "user", "content": user_text},
    ]


class ModelGuidanceUnavailable(Exception):
    """Raised when no draft can be produced; callers map it to unavailable."""


_NOT_SERVED_MARKERS = (
    "not deployed",
    "no inference provider",
    "not served",
    "model not found",
    "does not support chat",
    "chat completions are not supported",
    "is not supported by",
    "not supported",
    "http 404",
    # huggingface_hub auto provider selection does next(iter(mapping)) on
    # the model's inferenceProviderMapping; an empty mapping raises
    # StopIteration, which asyncio surfaces as this RuntimeError.
    "stopiteration",
)


def classify_provider_error(exc: Exception) -> tuple[str, str]:
    """Map a provider failure to (reason, detail).

    ``model_not_served`` means the provider does not serve this model at
    all (no deployment, or chat completions unsupported for it) — a model
    choice problem, not a transient one. Everything else stays
    ``model_error``. The detail is a short, token-free slice of the
    provider message so the real cause is visible in the API response.
    """
    detail = str(exc)[:200].strip()
    response = getattr(exc, "response", None)
    status = getattr(response, "status_code", None) if response is not None else None
    lowered = detail.lower()
    if status == 404 or any(m in lowered for m in _NOT_SERVED_MARKERS):
        return "model_not_served", detail
    return "model_error", detail


class ModelGuidanceService:
    """Draft guidance via HF Inference Providers. Never raises on failure."""

    def __init__(
        self,
        token: Optional[str] = None,
        model: Optional[str] = None,
        timeout: Optional[int] = None,
        max_tokens: Optional[int] = None,
        client: Any = None,
    ) -> None:
        self.token = token if token is not None else settings.HF_TOKEN
        self.model = model or settings.HF_MEDICAL_MODEL or DEFAULT_MEDICAL_MODEL
        self.timeout = timeout if timeout is not None else settings.HF_GUIDANCE_TIMEOUT
        self.max_tokens = (
            max_tokens if max_tokens is not None else settings.HF_GUIDANCE_MAX_TOKENS
        )
        self._client = client  # injected fake in tests; None means build lazily

    @property
    def configured(self) -> bool:
        return bool(self.token)

    def _router_chat_completion(self, messages: List[Dict[str, str]]) -> str:
        """Call the HF router's OpenAI-compatible endpoint directly.

        Plain HTTPS, no huggingface_hub: the installed 0.36.2 builds stale
        ``/{provider}`` router URLs that the live router rejects. The router
        auto-selects a healthy provider from the model's live mapping.
        Raises ModelGuidanceUnavailable with the router's status + message.
        """
        payload = json.dumps(
            {
                "model": self.model,
                "messages": messages,
                "max_tokens": self.max_tokens,
                "temperature": 0.2,
                "top_p": 0.9,
                "stream": False,
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            "https://router.huggingface.co/v1/chat/completions",
            data=payload,
            method="POST",
            headers={
                "Authorization": f"Bearer {self.token}",
                "Content-Type": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", "replace")[:500]
            raise ModelGuidanceUnavailable(
                f"router HTTP {exc.code}: {body}"
            ) from exc
        except urllib.error.URLError as exc:
            raise ModelGuidanceUnavailable(
                f"router unreachable: {exc.reason}"
            ) from exc
        try:
            text = data["choices"][0]["message"]["content"]
        except Exception as exc:
            raise ModelGuidanceUnavailable(
                f"unexpected router response: {str(data)[:200]}"
            ) from exc
        return (text or "").strip()

    def _complete(self, messages: List[Dict[str, str]]) -> str:
        # Injected client (tests) keeps the old chat_completion shape;
        # production always goes through the router directly.
        if self._client is not None:
            completion = self._client.chat_completion(
                model=self.model,
                messages=messages,
                max_tokens=self.max_tokens,
                temperature=0.2,
                top_p=0.9,
            )
            try:
                text = completion.choices[0].message.content
            except Exception:
                text = str(completion)
            return (text or "").strip()
        return self._router_chat_completion(messages)

    async def generate_draft(
        self,
        *,
        intake: Dict[str, Any],
        state: str,
        matched_rules: Optional[List[Dict[str, Any]]] = None,
        language: str = "en",
    ) -> Dict[str, Any]:
        """Return a draft dict. Status is 'ok' or 'unavailable' — never raises."""
        if not self.configured:
            return {
                "status": "unavailable",
                "model": self.model,
                "text": None,
                "reason": "model_not_configured",
            }
        messages = build_guidance_messages(
            intake=intake,
            state=state,
            matched_rules=matched_rules or [],
            language=language,
        )
        started = time.monotonic()
        try:
            text = await asyncio.wait_for(
                asyncio.to_thread(self._complete, messages),
                timeout=self.timeout,
            )
        except asyncio.TimeoutError:
            logger.warning("model draft timed out after %ss", self.timeout)
            return {
                "status": "unavailable",
                "model": self.model,
                "text": None,
                "reason": "model_timeout",
                "detail": f"no completion within {self.timeout}s",
            }
        except Exception as exc:
            reason, detail = classify_provider_error(exc)
            logger.warning("model draft failed (%s): %s", reason, exc)
            return {
                "status": "unavailable",
                "model": self.model,
                "text": None,
                "reason": reason,
                "detail": detail,
            }
        if not text:
            return {
                "status": "unavailable",
                "model": self.model,
                "text": None,
                "reason": "model_empty_response",
                "detail": "provider returned an empty completion",
            }
        return {
            "status": "ok",
            "model": self.model,
            "text": text,
            "reason": None,
            "latencyMs": int((time.monotonic() - started) * 1000),
        }


_service_singleton: Optional[ModelGuidanceService] = None


def get_model_guidance_service() -> ModelGuidanceService:
    global _service_singleton
    if _service_singleton is None:
        _service_singleton = ModelGuidanceService()
    return _service_singleton
