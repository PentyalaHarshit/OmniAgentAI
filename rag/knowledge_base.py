import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

from config import KNOWLEDGE_DIR
from rag.chunking import chunk_text

INDEX_PATH = KNOWLEDGE_DIR / "rag_index.json"
CHUNK_PREVIEW = 1200


def get_knowledge_base() -> "KnowledgeBase":
    if not hasattr(get_knowledge_base, "_instance"):
        get_knowledge_base._instance = KnowledgeBase()
    return get_knowledge_base._instance


class KnowledgeBase:
    def __init__(self):
        self.sources: list[dict] = []
        self.chunks: list[dict] = []
        KNOWLEDGE_DIR.mkdir(parents=True, exist_ok=True)
        self._load()
        self._migrate_legacy_txt()

    def _load(self):
        if not INDEX_PATH.exists():
            return
        try:
            data = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
            self.sources = data.get("sources", [])
            self.chunks = data.get("chunks", [])
        except Exception:
            self.sources = []
            self.chunks = []

    def _save(self):
        payload = {"sources": self.sources, "chunks": self.chunks}
        INDEX_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def _migrate_legacy_txt(self):
        for path in KNOWLEDGE_DIR.glob("*.txt"):
            sid = f"file_{path.stem}"
            if any(s.get("id") == sid for s in self.sources):
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            if text.strip():
                self.ingest_text(path.name, text, source_type="file", source_id=sid, replace=True)

    def _source_id(self, source_type: str, key: str) -> str:
        safe = re.sub(r"[^\w.-]+", "_", key.lower())[:80]
        return f"{source_type}_{safe}"

    def _remove_source(self, source_id: str):
        self.sources = [s for s in self.sources if s.get("id") != source_id]
        self.chunks = [c for c in self.chunks if c.get("source_id") != source_id]

    def ingest_text(
        self,
        title: str,
        text: str,
        source_type: str = "file",
        source_id: str | None = None,
        replace: bool = True,
        extra: dict | None = None,
    ) -> dict:
        text = (text or "").strip()
        if not text:
            raise ValueError("No text to index.")

        source_id = source_id or self._source_id(source_type, title)
        if replace:
            self._remove_source(source_id)

        pieces = chunk_text(text)
        chunk_ids = []
        for i, piece in enumerate(pieces):
            cid = f"{source_id}_{i}_{uuid.uuid4().hex[:6]}"
            self.chunks.append({
                "id": cid,
                "source_id": source_id,
                "source_type": source_type,
                "source_title": title,
                "chunk_index": i,
                "text": piece,
            })
            chunk_ids.append(cid)

        meta = {
            "id": source_id,
            "type": source_type,
            "title": title,
            "added_at": datetime.now(timezone.utc).isoformat(),
            "chunk_count": len(pieces),
            "char_count": len(text),
        }
        if extra:
            meta.update(extra)
        self.sources.append(meta)
        self._save()
        return meta

    def ingest_file(self, filename: str, text: str) -> dict:
        return self.ingest_text(filename, text, source_type="file")

    def ingest_github(self, repo_ref: str, clone: bool = True) -> dict:
        from rag.loaders import ingest_github_repo

        full_name, documents = ingest_github_repo(repo_ref, clone=clone)
        source_id = self._source_id("github", full_name)
        self._remove_source(source_id)

        total_chunks = 0
        for rel_path, text in documents:
            for i, piece in enumerate(chunk_text(text)):
                cid = f"{source_id}_{rel_path}_{i}_{uuid.uuid4().hex[:6]}"
                self.chunks.append({
                    "id": cid,
                    "source_id": source_id,
                    "source_type": "github",
                    "source_title": f"{full_name}/{rel_path}",
                    "chunk_index": i,
                    "text": piece,
                })
                total_chunks += 1

        meta = {
            "id": source_id,
            "type": "github",
            "title": full_name,
            "url": f"https://github.com/{full_name}",
            "added_at": datetime.now(timezone.utc).isoformat(),
            "chunk_count": total_chunks,
            "file_count": len(documents),
        }
        self.sources.append(meta)
        self._save()
        return meta

    def ingest_web(self, url: str) -> dict:
        from rag.loaders import fetch_web_text

        title, text = fetch_web_text(url)
        return self.ingest_text(
            title,
            text,
            source_type="web",
            source_id=self._source_id("web", url),
            replace=True,
            extra={"url": url},
        )

    def list_sources(self) -> list[dict]:
        return sorted(self.sources, key=lambda s: s.get("added_at", ""), reverse=True)

    def stats(self) -> dict:
        by_type: dict[str, int] = {}
        for s in self.sources:
            t = s.get("type", "unknown")
            by_type[t] = by_type.get(t, 0) + 1
        return {
            "source_count": len(self.sources),
            "chunk_count": len(self.chunks),
            "by_type": by_type,
        }

    def search(self, query: str, top_k: int = 5) -> str:
        if not self.chunks:
            return "No knowledge found."

        qwords = {w for w in re.findall(r"\w+", query.lower()) if len(w) > 2}
        if not qwords:
            qwords = set(query.lower().split())

        scored = []
        for chunk in self.chunks:
            text = chunk.get("text", "")
            lower = text.lower()
            score = sum(1 for w in qwords if w in lower)
            if score == 0:
                continue
            scored.append((score, chunk))

        scored.sort(key=lambda x: (-x[0], x[1].get("source_title", "")))

        if not scored:
            return "No knowledge found."

        results = []
        for score, chunk in scored[:top_k]:
            stype = chunk.get("source_type", "?")
            title = chunk.get("source_title", "?")
            body = chunk.get("text", "")[:CHUNK_PREVIEW]
            results.append(f"SOURCE [{stype}] {title} (score {score})\n{body}")

        return "\n\n".join(results)

    def add_document(self, name: str, text: str):
        return self.ingest_file(name, text)
