import json
import re
import zipfile
from html.parser import HTMLParser
from io import BytesIO
from pathlib import Path
from urllib.parse import urlparse

import requests

from config import WORKSPACE_DIR
from tools.github_tool import GitHubTool, IGNORE_DIRS

TEXT_EXTENSIONS = {
    ".txt", ".md", ".csv", ".py", ".json", ".rst", ".yml", ".yaml",
    ".html", ".htm", ".xml", ".ini", ".cfg", ".toml",
}
MAX_FILE_BYTES = 400_000
MAX_REPO_FILES = 80
MAX_WEB_BYTES = 500_000


class _HTMLTextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self._parts: list[str] = []
        self._skip = False

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "noscript"}:
            self._skip = True

    def handle_endtag(self, tag):
        if tag in {"script", "style", "noscript"}:
            self._skip = False
        if tag in {"p", "div", "br", "li", "h1", "h2", "h3", "h4", "tr"}:
            self._parts.append("\n")

    def handle_data(self, data):
        if not self._skip and data.strip():
            self._parts.append(data.strip() + " ")

    def text(self) -> str:
        return re.sub(r"\n{3,}", "\n\n", "".join(self._parts)).strip()


def read_docx_bytes(content: bytes) -> str:
    import xml.etree.ElementTree as ET

    try:
        with zipfile.ZipFile(BytesIO(content)) as archive:
            with archive.open("word/document.xml") as doc_xml:
                xml = doc_xml.read()
        tree = ET.fromstring(xml)
        paragraphs = []
        ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
        for paragraph in tree.iter(f"{ns}p"):
            texts = [node.text for node in paragraph.iter(f"{ns}t") if node.text]
            if texts:
                paragraphs.append("".join(texts))
        return "\n".join(paragraphs)
    except Exception:
        return ""


def read_pdf_bytes(content: bytes) -> str:
    try:
        from PyPDF2 import PdfReader
    except ImportError:
        return ""
    try:
        reader = PdfReader(BytesIO(content))
        return "\n".join(p.extract_text() or "" for p in reader.pages)
    except Exception:
        return ""


def extract_file_bytes(filename: str, content: bytes) -> str:
    ext = Path(filename).suffix.lower()
    if ext in {".txt", ".csv", ".md", ".py", ".json", ".rst", ".yml", ".yaml"}:
        return content.decode("utf-8", errors="ignore")
    if ext == ".docx":
        return read_docx_bytes(content)
    if ext == ".pdf":
        return read_pdf_bytes(content)
    raise ValueError(f"Unsupported file type: {ext or '(none)'}. Use PDF, DOCX, TXT, or CSV.")


def extract_ipynb_text(path: Path) -> str:
    try:
        data = json.loads(path.read_text(encoding="utf-8", errors="ignore"))
    except Exception:
        return ""
    parts = []
    for cell in data.get("cells", []):
        src = cell.get("source", [])
        if isinstance(src, list):
            parts.append("".join(src))
        elif isinstance(src, str):
            parts.append(src)
    return "\n".join(parts)


def fetch_web_text(url: str) -> tuple[str, str]:
    parsed = urlparse(url.strip())
    if parsed.scheme not in {"http", "https"}:
        raise ValueError("URL must start with http:// or https://")

    r = requests.get(
        url.strip(),
        headers={"User-Agent": "OmniAgentAI-RAG/1.0"},
        timeout=20,
    )
    r.raise_for_status()
    content_type = (r.headers.get("content-type") or "").lower()
    raw = r.content[:MAX_WEB_BYTES]

    if "html" in content_type or raw.lstrip()[:15].lower().startswith(b"<!doctype") or b"<html" in raw[:500].lower():
        parser = _HTMLTextExtractor()
        parser.feed(raw.decode("utf-8", errors="ignore"))
        text = parser.text()
    else:
        text = raw.decode("utf-8", errors="ignore")

    if not text.strip():
        raise ValueError("No readable text found at URL.")
    title = parsed.netloc + parsed.path
    return title, text


def collect_github_repo_text(repo_path: Path) -> list[tuple[str, str]]:
    documents: list[tuple[str, str]] = []
    count = 0
    for path in repo_path.rglob("*"):
        if count >= MAX_REPO_FILES:
            break
        if not path.is_file():
            continue
        if any(part in IGNORE_DIRS for part in path.parts):
            continue
        if path.stat().st_size > MAX_FILE_BYTES:
            continue
        ext = path.suffix.lower()
        if ext == ".ipynb":
            text = extract_ipynb_text(path)
        elif ext in TEXT_EXTENSIONS:
            text = path.read_text(encoding="utf-8", errors="ignore")
        else:
            continue
        if not text.strip():
            continue
        rel = str(path.relative_to(repo_path)).replace("\\", "/")
        documents.append((rel, text))
        count += 1
    return documents


def ingest_github_repo(repo_ref: str, clone: bool = True) -> tuple[str, list[tuple[str, str]]]:
    tool = GitHubTool()
    parsed = tool.parse_repo_ref(repo_ref)
    if not parsed:
        raise ValueError("Invalid GitHub URL or owner/repo.")

    if clone:
        result = tool.clone_repo(repo_ref)
        if result.get("error"):
            raise ValueError(result["error"])
        repo_path = Path(result["path"])
    else:
        owner, repo = parsed.split("/", 1)
        from config import WORKSPACE_DIR
        candidate = WORKSPACE_DIR / "repos" / f"{owner}_{repo}"
        if candidate.exists():
            repo_path = candidate
        else:
            result = tool.clone_repo(repo_ref)
            if result.get("error"):
                raise ValueError(result["error"])
            repo_path = Path(result["path"])

    docs = collect_github_repo_text(repo_path)
    if not docs:
        raise ValueError("No text files found in repository for RAG indexing.")
    return parsed, docs
