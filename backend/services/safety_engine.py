"""Deterministic Clinical Safety Engine v1 — HomzDoctor Piece 1.

Pure, dependency-free red-flag triage. No model, no LLM, no confidence
scores: the output state comes only from versioned, auditable rules applied
to what the patient reported.

Blueprint safety states (exactly these five, nothing else):

- ``EMERGENCY_NOW`` — seek emergency services immediately, never a queue.
- ``HUMAN_REVIEW_REQUIRED`` — a clinician must review before any next step.
- ``LOW_RISK_INFORMATION_ONLY`` — information only; still doctor-reviewed,
  never a diagnosis and never a treatment recommendation.
- ``INSUFFICIENT_DATA`` — fail-closed: not enough usable detail to judge.
- ``MODEL_UNAVAILABLE`` — the engine itself could not run; never a
  reassuring answer. Returned by the caller when :func:`assess` raises.

Rules are matched against canonical symptom keys (sent by the intake form),
the patient's own symptom words, and the free-text notes — in English and
Arabic. A rule that fires is reported by id so the clinician summary and the
frontend can show exactly which rule fired, in the patient's language.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

ENGINE_VERSION = "1.0.1"

EMERGENCY_NOW = "EMERGENCY_NOW"
HUMAN_REVIEW_REQUIRED = "HUMAN_REVIEW_REQUIRED"
LOW_RISK_INFORMATION_ONLY = "LOW_RISK_INFORMATION_ONLY"
INSUFFICIENT_DATA = "INSUFFICIENT_DATA"
MODEL_UNAVAILABLE = "MODEL_UNAVAILABLE"

SAFETY_STATES = (
    EMERGENCY_NOW,
    HUMAN_REVIEW_REQUIRED,
    LOW_RISK_INFORMATION_ONLY,
    INSUFFICIENT_DATA,
    MODEL_UNAVAILABLE,
)

# ---------------------------------------------------------------------------
# Text normalisation (English + Arabic keyword matching)
# ---------------------------------------------------------------------------

_AR_DIACRITICS = re.compile(r"[\u064b-\u0652\u0640]")
_AR_ALEF = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ة": "ه", "ى": "ي"})


def _normalize(text: str) -> str:
    """Lowercase, strip accents/diacritics, unify Arabic letter forms."""
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = _AR_DIACRITICS.sub("", text)
    text = text.translate(_AR_ALEF)
    return re.sub(r"\s+", " ", text.lower()).strip()


def _contains(haystack: str, needle: str) -> bool:
    return _normalize(needle) in _normalize(haystack)


# ---------------------------------------------------------------------------
# Rules
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Rule:
    """One deterministic red-flag rule."""

    id: str
    state: str
    label_en: str
    label_ar: str
    # Canonical symptom keys (frontend checklist ids) that trigger this rule.
    keys: tuple[str, ...] = ()
    # Free-text keywords (English / Arabic) matched against symptom names
    # and the patient's notes.
    keywords: tuple[str, ...] = ()


# Emergency rules — any single match escalates to EMERGENCY_NOW.
EMERGENCY_RULES: tuple[Rule, ...] = (
    Rule(
        "E01", EMERGENCY_NOW, "Chest pain or pressure", "ألم أو ضغط في الصدر",
        keys=("chest_pain",),
        keywords=(
            "chest pain", "chest pressure", "pressure in chest", "crushing chest",
            "chest discomfort", "discomfort in chest",
            "الم في الصدر", "ألم في الصدر", "ضغط في الصدر", "الم الصدر",
        ),
    ),
    Rule(
        "E02", EMERGENCY_NOW, "Difficulty breathing", "صعوبة في التنفس",
        keys=("shortness_of_breath",),
        keywords=(
            "difficulty breathing", "shortness of breath", "can't breathe",
            "cannot breathe", "trouble breathing", "gasping for air",
            "ضيق تنفس", "صعوبه في التنفس", "صعوبة في التنفس", "لا استطيع التنفس",
            "اختناق",
        ),
    ),
    Rule(
        "E03", EMERGENCY_NOW, "Possible stroke signs", "علامات محتملة لجلطة دماغية",
        keywords=(
            "slurred speech", "face droop", "face drooping", "one-sided weakness",
            "one side weak", "sudden weakness on one side", "numbness on one side",
            "sudden vision loss", "sudden loss of vision",
            "تلعثم", "تدلي الوجه", "ضعف في جانب واحد", "تنميل في جانب واحد",
            "فقدان مفاجئ للرؤيه", "فقدان مفاجئ للرؤية",
        ),
    ),
    Rule(
        "E04", EMERGENCY_NOW, "Loss of consciousness, fainting or seizure",
        "فقدان الوعي أو الإغماء أو التشنج",
        keywords=(
            "loss of consciousness", "lost consciousness", "passed out",
            "fainted", "fainting", "blacked out", "unresponsive", "seizure",
            "convulsion", "fit",
            "فقدان الوعي", "اغماء", "إغماء", "فقد الوعي", "تشنج", "نوبه صرع",
            "نوبة صرع", "غير مستجيب",
        ),
    ),
    Rule(
        "E05", EMERGENCY_NOW, "Severe bleeding, or vomiting / coughing blood",
        "نزيف شديد أو قيء دم أو سعال مصحوب بدم",
        keywords=(
            "severe bleeding", "heavy bleeding", "bleeding heavily",
            "vomiting blood", "vomit blood", "coughing blood", "coughing up blood",
            "blood in vomit",
            "نزيف شديد", "قيء دم", "سعال دم", "بصق دم", "نزيف حاد",
        ),
    ),
    Rule(
        "E06", EMERGENCY_NOW, "Severe allergic reaction",
        "رد فعل تحسسي شديد",
        keywords=(
            "anaphylaxis", "throat closing", "throat swelling",
            "face swelling", "lip swelling", "tongue swelling",
            "swelling of the face", "swelling of the lips",
            "تورم الوجه", "تورم الشفاه", "تورم اللسان", "حساسيه شديده",
            "حساسية شديدة", "تضيق الحلق", "صدمه تحسسيه", "صدمة تحسسية",
        ),
    ),
    Rule(
        "E07", EMERGENCY_NOW, "Thoughts of suicide or self-harm",
        "أفكار انتحارية أو إيذاء النفس",
        keywords=(
            "suicidal", "suicide", "kill myself", "end my life", "self-harm",
            "self harm", "hurt myself", "harm myself",
            "انتحار", "افكار انتحاريه", "أفكار انتحارية", "ايذاء النفس",
            "إيذاء النفس", "اقتل نفسي",
        ),
    ),
    Rule(
        "E08", EMERGENCY_NOW, "Worst-ever headache with vomiting or neurological signs",
        "أسوأ صداع على الإطلاق مع قيء أو أعراض عصبية",
        keywords=(
            "worst headache", "worst headache of my life", "thunderclap headache",
            "sudden severe headache",
            "اسوا صداع", "أسوأ صداع", "صداع شديد مفاجئ",
        ),
    ),
    Rule(
        "E09", EMERGENCY_NOW, "Severe abdominal pain with a rigid abdomen",
        "ألم شديد في البطن مع بطن متحجرة",
        keywords=(
            "rigid abdomen", "abdomen rigid", "board-like abdomen",
            "severe abdominal pain",
            "بطن متحجره", "بطن متحجرة", "الم بطن شديد", "ألم بطن شديد",
        ),
    ),
    Rule(
        "E10", EMERGENCY_NOW, "High fever with stiff neck or non-fading rash",
        "حمى شديدة مع تيبس الرقبة أو طفح لا يختفي",
        keywords=(
            "stiff neck", "neck stiffness", "rash that doesn't fade",
            "rash that doesnt fade", "non-blanching rash",
            "تيبس الرقبه", "تيبس الرقبة", "طفح لا يختفي",
        ),
    ),
    Rule(
        "E11", EMERGENCY_NOW, "Chest pain spreading to arm, jaw or back",
        "ألم صدر يمتد إلى الذراع أو الفك أو الظهر",
        keywords=(
            "radiating to arm", "radiating to my arm", "radiating to jaw",
            "radiating to my jaw", "radiating to back", "radiating to my back",
            "radiates to my arm", "radiates to the arm", "radiates to my jaw",
            "radiates to my back", "pain in chest and arm", "chest pain and jaw",
            "spreading to my arm", "spreading to my jaw",
            "يمتد الي الذراع", "يمتد إلى الذراع", "يمتد للفك",
        ),
    ),
)

# Vital-sign thresholds that on their own mean EMERGENCY_NOW.
# Each entry: (rule id, label_en, label_ar, field, predicate).
VITAL_RULES: tuple[tuple[str, str, str, str, object], ...] = (
    ("V01", "Very low blood oxygen", "انخفاض شديد في أكسجين الدم", "spo2",
     lambda v: v < 92),
    ("V02", "Very high fever", "حمى شديدة جداً", "temperature_c",
     lambda v: v >= 40.0),
    ("V03", "Dangerous blood pressure", "ضغط دم خطير", "systolic_bp",
     lambda v: v >= 180 or v <= 90),
    ("V04", "Dangerous heart rate", "معدل نبض خطير", "heart_rate",
     lambda v: v >= 130 or v <= 40),
    ("V05", "Very fast breathing", "تنفس سريع جداً", "respiratory_rate",
     lambda v: v >= 30),
)

# Human-review rules — a clinician must review before any next step.
HUMAN_REVIEW_RULES: tuple[Rule, ...] = (
    Rule(
        "H01", HUMAN_REVIEW_REQUIRED, "Fever of 38.5°C or more for 3+ days",
        "حمى 38.5 درجة أو أكثر لمدة 3 أيام أو أكثر",
        keywords=("fever for 3 days", "fever 3 days", "حمى منذ 3 ايام"),
    ),
    Rule(
        "H02", HUMAN_REVIEW_REQUIRED, "Persistent vomiting, diarrhoea or dehydration",
        "قيء أو إسهال مستمر أو علامات جفاف",
        keys=("vomiting", "diarrhoea"),
        keywords=(
            "persistent vomiting", "vomiting for more than a day",
            "diarrhoea for more than a day", "dehydrated", "dehydration",
            "قيء مستمر", "اسهال مستمر", "إسهال مستمر", "جفاف",
        ),
    ),
    Rule(
        "H03", HUMAN_REVIEW_REQUIRED, "Severe pain (7/10 or more)",
        "ألم شديد (7 من 10 أو أكثر)",
    ),
    Rule(
        "H04", HUMAN_REVIEW_REQUIRED, "Symptoms lasting more than 7 days",
        "أعراض مستمرة لأكثر من 7 أيام",
    ),
    Rule(
        "H05", HUMAN_REVIEW_REQUIRED, "Symptom reported with a risk factor",
        "عرض مع عامل خطر (حمل، سكري، قلب، مناعة، عمر)",
    ),
    Rule(
        "H06", HUMAN_REVIEW_REQUIRED, "Persistent cough or wheeze for 2+ weeks",
        "سعال أو أزيز مستمر لأسبوعين أو أكثر",
        keys=("cough",),
        keywords=("wheezing", "wheeze", "ازيز", "أزيز", "صفير في الصدر"),
    ),
    Rule(
        "H07", HUMAN_REVIEW_REQUIRED, "Unexplained weight loss, lump, or blood in urine/stool",
        "فقدان وزن غير مبرر أو كتلة أو دم في البول أو البراز",
        keywords=(
            "unexplained weight loss", "losing weight without trying",
            "blood in urine", "blood in stool", "bloody stool", "lump that won't go",
            "فقدان وزن غير مبرر", "دم في البول", "دم في البراز",
        ),
    ),
    Rule(
        "H08", HUMAN_REVIEW_REQUIRED, "Symptoms getting worse",
        "الأعراض تزداد سوءاً",
        keywords=(
            "getting worse", "worsening", "worse than before", "keeps getting worse",
            "تزداد سوءا", "تزداد سوءاً", "تسوء", "اسوا من قبل", "أسوأ من قبل",
        ),
    ),
    Rule(
        "H09", HUMAN_REVIEW_REQUIRED, "Several symptoms lasting more than 3 days",
        "عدة أعراض مستمرة لأكثر من 3 أيام",
    ),
    Rule(
        "H10", HUMAN_REVIEW_REQUIRED, "Severe headache",
        "صداع شديد",
        keys=("headache",),
        keywords=("severe headache", "صداع شديد", "صداع قوي"),
    ),
    Rule(
        "H11", HUMAN_REVIEW_REQUIRED, "Repeated dizziness or faintness",
        "دوخة أو شعور بالإغماء بشكل متكرر",
        keys=("dizziness",),
        keywords=(
            "repeated dizziness", "frequent dizziness", "dizzy spells",
            "feel faint", "feeling faint", "lightheaded often",
            "دوخه متكرره", "دوخة متكررة", "اشعر بالاغماء", "أشعر بالإغماء",
        ),
    ),
)

RISK_FACTOR_LABELS = {
    "age_65_plus": ("Age 65 or older", "العمر 65 سنة أو أكثر"),
    "pregnancy": ("Pregnancy", "الحمل"),
    "diabetes": ("Diabetes", "السكري"),
    "heart_disease": ("Heart disease", "مرض القلب"),
    "immunocompromised": ("Weakened immune system", "ضعف المناعة"),
    "asthma_copd": ("Asthma or COPD", "الربو أو الانسداد الرئوي المزمن"),
}

# ---------------------------------------------------------------------------
# Assessment
# ---------------------------------------------------------------------------


@dataclass
class MatchedRule:
    id: str
    state: str
    label_en: str
    label_ar: str


@dataclass
class Assessment:
    state: str
    engine_version: str = ENGINE_VERSION
    matched_rules: list[MatchedRule] = field(default_factory=list)
    uncertainty: list[str] = field(default_factory=list)
    sources: list[str] = field(
        default_factory=lambda: [
            f"Deterministic red-flag rules v{ENGINE_VERSION} (no model, no LLM confidence)"
        ]
    )

    def to_dict(self) -> dict:
        return {
            "state": self.state,
            "engineVersion": self.engine_version,
            "matchedRules": [
                {
                    "id": r.id,
                    "state": r.state,
                    "labelEn": r.label_en,
                    "labelAr": r.label_ar,
                }
                for r in self.matched_rules
            ],
            "uncertainty": list(self.uncertainty),
            "sources": list(self.sources),
        }


class SafetyEngineError(RuntimeError):
    """Raised when the engine itself cannot run — maps to MODEL_UNAVAILABLE."""


def _rule_matches(rule: Rule, symptom_keys: set[str], text_blob: str) -> bool:
    if rule.keys and symptom_keys & set(rule.keys):
        return True
    return any(_contains(text_blob, kw) for kw in rule.keywords)


def assess(
    symptoms: list[dict],
    vitals: dict | None = None,
    risk_factors: list[str] | None = None,
    notes: str = "",
) -> Assessment:
    """Run the deterministic rules over one structured intake.

    ``symptoms`` is a list of ``{"key": str, "name": str, "onsetDays": float|None,
    "severity": int|None}``. ``vitals`` may carry ``temperature_c``, ``spo2``,
    ``systolic_bp``, ``diastolic_bp``, ``heart_rate``, ``respiratory_rate``.
    ``risk_factors`` uses the keys of :data:`RISK_FACTOR_LABELS`.
    Never raises for ordinary input; raises :class:`SafetyEngineError` only
    when the rule set itself is unusable.
    """
    try:
        return _assess(symptoms, vitals or {}, list(risk_factors or []), notes or "")
    except SafetyEngineError:
        raise
    except Exception as exc:  # fail-closed: an engine fault is never reassuring
        raise SafetyEngineError(f"Safety engine failed: {exc}") from exc


def _assess(
    symptoms: list[dict],
    vitals: dict,
    risk_factors: list[str],
    notes: str,
) -> Assessment:
    if not EMERGENCY_RULES or not HUMAN_REVIEW_RULES:
        raise SafetyEngineError("Safety rule set is empty")

    normalized_symptoms: list[dict] = []
    for raw in symptoms or []:
        if not isinstance(raw, dict):
            continue
        name = str(raw.get("name") or raw.get("key") or "").strip()
        if not name and raw.get("key") is None:
            continue
        normalized_symptoms.append(
            {
                "key": str(raw.get("key") or ""),
                "name": name,
                "onset_days": raw.get("onsetDays"),
                "severity": raw.get("severity"),
            }
        )

    text_blob = " ".join(
        [s["name"] for s in normalized_symptoms] + [str(notes or "")]
    )
    symptom_keys = {s["key"] for s in normalized_symptoms if s["key"]}

    # Check every available emergency signal before asking for details.
    matched: list[MatchedRule] = []

    # --- Emergency keyword rules. -------------------------------------------
    for rule in EMERGENCY_RULES:
        if _rule_matches(rule, symptom_keys, text_blob):
            matched.append(
                MatchedRule(rule.id, rule.state, rule.label_en, rule.label_ar)
            )

    # --- Emergency vital-sign thresholds. -----------------------------------
    for rule_id, label_en, label_ar, field_name, predicate in VITAL_RULES:
        value = vitals.get(field_name)
        if value is not None and predicate(value):
            matched.append(
                MatchedRule(rule_id, EMERGENCY_NOW, label_en, label_ar)
            )

    if matched:
        return _finish(EMERGENCY_NOW, matched, normalized_symptoms, vitals)

    # --- Fail-closed: nothing usable to judge. ------------------------------
    has_detail = any(
        s.get("onset_days") is not None or s.get("severity") is not None
        for s in normalized_symptoms
    ) or bool(vitals) or bool(str(notes or "").strip())
    if not normalized_symptoms and not str(notes or "").strip():
        return Assessment(
            state=INSUFFICIENT_DATA,
            uncertainty=[
                "No symptoms or notes were provided, so no assessment is possible."
            ],
        )
    if normalized_symptoms and not has_detail:
        return Assessment(
            state=INSUFFICIENT_DATA,
            uncertainty=[
                "Symptoms were listed without onset, severity, vitals or notes, "
                "so severity cannot be judged."
            ],
        )

    # --- Human-review rules. -------------------------------------------------
    onset_days = [
        s["onset_days"]
        for s in normalized_symptoms
        if isinstance(s.get("onset_days"), (int, float))
    ]
    severities = [
        s["severity"]
        for s in normalized_symptoms
        if isinstance(s.get("severity"), (int, float))
    ]
    max_onset = max(onset_days) if onset_days else None
    max_severity = max(severities) if severities else None
    temp = vitals.get("temperature_c")

    def _add(rule: Rule) -> None:
        matched.append(
            MatchedRule(rule.id, rule.state, rule.label_en, rule.label_ar)
        )

    by_id = {r.id: r for r in HUMAN_REVIEW_RULES}
    if temp is not None and temp >= 38.5 and max_onset is not None and max_onset >= 3:
        _add(by_id["H01"])
    if _rule_matches(by_id["H02"], symptom_keys, text_blob):
        _add(by_id["H02"])
    if max_severity is not None and max_severity >= 7:
        _add(by_id["H03"])
    if max_onset is not None and max_onset > 7:
        _add(by_id["H04"])
    if risk_factors:
        _add(by_id["H05"])
    if _rule_matches(by_id["H06"], symptom_keys, text_blob) and (
        max_onset is not None and max_onset >= 14
    ):
        _add(by_id["H06"])
    if _rule_matches(by_id["H07"], symptom_keys, text_blob):
        _add(by_id["H07"])
    if _rule_matches(by_id["H08"], symptom_keys, text_blob):
        _add(by_id["H08"])
    if len(normalized_symptoms) >= 3 and max_onset is not None and max_onset > 3:
        _add(by_id["H09"])
    if _rule_matches(by_id["H10"], symptom_keys, text_blob):
        _add(by_id["H10"])
    if _rule_matches(by_id["H11"], symptom_keys, text_blob):
        _add(by_id["H11"])

    if matched:
        return _finish(HUMAN_REVIEW_REQUIRED, matched, normalized_symptoms, vitals)

    # Free text alone cannot support reassurance. Keep any higher priority matches above.
    if not normalized_symptoms:
        return Assessment(
            state=INSUFFICIENT_DATA,
            uncertainty=["No structured symptom was supplied. A clinician must review the note."],
        )

    return _finish(
        LOW_RISK_INFORMATION_ONLY, matched, normalized_symptoms, vitals
    )


def _finish(
    state: str,
    matched: list[MatchedRule],
    symptoms: list[dict],
    vitals: dict,
) -> Assessment:
    uncertainty: list[str] = []
    if not vitals:
        uncertainty.append("No vital signs were reported.")
    for symptom in symptoms:
        if symptom.get("onset_days") is None:
            uncertainty.append(
                f"Onset unknown for '{symptom['name']}'."
            )
        if symptom.get("severity") is None:
            uncertainty.append(
                f"Severity not rated for '{symptom['name']}'."
            )
    if state == LOW_RISK_INFORMATION_ONLY:
        uncertainty.append(
            "Low-risk here means 'no red flag matched in what was reported' — "
            "it is information only, not a diagnosis, and a doctor still reviews it."
        )
    return Assessment(state=state, matched_rules=matched, uncertainty=uncertainty)


def unavailable_assessment(reason: str) -> Assessment:
    """Build the fail-closed MODEL_UNAVAILABLE assessment (engine fault)."""
    return Assessment(
        state=MODEL_UNAVAILABLE,
        uncertainty=[
            "The safety engine could not run, so no triage result is available. "
            "A clinician must review this intake.",
            reason,
        ],
    )
