from rag.knowledge_base import get_knowledge_base


class RAGEngine:
    """Unified search across files, GitHub repos, and web pages."""

    def __init__(self):
        self.kb = get_knowledge_base()

    def search(self, query: str, top_k: int = 5) -> str:
        return self.kb.search(query, top_k=top_k)

    def add_document(self, name: str, text: str):
        return self.kb.ingest_file(name, text)

    def ingest_github(self, repo_ref: str, clone: bool = True):
        return self.kb.ingest_github(repo_ref, clone=clone)

    def ingest_web(self, url: str):
        return self.kb.ingest_web(url)

    def list_sources(self):
        return self.kb.list_sources()

    def stats(self):
        return self.kb.stats()
