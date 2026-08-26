from app.ai.pipeline import ExplainableAIResult, run_rag
from app.ai.prompts import AUTHORIZATION_PROMPT
from app.ai.retrieval import ChunkStore


REQUIRED_EVIDENCE_HINTS = (
    "conservative care",
    "imaging",
    "clinical notes",
    "medical necessity",
    "prior authorization",
)


def authorization_assistance(
    store: ChunkStore,
    *,
    question: str,
    known_facts: list[str],
    patient_id: str | None = None,
    top_k: int = 6,
    audit_id: str | None = None,
) -> ExplainableAIResult:
    result = run_rag(
        store,
        AUTHORIZATION_PROMPT,
        question=question,
        known_facts=known_facts,
        top_k=top_k,
        patient_id=patient_id,
        extra={"feature": "prior_authorization_assistant"},
        audit_id=audit_id,
    )
    corpus = " ".join(known_facts + result.retrieved_information).lower()
    evidence_found = [hint for hint in REQUIRED_EVIDENCE_HINTS if hint in corpus]
    evidence_missing = [hint for hint in REQUIRED_EVIDENCE_HINTS if hint not in corpus]
    result.extra.update(
        {
            "evidence_found": evidence_found,
            "evidence_missing": evidence_missing,
            "questions_for_provider": [
                "Which demo documents establish medical necessity for the requested procedure?",
                "Has conservative care been documented in the synthetic record?",
            ],
            "decision": None,
        }
    )
    if not result.evidence_available and not known_facts:
        result.generated_response = (
            "No authorization evidence documents were available. "
            "CareGate AI cannot recommend approval or denial."
        )
        result.generated_summary = result.generated_response
        result.confidence = "insufficient_evidence"
    return result
