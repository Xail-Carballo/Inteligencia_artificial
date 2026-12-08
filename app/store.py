from collections import Counter
from pathlib import Path

import chromadb

CHROMA_PATH = Path("chroma")
COLLECTION_NAME = "chatbot_vocacional"
LEGACY_COLLECTION_NAME = "atenea_uady"

client = chromadb.PersistentClient(path=str(CHROMA_PATH))

collection_names = {
    item.name if hasattr(item, "name") else item
    for item in client.list_collections()
}
if LEGACY_COLLECTION_NAME in collection_names and COLLECTION_NAME not in collection_names:
    legacy_collection = client.get_collection(name=LEGACY_COLLECTION_NAME)
    legacy_collection.modify(name=COLLECTION_NAME)

collection = client.get_or_create_collection(name=COLLECTION_NAME)


def source_is_unchanged(source: str, chunks: list[str]) -> bool:
    existing = collection.get(
        where={"source": source},
        include=["documents"],
    )
    return Counter(existing["documents"]) == Counter(chunks)


def replace_source_chunks(
    chunks: list[str],
    embeddings: list[list[float]],
    source: str,
) -> None:
    existing_ids = collection.get(
        where={"source": source},
        include=[],
    )["ids"]
    ids = [f"{source}_{i}" for i in range(len(chunks))]
    metadatas = [{"source": source, "chunk": i} for i in range(len(chunks))]

    if chunks:
        collection.upsert(
            ids=ids,
            documents=chunks,
            embeddings=embeddings,
            metadatas=metadatas,
        )

    stale_ids = set(existing_ids) - set(ids)
    if stale_ids:
        collection.delete(ids=list(stale_ids))


def list_sources() -> list[str]:
    metadatas = collection.get(include=["metadatas"])["metadatas"]
    return sorted(
        {
            metadata["source"]
            for metadata in metadatas
            if metadata and metadata.get("source")
        }
    )


def search(
    query_embedding: list[float],
    top_k: int = 20,
    source: str | None = None,
):
    where = {"source": source} if source is not None else None
    available_chunks = (
        len(collection.get(where=where, include=[])["ids"])
        if where is not None
        else collection.count()
    )
    if available_chunks == 0:
        return {
            "documents": [[]],
            "metadatas": [[]],
            "distances": [[]],
        }

    return collection.query(
        query_embeddings=[query_embedding],
        n_results=min(top_k, available_chunks),
        where=where,
        include=["documents", "metadatas", "distances"],
    )


def count_chunks() -> int:
    return collection.count()