from rag.chunking import chunk_text
from rag.knowledge_base import KnowledgeBase
from pathlib import Path
import json


def test_chunk_text_splits_long_doc():
    text = "word " * 500
    chunks = chunk_text(text, chunk_size=200, overlap=50)
    assert len(chunks) > 1
    assert all(len(c) <= 250 for c in chunks)


def test_knowledge_base_multi_source_search(tmp_path, monkeypatch):
    index = tmp_path / "rag_index.json"
    monkeypatch.setattr("rag.knowledge_base.INDEX_PATH", index)
    monkeypatch.setattr("rag.knowledge_base.KNOWLEDGE_DIR", tmp_path)

    kb = KnowledgeBase()
    kb.sources = []
    kb.chunks = []
    kb.ingest_text("notes.txt", "Binary Search works on sorted arrays.", source_type="file")
    kb.ingest_text("web_doc", "Python FastAPI tutorial for REST APIs.", source_type="web")

    result = kb.search("binary search sorted")
    assert "Binary Search" in result
    assert "SOURCE [file]" in result

    result2 = kb.search("FastAPI REST")
    assert "FastAPI" in result2
    assert "SOURCE [web]" in result2


def test_stats_by_type(tmp_path, monkeypatch):
    index = tmp_path / "rag_index.json"
    monkeypatch.setattr("rag.knowledge_base.INDEX_PATH", index)
    monkeypatch.setattr("rag.knowledge_base.KNOWLEDGE_DIR", tmp_path)

    kb = KnowledgeBase()
    kb.sources = []
    kb.chunks = []
    kb.ingest_file("a.csv", "col1,col2\n1,2")
    stats = kb.stats()
    assert stats["source_count"] == 1
    assert stats["chunk_count"] >= 1
