from config import KNOWLEDGE_DIR


class RAGEngine:

    def __init__(self):
        self.docs = []

        for p in KNOWLEDGE_DIR.rglob("*.txt"):
            self.docs.append(
                (
                    p.name,
                    p.read_text(
                        encoding="utf-8",
                        errors="ignore"
                    )
                )
            )

    def search(self, query: str, top_k: int = 3) -> str:

        qwords = set(query.lower().split())

        scored = []

        for name, text in self.docs:

            score = sum(
                1
                for w in qwords
                if w in text.lower()
            )

            scored.append(
                (
                    score,
                    name,
                    text
                )
            )

        scored.sort(
            reverse=True,
            key=lambda x: x[0]
        )

        results = []

        for score, name, text in scored[:top_k]:

            results.append(
                f"SOURCE: {name}\n{text[:1200]}"
            )

        if results:
            return "\n\n".join(results)

        return "No knowledge found."

    def add_document(self, name: str, text: str):
        if not any(existing_name == name for existing_name, _ in self.docs):
            self.docs.append((name, text))