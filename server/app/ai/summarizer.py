from app.ai.pipeline import ExplainableAIResult, run_rag
from app.ai.prompts import SUMMARIZE_PROMPT
from app.ai.retrieval import ChunkStore


def summarize_patient_timeline(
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
        SUMMARIZE_PROMPT,
        question=question,
        known_facts=known_facts,
        top_k=top_k,
        patient_id=patient_id,
        extra={"feature": "patient_timeline_summary"},
        audit_id=audit_id,
    )
    if not result.evidence_available and not known_facts:
        result.generated_response = (
            "No recorded events or documents were available for this patient. "
            "CareGate AI will not invent a timeline."
        )
        result.generated_summary = result.generated_response
        result.confidence = "insufficient_evidence"
    return result
