from rag.rag_engine import RAGEngine
from llm import ask_llm

class RAGAgent:
    def __init__(self):
        self.rag = RAGEngine()

    def run(self, query: str) -> dict:
        context = self.rag.search(query)

        prompt = f"""
Answer using this context only when useful.

Context:
{context}

Question:
{query}
"""

        answer = ask_llm(prompt)

        return {
            "context": context,
            "answer": answer
        }