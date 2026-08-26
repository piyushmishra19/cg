ADVISORY_NOTICE = (
    "Advisory only. CareGate AI does not diagnose, prescribe, or make clinical or "
    "insurance decisions. A licensed clinician or reviewer must verify every output."
)

FORBIDDEN_DECISION_PHRASES = (
    "i diagnose",
    "you have",
    "prescription:",
    "automatically approved",
    "automatically denied",
    "authorization is approved",
    "authorization is denied",
    "final clinical decision",
)


def sanitize_generated_text(text: str) -> str:
    lowered = text.lower()
    if any(phrase in lowered for phrase in FORBIDDEN_DECISION_PHRASES):
        return (
            "The requested output would require a clinical or coverage decision. "
            "CareGate AI can only highlight evidence and gaps for human review."
        )
    return text


def confidence_from_scores(scores: list[float], evidence_available: bool) -> str:
    if not evidence_available or not scores:
        return "insufficient_evidence"
    best = max(scores)
    if best >= 0.55:
        return "high"
    if best >= 0.28:
        return "medium"
    return "low"
