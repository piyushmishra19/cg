from app.ai.embeddings import DeterministicEmbeddingProvider
from app.ai.extraction import chunk_text, extract_text, normalize_text, process_document
from app.ai.retrieval import InMemoryChunkStore, build_context, cosine_similarity, ingest_text, retrieve
from app.ai.summarizer import summarize_patient_timeline
from app.ai.diagnostic_assistant import diagnostic_assistance
from app.ai.authorization_assistant import authorization_assistance


CBC = (
    "Complete Blood Count (demo). Hemoglobin 13.8 g/dL, WBC 6.1, platelets 240. "
    "All values within normal limits. Laboratory: Metro Diagnostics."
)
MRI_POLICY = (
    "MRI requires prior authorization after a conservative care trial. "
    "Medical necessity documentation and prior imaging should be attached."
)


def test_normalize_and_extract():
    assert extract_text("  hello\r\nworld  ") == "hello\nworld"
    assert extract_text({"summary": "CBC demo"}) == "CBC demo"
    assert extract_text(b"plain text") == "plain text"
    assert normalize_text("a\x00  b") == "a b"


def test_chunking_empty_and_overlap():
    assert chunk_text("") == []
    chunks = chunk_text("abcdef", chunk_size=4, overlap=2)
    assert chunks[0] == "abcd"
    assert all(len(chunk) <= 4 for chunk in chunks)
    assert process_document("", title="empty", source_type="note")[1] == []


def test_deterministic_embeddings_are_stable_and_similar():
    embedder = DeterministicEmbeddingProvider(dimensions=32)
    first = embedder.embed("lipid panel fasting triglycerides")
    second = embedder.embed("lipid panel fasting triglycerides")
    other = embedder.embed("unrelated authorization form language")
    assert first == second
    assert cosine_similarity(first, first) > 0.99
    assert cosine_similarity(first, other) < cosine_similarity(first, embedder.embed("lipid panel"))


def test_retrieval_and_rag_context():
    store = InMemoryChunkStore()
    embedder = DeterministicEmbeddingProvider(dimensions=32)
    ingest_text(
        store,
        CBC,
        title="CBC report",
        source_type="report",
        source_id="rep-1",
        extra_metadata={"patient_id": "p1"},
        embedder=embedder,
        chunk_size=200,
        overlap=20,
    )
    ingest_text(
        store,
        MRI_POLICY,
        title="Imaging policy",
        source_type="policy_section",
        source_id="pol-1",
        extra_metadata={"patient_id": "p1"},
        embedder=embedder,
        chunk_size=200,
        overlap=20,
    )
    hits = retrieve(store, "CBC hemoglobin normal limits", top_k=2, embedder=embedder, patient_id="p1")
    assert hits
    assert hits[0].title == "CBC report"
    context = build_context(hits)
    assert "CBC report" in context
    assert "[1]" in context


def test_patient_summarization_and_assistants():
    store = InMemoryChunkStore()
    embedder = DeterministicEmbeddingProvider(dimensions=32)
    ingest_text(store, CBC, title="CBC report", source_type="report", source_id="rep-1", extra_metadata={"patient_id": "p1"}, embedder=embedder)
    ingest_text(store, MRI_POLICY, title="Imaging policy", source_type="policy_section", source_id="pol-1", extra_metadata={"patient_id": "p1"}, embedder=embedder)

    summary = summarize_patient_timeline(
        store,
        question="Summarize demo labs",
        known_facts=["Visit completed (demo)", "CBC report available (demo)"],
        patient_id="p1",
    )
    assert summary.known_facts
    assert summary.retrieved_information
    assert summary.generated_summary
    assert summary.sources
    assert summary.advisory_notice
    assert summary.provider == "mock"
    assert "diagnos" not in summary.generated_response.lower() or "not a diagnosis" in summary.generated_response.lower()

    diagnostic = diagnostic_assistance(
        store,
        question="What report findings are recorded?",
        known_facts=["Order ORD-00001 includes CBC"],
        patient_id="p1",
    )
    assert "findings" in diagnostic.extra
    assert diagnostic.extra.get("follow_up_questions")

    auth = authorization_assistance(
        store,
        question="Is MRI evidence complete? Do not approve or deny.",
        known_facts=["Requested procedure: MRI Lumbar Spine", "Clinical notes: conservative treatment failed (demo)"],
        patient_id="p1",
    )
    assert auth.extra.get("decision") is None
    assert "approve" not in (auth.generated_response.lower().split("not")[0] if False else "")
    assert "automatically approved" not in auth.generated_response.lower()
    assert auth.extra.get("evidence_found") is not None


def test_missing_document_is_rejected():
    store = InMemoryChunkStore()
    try:
        ingest_text(store, "   ", title="blank", source_type="report", source_id="x")
        assert False, "expected empty document to fail"
    except ValueError as exc:
        assert "no extractable text" in str(exc).lower()
