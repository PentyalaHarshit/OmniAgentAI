import json
import re
from pathlib import Path

from config import KNOWLEDGE_DIR

GRAPH_PATH = KNOWLEDGE_DIR / "knowledge_graph.json"


class KnowledgeGraphStore:
    def __init__(self):
        self.nodes: dict[str, dict] = {}
        self.edges: list[dict] = []
        KNOWLEDGE_DIR.mkdir(parents=True, exist_ok=True)
        self._load()

    def _load(self):
        if not GRAPH_PATH.exists():
            return
        try:
            data = json.loads(GRAPH_PATH.read_text(encoding="utf-8"))
            self.nodes = data.get("nodes", {})
            self.edges = data.get("edges", [])
        except Exception:
            self.nodes = {}
            self.edges = []

    def _save(self):
        payload = {"nodes": self.nodes, "edges": self.edges}
        GRAPH_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def _nid(self, label: str) -> str:
        return re.sub(r"[^\w]+", "_", label.lower()).strip("_")[:60] or "node"

    def add_node(self, label: str, ntype: str = "concept", source: str = "") -> str:
        nid = self._nid(label)
        if nid not in self.nodes:
            self.nodes[nid] = {"id": nid, "label": label, "type": ntype, "sources": []}
        if source and source not in self.nodes[nid].get("sources", []):
            self.nodes[nid]["sources"].append(source)
        return nid

    def add_edge(self, src: str, rel: str, dst: str, source: str = ""):
        self.edges.append({
            "source": src,
            "relation": rel,
            "target": dst,
            "from_source": source,
        })

    def build_from_text(self, text: str, source: str = ""):
        """Lightweight entity extraction without LLM."""
        patterns = [
            (r"\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2})\b", "entity", 0),
            (r"\b(python|fastapi|pytest|github|docker|kubernetes|sql|api|rag|llm)\b", "tech", re.I),
        ]
        found = set()
        for pat, ntype, flag in patterns:
            for m in re.finditer(pat, text, flag):
                label = m.group(1).strip()
                if len(label) < 3 or label.lower() in {"the", "and", "for"}:
                    continue
                found.add((label, ntype))

        ids = []
        for label, ntype in found:
            ids.append(self.add_node(label, ntype, source))

        for i, a in enumerate(ids[:40]):
            for b in ids[i + 1 : i + 4]:
                if a != b:
                    self.add_edge(a, "related_to", b, source)

    def build_from_chunks(self, chunks: list[dict]):
        self.nodes = {}
        self.edges = []
        for chunk in chunks:
            src = chunk.get("source_title", "unknown")
            self.build_from_text(chunk.get("text", ""), src)
        self._save()

    def query(self, term: str, limit: int = 15) -> dict:
        term_l = term.lower()
        matched = [
            n for n in self.nodes.values()
            if term_l in n.get("label", "").lower() or term_l in n.get("id", "")
        ][:limit]

        related_edges = []
        ids = {n["id"] for n in matched}
        for e in self.edges:
            if e["source"] in ids or e["target"] in ids:
                related_edges.append(e)
        related_edges = related_edges[:30]

        return {
            "query": term,
            "nodes": matched,
            "edges": related_edges,
            "stats": {"node_count": len(self.nodes), "edge_count": len(self.edges)},
        }

    def to_mermaid(self, limit: int = 25) -> str:
        lines = ["graph LR"]
        seen = set()
        for e in self.edges[:limit]:
            s, t = e["source"], e["target"]
            if s in self.nodes and t in self.nodes:
                sl = self.nodes[s]["label"].replace('"', "'")
                tl = self.nodes[t]["label"].replace('"', "'")
                key = (s, t)
                if key not in seen:
                    lines.append(f'  {s}["{sl}"] -->|{e["relation"]}| {t}["{tl}"]')
                    seen.add(key)
        return "\n".join(lines) if len(lines) > 1 else "graph LR\n  empty[No graph yet]"


_graph_instance = None


def get_graph_store() -> KnowledgeGraphStore:
    global _graph_instance
    if _graph_instance is None:
        _graph_instance = KnowledgeGraphStore()
    return _graph_instance
