import re
from dataclasses import dataclass, field
from typing import Any

_PDF_LITERAL = re.compile(r"\((?:\\.|[^\\)]){3,}\)")
_PRINTABLE_RUN = re.compile(r"[ -~]{8,}")


@dataclass
class DocumentChunk:
    content: str
    index: int
    metadata: dict[str, Any] = field(default_factory=dict)


def normalize_text(value: str) -> str:
    text = value.replace("\x00", " ")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _looks_like_image(data: bytes) -> bool:
    if data.startswith(b"\xff\xd8\xff") or data.startswith(b"\x89PNG"):
        return True
    if data[:4] == b"RIFF" and b"WEBP" in data[:16]:
        return True
    return False


def _extract_pdf_bytes(data: bytes) -> str:
    raw = data.decode("latin-1", errors="ignore")
    pieces: list[str] = []
    for match in _PDF_LITERAL.findall(raw)[:400]:
        inner = match[1:-1]
        inner = inner.replace("\\n", "\n").replace("\\r", " ").replace("\\t", " ")
        inner = re.sub(r"\\[()\\]", " ", inner)
        if re.search(r"[A-Za-z]{3,}", inner):
            pieces.append(inner)
    if pieces:
        return normalize_text(" ".join(pieces))
    runs = [run for run in _PRINTABLE_RUN.findall(raw) if re.search(r"[A-Za-z]{4,}", run)]
    return normalize_text("\n".join(runs[:80]))


def extract_text(document: Any) -> str:
    if document is None:
        return ""
    if isinstance(document, bytes):
        if not document:
            return ""
        if _looks_like_image(document):
            return ""
        if document.startswith(b"%PDF"):
            return _extract_pdf_bytes(document)
        try:
            text = document.decode("utf-8")
        except UnicodeDecodeError:
            text = document.decode("utf-8", errors="ignore")
        normalized = normalize_text(text)
        if not re.search(r"[A-Za-z]{3,}", normalized):
            return ""
        return normalized
    if isinstance(document, dict):
        for key in ("content", "text", "summary", "body"):
            if isinstance(document.get(key), str):
                return normalize_text(document[key])
        return ""
    return normalize_text(str(document))


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 80) -> list[str]:
    normalized = normalize_text(text)
    if not normalized:
        return []
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    overlap = max(0, min(overlap, chunk_size - 1))
    if len(normalized) <= chunk_size:
        return [normalized]

    chunks: list[str] = []
    start = 0
    while start < len(normalized):
        end = min(start + chunk_size, len(normalized))
        piece = normalized[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(normalized):
            break
        start = end - overlap
    return chunks


def process_document(
    document: Any,
    *,
    title: str,
    source_type: str,
    source_id: str | None = None,
    extra_metadata: dict[str, Any] | None = None,
    chunk_size: int = 500,
    overlap: int = 80,
) -> tuple[str, list[DocumentChunk]]:
    text = extract_text(document)
    metadata = {
        "title": title,
        "source_type": source_type,
        "source_id": source_id,
        **(extra_metadata or {}),
    }
    pieces = chunk_text(text, chunk_size=chunk_size, overlap=overlap)
    chunks = [
        DocumentChunk(content=piece, index=index, metadata={**metadata, "chunk_index": index})
        for index, piece in enumerate(pieces)
    ]
    return text, chunks
