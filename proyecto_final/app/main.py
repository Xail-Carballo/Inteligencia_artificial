import time
import unicodedata
from pathlib import Path
from typing import Literal, TypedDict

from fastapi import Body, FastAPI, File, HTTPException, UploadFile
from pydantic import BaseModel

from app.chunk import chunk_text
from app.embed import get_embedding
from app.generate import generate_answer
from app.store import (
    list_sources,
    replace_source_chunks,
    search,
    source_is_unchanged,
    count_chunks,
)


class ConversationMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class RetrievalCandidate(TypedDict):
    document: str
    metadata: dict[str, str | int]
    distance: float


app = FastAPI(
    title="Chatbot - Orientacion Vocacional UADY"
)

MAX_RETRIEVAL_DISTANCE = 1.2
FOLLOW_UP_PREFIXES = (
    "y ",
    "si esa ",
    "si ese ",
    "cuanto",
    "cual",
    "por que",
    "esa ",
    "ese ",
    "eso ",
    "esas ",
    "esos ",
    "la primera",
    "la segunda",
    "la tercera",
    "mas hacia",
    "mas bien",
    "me inclino por",
    "me atrae mas",
    "me interesa mas",
    "prefiero ",
    "mas sobre",
    "cuentame mas",
)
CAREER_INTENT_MARKERS = (
    "carrera",
    "estudi",
    "recomiend",
    "opcion",
    "profesion",
)
CAREER_DETAIL_MARKERS = (
    "duracion",
    "dato",
    "abarca",
    "tema",
    "perfil",
    "campo de trabajo",
    "semestre",
)


def normalize_query_text(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    return "".join(
        character
        for character in decomposed
        if not unicodedata.combining(character)
    )


def build_retrieval_query(
    question: str,
    conversation: list[dict[str, str]],
) -> str:
    normalized_question = normalize_query_text(question.strip()).lstrip("¿¡ ")
    is_follow_up = normalized_question.startswith(FOLLOW_UP_PREFIXES)
    query_parts = []

    if is_follow_up:
        query_parts.extend(
            turn["content"][:500].strip()
            for turn in conversation[-2:]
            if turn["content"].strip()
        )

    query_parts.append(question.strip())
    query = "\n".join(query_parts)
    asks_for_career_details = any(
        marker in normalized_question for marker in CAREER_DETAIL_MARKERS
    )
    if (
        not asks_for_career_details
        and any(marker in normalized_question for marker in CAREER_INTENT_MARKERS)
    ):
        query += (
            "\nCarreras de la UADY relacionadas con los intereses expresados; "
            "opciones académicas para explorar."
        )
    return query


def select_candidates(
    candidates: list[RetrievalCandidate],
    top_k: int,
) -> list[RetrievalCandidate]:
    ranked = sorted(candidates, key=lambda candidate: candidate["distance"])
    return [
        candidate
        for candidate in ranked
        if candidate["distance"] <= MAX_RETRIEVAL_DISTANCE
    ][:top_k]


@app.get("/health")
def health():
    return {
        "status": "ok",
        "chunks": count_chunks(),
        "sources": list_sources(),
    }


def index_document(source: str, text: str) -> tuple[bool, int]:
    chunks = chunk_text(text)
    if source_is_unchanged(source, chunks):
        return False, 0

    embeddings = []
    for chunk in chunks:
        embeddings.append(get_embedding(chunk))
        time.sleep(0.5)

    replace_source_chunks(
        chunks=chunks,
        embeddings=embeddings,
        source=source,
    )
    return True, len(chunks)


@app.post("/ingest")
def ingest():
    data_folder = Path("data")

    if not data_folder.exists():
        return {
            "success": False,
            "message": "No existe la carpeta data"
        }

    total_chunks = 0
    total_documents = 0
    unchanged_documents = 0
    indexed_documents = 0

    md_files = list(
        data_folder.glob("*.md")
    )

    if not md_files:
        return {
            "success": False,
            "message": "No se encontraron archivos md"
        }

    for file_path in md_files:
        total_documents += 1
        text = file_path.read_text(
            encoding="utf-8"
        )
        indexed, chunks = index_document(file_path.name, text)
        if not indexed:
            unchanged_documents += 1
            continue

        indexed_documents += 1
        total_chunks += chunks

    return {
        "success": True,
        "documents": total_documents,
        "indexed_documents": indexed_documents,
        "unchanged_documents": unchanged_documents,
        "chunks": total_chunks
    }


@app.post("/ingest/upload")
def ingest_upload(
    files: list[UploadFile] = File(
        ...,
        description="Archivos Markdown o texto UTF-8",
    ),
):
    prepared_files = []
    seen_sources = set()

    for upload in files:
        if not upload.filename:
            raise HTTPException(
                status_code=400,
                detail="Todos los archivos deben tener nombre.",
            )

        source = Path(upload.filename.replace("\\", "/")).name
        if source in seen_sources:
            raise HTTPException(
                status_code=400,
                detail=f"El archivo {source} aparece más de una vez.",
            )
        seen_sources.add(source)

        if Path(source).suffix.lower() not in {".md", ".txt"}:
            raise HTTPException(
                status_code=400,
                detail=f"Formato no admitido para {source}; usa .md o .txt.",
            )

        try:
            text = upload.file.read().decode("utf-8-sig")
        except UnicodeDecodeError as error:
            raise HTTPException(
                status_code=400,
                detail=f"{source} debe estar codificado en UTF-8.",
            ) from error

        if not text.strip():
            raise HTTPException(
                status_code=400,
                detail=f"{source} está vacío.",
            )
        prepared_files.append((source, text))

    indexed_documents = 0
    unchanged_documents = 0
    total_chunks = 0

    for source, text in prepared_files:
        indexed, chunks = index_document(source, text)
        if indexed:
            indexed_documents += 1
            total_chunks += chunks
        else:
            unchanged_documents += 1

    return {
        "success": True,
        "documents": len(prepared_files),
        "indexed_documents": indexed_documents,
        "unchanged_documents": unchanged_documents,
        "chunks": total_chunks,
    }


@app.post("/query")
def query(
    question: str,
    top_k: int = 10,
    history: list[ConversationMessage] | None = Body(
        default=None,
        embed=True,
    ),
):
    if not question.strip():
        return {
            "answer": "Escribe una pregunta",
            "citations": [],
            "abstained": True
        }

    if count_chunks() == 0:
        return {
            "answer": "No hay documentos indexados",
            "citations": [],
            "abstained": True
        }

    conversation = [
        {"role": turn.role, "content": turn.content}
        for turn in (history or [])[-8:]
        if turn.content.strip()
    ]
    retrieval_query = build_retrieval_query(question, conversation)

    question_embedding = get_embedding(retrieval_query)
    candidates: list[RetrievalCandidate] = []
    for source in list_sources():
        results = search(
            question_embedding,
            top_k,
            source=source,
        )
        candidates.extend(
            {
                "document": doc,
                "metadata": metadata,
                "distance": score,
            }
            for doc, metadata, score in zip(
                results["documents"][0],
                results["metadatas"][0],
                results["distances"][0],
            )
        )

    selected = select_candidates(candidates, top_k)
    if not selected:
        return {
            "answer": "No tengo evidencia suficiente para responder esa pregunta.",
            "citations": [],
            "abstained": True
        }

    docs = [
        f"Fuente: {candidate['metadata']['source']}\n{candidate['document']}"
        for candidate in selected
    ]
    metadatas = [candidate["metadata"] for candidate in selected]
    distances = [candidate["distance"] for candidate in selected]

    answer = generate_answer(
        question,
        docs,
        conversation,
    )

    citations = []

    for doc, metadata, score in zip(
        docs,
        metadatas,
        distances
    ):
        citations.append(
            {
                "source": metadata["source"],
                "chunk": metadata["chunk"],
                "score": score,
                "text": doc
            }
        )

    return {
        "answer": answer,
        "citations": citations,
        "abstained": False
    }