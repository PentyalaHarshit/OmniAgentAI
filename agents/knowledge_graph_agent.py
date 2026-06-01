from llm import ask_llm, is_llm_unavailable
from knowledge.graph_store import get_graph_store
from rag.knowledge_base import get_knowledge_base


class KnowledgeGraphAgent:
    def build(self, query: str = "") -> dict:
        kb = get_knowledge_base()
        chunks = kb.chunks[:200]
        if not chunks:
            from agents.code_graph_agent import CodeGraphAgent
            return CodeGraphAgent().run()

        store = get_graph_store()
        store.build_from_chunks(chunks)

        mermaid = store.to_mermaid()
        summary = ask_llm(
            f"Summarize this knowledge graph in 5 bullets.\n"
            f"Nodes sample: {[n['label'] for n in list(store.nodes.values())[:20]]}\n"
            f"Edge count: {len(store.edges)}",
            system="You explain knowledge graphs clearly.",
            timeout=60,
        )
        if is_llm_unavailable(summary):
            summary = f"Graph built with {len(store.nodes)} nodes and {len(store.edges)} edges."

        final = (
            f"# Knowledge Graph\n\n{summary}\n\n"
            f"**Nodes:** {len(store.nodes)} | **Edges:** {len(store.edges)}\n\n"
            f"### Mermaid preview\n```mermaid\n{mermaid}\n```"
        )
        return {
            "stats": {"nodes": len(store.nodes), "edges": len(store.edges)},
            "mermaid": mermaid,
            "summary": summary,
            "final": final,
            "skip_summarize": True,
        }

    def query(self, term: str) -> dict:
        store = get_graph_store()
        if not store.nodes:
            return {"error": "Graph is empty. Run 'build knowledge graph' first."}
        result = store.query(term)
        nodes_txt = ", ".join(n["label"] for n in result["nodes"]) or "(none)"
        edges_txt = "\n".join(
            f"- {e['source']} --{e['relation']}--> {e['target']}" for e in result["edges"][:15]
        )
        final = (
            f"# Graph query: {term}\n\n"
            f"**Matching nodes:** {nodes_txt}\n\n"
            f"**Relations:**\n{edges_txt or '(none)'}"
        )
        return {**result, "final": final, "skip_summarize": True}

    def run(self, query: str) -> dict:
        q = query.lower()
        if "query" in q or "find" in q or "search graph" in q:
            term = query.split(":", 1)[-1].strip() if ":" in query else query
            return self.query(term)
        return self.build(query)
