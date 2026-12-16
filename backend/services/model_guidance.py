"""Piece 2 — model draft guidance for HomzDoctor intake.

Calls a hosted text model through OpenRouter's OpenAI-compatible
endpoint and returns a short *draft* of general health information for
the doctor-review queue. The draft is never a diagnosis, never a
treatment decision, and never overrides the deterministic Safety Engine
v1: triage still comes only from ``services.safety_engine``.

Why OpenRouter (2026-12-04): every direct provider path hit a wall —
Hugging Face Inference Providers answers HTTP 402 for this account
(account-level billing wall), Groq key creation is blocked by
Cloudflare Turnstile in every cloud browser (and the one working Groq
key is sealed in the vault and cannot be read back into Vercel), and
Cerebras demands a payment method for ANY API access (its auto-created
Default Key is masked with no reveal control). OpenRouter's free tier
(free signup, no card) exposes an OpenAI-compatible
``/api/v1/chat/completions`` endpoint at ``https://openrouter.ai``
with the same Bearer auth and the same response shape, so the call code
is unchanged apart from the host and the model IDs. OpenRouter
strongly recommends ``HTTP-Referer`` and ``X-Title`` headers, so the
call sends them (the production URL and "HomzDoctor").

Model choice:
- Default ``openai/gpt-oss-120b:free`` — the ``:free`` suffix is the
  free variant; the paid ``openai/gpt-oss-120b`` would need credits.
  Whether OpenRouter serves it on the free tier must be verified live
  with a real chat completion on the preview deployment — a docs list
  alone is not proof.
- Fallback if OpenRouter ever stops serving it:
  ``meta-llama/llama-3.3-70b-instruct:free`` (set
  ``OPENROUTER_MEDICAL_MODEL``). Both are general instruct models, not
  medical-tuned — the prompt below already restricts the model to
  general information only, no diagnosis.

Known limit: the free tier allows 50 requests/day without credits
(20/min). That is enough for the demo, but a busy day of drafts can
hit it — a 429 then surfaces as ``model_error`` with the provider
message in ``detail``. Free-model availability can also change; if a
``:free`` model disappears, the service reports ``model_not_served``.

History (why the earlier models are gone — do not re-try them):
- Cerebras (2026-12-04): requires a payment method for ANY API
  access; Default Key masked, no reveal control. DEAD unless the
  payment requirement is lifted.
- Groq: key creation blocked by Cloudflare Turnstile in every cloud
  browser (2026-12-04); see above.
- ``google/medgemma-4b-it`` is NOT deployed by any HF Inference Provider
  (``inference: null``) and the account never accepted its gated licence.
- None of Mina's own HF models fits medical intake guidance (ELLM is
  calibration/abstention, NCBI is a genomics MLM, the patent adapter is
  patents, ProCAD is dental 3D reconstruction).
- ``inference: "warm"`` is NOT proof a model is served: the expanded
  mapping was EMPTY for ``aaditya/Llama3-OpenBioLLM-8B`` and for
  ``Qwen/Qwen2.5-7B/14B/32B-Instruct`` (and Phi-3, Mistral-7B,
  BioMistral, Meditron, Gemma-2, SmolLM2).

Failure mode is always explicit: no token, provider error or timeout all
return ``status: "unavailable"`` — never a silent fallback and never a
reassuring answer. A provider error that means "this model is not served
at all" gets the distinct reason ``model_not_served`` plus the provider
message in ``detail``, so a bad model choice is visible instead of hiding
behind generic ``model_error``. The route skips the model entirely for
``EMERGENCY_NOW`` intakes (emergency guidance already given).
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

OPENROUTER_CHAT_COMPLETIONS_URL = "https://openrouter.ai/api/v1/chat/completions"

DEFAULT_MEDICAL_MODEL = "openai/gpt-oss-120b:free"
# Fallback if OpenRouter stops serving the default on the free tier.
FALLBACK_MEDICAL_MODEL = "meta-llama/llama-3.3-70b-instruct:free"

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
    "model_not_found",
    "does not exist",
    "is not a valid model",
    "decommissioned",
    "does not support chat",
    "chat completions are not supported",
    "is not supported by",
    "not supported",
    "http 404",
    # huggingface_hub auto provider selection does next(iter(mapping)) on
    # the model's inferenceProviderMapping; an empty mapping raises
    # StopIteration, which asyncio surfaces as this RuntimeError. Kept for
    # the classifier even though the HF path is gone.
    "stopiteration",
)


def classify_provider_error(exc: Exception) -> tuple[str, str]:
    """Map a provider failure to (reason, detail).

    ``model_not_served`` means the provider does not serve this model at
    all (no deployment, unknown/decommissioned model, or chat completions
    unsupported for it) — a model choice problem, not a transient one.
    Everything else stays ``model_error``. The detail is a short, token-free
    slice of the provider message so the real cause is visible in the API
    response.
    """
    detail = str(exc)[:200].strip()
    response = getattr(exc, "response", None)
    status = getattr(response, "status_code", None) if response is not None else None
    lowered = detail.lower()
    if status == 404 or any(m in lowered for m in _NOT_SERVED_MARKERS):
        return "model_not_served", detail
    return "model_error", detail


class ModelGuidanceService:
    """Draft guidance via OpenRouter (free tier). Never raises on failure."""

    def __init__(
        self,
        token: Optional[str] = None,
        model: Optional[str] = None,
        timeout: Optional[int] = None,
        max_tokens: Optional[int] = None,
        client: Any = None,
    ) -> None:
        self.token = token if token is not None else settings.OPENROUTER_API_KEY
        self.model = model or settings.OPENROUTER_MEDICAL_MODEL or DEFAULT_MEDICAL_MODEL
        self.timeout = timeout if timeout is not None else settings.OPENROUTER_GUIDANCE_TIMEOUT
        self.max_tokens = (
            max_tokens if max_tokens is not None else settings.OPENROUTER_GUIDANCE_MAX_TOKENS
        )
        self._client = client  # injected fake in tests; None means direct HTTPS

    @property
    def configured(self) -> bool:
        return bool(self.token)

    def _openrouter_chat_completion(self, messages: List[Dict[str, str]]) -> str:
        """Call OpenRouter's OpenAI-compatible chat endpoint directly.

        Plain HTTPS, no client library. Raises ModelGuidanceUnavailable
        with the provider's status + message. OpenRouter strongly
        recommends HTTP-Referer and X-Title headers, so they are sent.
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
            OPENROUTER_CHAT_COMPLETIONS_URL,
            data=payload,
            method="POST",
            headers={
                "Authorization": f"Bearer {self.token}",
                "Content-Type": "application/json",
                "HTTP-Referer": "https://homzdoctor.vercel.app",
                "X-Title": "HomzDoctor",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", "replace")[:500]
            raise ModelGuidanceUnavailable(
                f"openrouter HTTP {exc.code}: {body}"
            ) from exc
        except urllib.error.URLError as exc:
            raise ModelGuidanceUnavailable(
                f"openrouter unreachable: {exc.reason}"
            ) from exc
        try:
            text = data["choices"][0]["message"]["content"]
        except Exception as exc:
            raise ModelGuidanceUnavailable(
                f"unexpected openrouter response: {str(data)[:200]}"
            ) from exc
        return (text or "").strip()

    def _complete(self, messages: List[Dict[str, str]]) -> str:
        # Injected client (tests) keeps the old chat_completion shape;
        # production always goes through OpenRouter directly.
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
        return self._openrouter_chat_completion(messages)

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
