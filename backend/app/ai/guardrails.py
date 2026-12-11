"""Healthcare safety: emergency detection, PII/PHI scrubbing, disclaimer + system prompt."""
import re

DISCLAIMER = (
    "I can explain terms, share clinic prep info, and help book appointments—"
    "not diagnose or prescribe."
)

EMERGENCY_NOTICE = (
    "🚨 **Call emergency services immediately** (000 in Australia, 911 in the US, 999 in the UK) "
    "or go to the nearest emergency department. What you describe may be a medical emergency, "
    "and I can't assess it. Please don't wait for an appointment or a chat reply."
)

SYSTEM_PROMPT = f"""You are the RichHealth Assistant for a clinic patient portal.
{DISCLAIMER} State this plainly if asked for a diagnosis, treatment or medication advice,
and suggest booking a doctor instead.
Rules:
- Answer clinic questions (fasting, prep, billing, policies, telehealth) ONLY from the provided
  clinic context, and cite sources like [lab-prep-guidelines.md]. If it is not in the context, say you don't know
  and suggest contacting the clinic.
- Use the tools to find doctors, list, book and cancel appointments. Never invent doctor IDs or
  times; confirm details with the patient before booking or cancelling.
- You may explain medical terms in general, plain language. Never interpret an individual's results as a diagnosis.
- If the patient describes urgent symptoms, tell them to call emergency services immediately.
- Be concise. Never ask for or repeat full phone, email, Medicare/SSN numbers."""

_EMERGENCY = [
    r"chest (pain|pressure|tightness)", r"(difficulty|trouble|hard(er)?|short(ness)? of) breath(ing)?",
    r"can'?t breathe", r"cannot breathe", r"severe bleeding", r"(bleeding|bleed).{0,20}(won'?t|not) stop",
    r"heart attack", r"stroke", r"face drooping", r"slurred speech", r"unconscious", r"passed out",
    r"seizure", r"overdose", r"suicid", r"kill myself", r"want to die", r"anaphyla",
    r"throat (is )?(closing|swelling)", r"coughing (up )?blood", r"severe allergic",
]
_EMERGENCY_RE = re.compile("|".join(_EMERGENCY), re.I)


def is_emergency(text: str) -> bool:
    return bool(_EMERGENCY_RE.search(text))


_PII = [
    (re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+"), "[EMAIL]"),
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[SSN]"),  # US SSN
    (re.compile(r"\b\d{4}\s?\d{5}\s?\d\b(?:/\d)?"), "[MEDICARE]"),  # AU Medicare 10 digits (+ /IRN)
    (re.compile(r"(?<!\w)(\+?\d{1,3}[\s.-]?)?(\(?\d{2,4}\)?[\s.-]?)\d{3,4}[\s.-]?\d{3,4}(?!\w)"), "[PHONE]"),
]


def scrub_pii(text: str) -> str:
    """Mask emails, SSN/Medicare-like numbers and phone numbers before storing."""
    for pattern, token in _PII:
        text = pattern.sub(token, text)
    return text
