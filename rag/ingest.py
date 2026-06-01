from rag.loaders import extract_file_bytes
from rag.knowledge_base import get_knowledge_base


def get_rag_engine():
    from rag.rag_engine import RAGEngine

    return RAGEngine()


def ingest_uploaded_file(filename: str, content: bytes) -> dict:
    text = extract_file_bytes(filename, content)
    if not text.strip():
        raise ValueError(f"Could not extract text from {filename}.")
    return get_knowledge_base().ingest_file(filename, text)


def ingest_github_repo(repo_ref: str, clone: bool = True) -> dict:
    return get_knowledge_base().ingest_github(repo_ref, clone=clone)


def ingest_web_url(url: str) -> dict:
    return get_knowledge_base().ingest_web(url)
