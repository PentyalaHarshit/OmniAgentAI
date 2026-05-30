from rag.rag_engine import RAGEngine
class Retriever:
    def __init__(self): self.engine=RAGEngine()
    def retrieve(self, query): return self.engine.search(query)
