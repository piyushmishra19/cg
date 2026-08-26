from app.ai.pipeline import ExplainableAIResult, run_rag
from app.ai.prompts import DIAGNOSTIC_PROMPT
from app.ai.retrieval import ChunkStore


def diagnostic_assistance(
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
        DIAGNOSTIC_PROMPT,
        question=question,
        known_facts=known_facts,
        top_k=top_k,
        patient_id=patient_id,
        extra={"feature": "diagnostic_assistant"},
        audit_id=audit_id,
    )
    findings = result.retrieved_information[:5]
    missing: list[str] = []
    joined = " ".join(known_facts + result.retrieved_information).lower()
    if "report" not in joined and "result" not in joined:
        missing.append("No diagnostic report text was retrieved.")
    if "order" not in joined and "test" not in joined:
        missing.append("No diagnostic order details were retrieved.")
    questions = [
        "Which synthetic report findings should be confirmed with the laboratory?",
        "Are any ordered tests still missing results in the coordination record?",
    ]
    if not result.evidence_available:
        missing.append("Insufficient document evidence; no findings can be asserted.")
        questions = ["Upload or attach demo report text before requesting AI coordination assistance."]
        findings = []
    result.extra.update(
        {
            "findings": findings,
            "missing_information": missing,
            "follow_up_questions": questions,
        }
    )
    return result
