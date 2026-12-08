import re


CAREER_HEADING = re.compile(r"(?m)^###\s+Licenciatura\b[^\r\n]*")
CAMPUS_HEADING = re.compile(r"(?m)^##\s+CAMPUS\b[^\r\n]*")


def _make_chunks(
    text: str,
    chunk_size: int,
    overlap: int,
    prefix: str = "",
) -> list[str]:
    words = text.split()
    size = max(1, chunk_size - len(prefix.split()))
    step = size - min(overlap, size - 1)

    if not words:
        return [prefix] if prefix else []

    return [
        f"{prefix}\n\n{' '.join(words[start:start + size])}".strip()
        for start in range(0, len(words), step)
    ]


def chunk_text(
    text: str,
    chunk_size: int = 300,
    overlap: int = 50,
) -> list[str]:
    if chunk_size < 1 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("Se requiere chunk_size > overlap >= 0.")

    careers = list(CAREER_HEADING.finditer(text))
    if not careers:
        return _make_chunks(text, chunk_size, overlap)

    preamble = CAMPUS_HEADING.sub("", text[:careers[0].start()])
    chunks = _make_chunks(preamble, chunk_size, overlap)

    for index, career in enumerate(careers):
        end = careers[index + 1].start() if index + 1 < len(careers) else len(text)
        campuses = CAMPUS_HEADING.findall(text[:career.start()])
        prefix = "\n\n".join(
            part for part in (campuses[-1] if campuses else "", career.group())
            if part
        )
        chunks.extend(
            _make_chunks(text[career.end():end], chunk_size, overlap, prefix)
        )

    return chunks
