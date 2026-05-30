from tot.scorer import score_path

class TreeOfThoughts:
    def plan(self, query: str, route: str):
        candidates=[
            {"path":"rag", "reason":"Use knowledge/docs to reduce hallucination"},
            {"path":"mcp", "reason":"Use external source like GitHub/files/database"},
            {"path":"tool", "reason":"Use deterministic tool such as compiler/calculator/weather"},
            {"path":"llm", "reason":"Use direct LLM answer"},
        ]
        scored=[]
        for c in candidates:
            c["score"] = score_path(c["path"], route)
            scored.append(c)
        scored.sort(key=lambda x:x["score"], reverse=True)
        return {"thoughts": scored, "selected": scored[0]}
