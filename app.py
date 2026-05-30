from fastapi import FastAPI, Request, UploadFile, File, Form
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from pydantic import BaseModel
from io import BytesIO
import zipfile
import xml.etree.ElementTree as ET
from config import KNOWLEDGE_DIR

app = FastAPI(title="OmniAgentAI")
app.mount("/static", StaticFiles(directory="frontend/static"), name="static")

try:
    from agents.router_agent import RouterAgent
    from react.react_loop import ReActLoop
    from memory.chat_memory import ChatMemory
    
    router_agent = RouterAgent()
    react_loop = ReActLoop()
    memory = ChatMemory()
except Exception as e:
    print(f"Error initializing agents: {e}")
    router_agent = None
    react_loop = None
    memory = None

class ChatRequest(BaseModel):
    message: str


class ResumeCompareRequest(BaseModel):
    resume: str
    job_description: str


class GitHubAnalyzeRequest(BaseModel):
    repo: str = ""
    local_path: str = ""

@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    with open("frontend/templates/index.html", "r") as f:
        return f.read()

def _read_docx_text(content: bytes) -> str:
    try:
        with zipfile.ZipFile(BytesIO(content)) as archive:
            with archive.open('word/document.xml') as doc_xml:
                xml = doc_xml.read()
        tree = ET.fromstring(xml)
        paragraphs = []
        for paragraph in tree.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p'):
            texts = [node.text for node in paragraph.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t') if node.text]
            if texts:
                paragraphs.append(''.join(texts))
        return '\n'.join(paragraphs)
    except Exception:
        return ''


def _read_pdf_text(content: bytes) -> str:
    try:
        from PyPDF2 import PdfReader
    except ImportError:
        return ''
    try:
        reader = PdfReader(BytesIO(content))
        text = []
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text.append(page_text)
        return '\n'.join(text)
    except Exception:
        return ''


def _read_text_file(content: bytes, encoding: str = 'utf-8') -> str:
    return content.decode(encoding, errors='ignore')


async def _extract_upload_text(file: UploadFile) -> tuple[str, str]:
    uploaded_name = Path(file.filename).name
    ext = Path(uploaded_name).suffix.lower()
    content = await file.read()

    if ext == '.txt':
        text = _read_text_file(content)
    elif ext == '.csv':
        text = _read_text_file(content)
    elif ext == '.docx':
        text = _read_docx_text(content)
    elif ext == '.pdf':
        text = _read_pdf_text(content)
    else:
        raise ValueError("Unsupported file type. Upload PDF, DOCX, TXT, or CSV.")

    if not text.strip():
        raise ValueError("Uploaded file could not be read or contained no text.")

    return uploaded_name, text


@app.post('/extract-text')
async def extract_text(file: UploadFile = File(...)):
    try:
        uploaded_name, text = await _extract_upload_text(file)
        return {"file": uploaded_name, "text": text}
    except ValueError as e:
        return JSONResponse({"error": str(e)}, status_code=400)
    except Exception as e:
        return JSONResponse({"error": f"Internal error: {e}"}, status_code=500)


@app.post('/upload')
async def upload_file(file: UploadFile = File(...)):
    if router_agent is None or react_loop is None:
        return JSONResponse({"error": "Server not fully initialized"}, status_code=500)

    try:
        uploaded_name, text = await _extract_upload_text(file)
    except ValueError as e:
        return JSONResponse({"error": str(e)}, status_code=400)

    KNOWLEDGE_DIR.mkdir(parents=True, exist_ok=True)
    save_name = Path(uploaded_name).stem + '.txt'
    save_path = KNOWLEDGE_DIR / save_name
    counter = 1
    while save_path.exists():
        save_path = KNOWLEDGE_DIR / f"{Path(uploaded_name).stem}_{counter}.txt"
        counter += 1

    save_path.write_text(text, encoding='utf-8', errors='ignore')

    if hasattr(react_loop, 'rag') and hasattr(react_loop.rag, 'rag'):
        try:
            react_loop.rag.rag.add_document(save_path.name, text)
        except Exception:
            pass

    return {
        "message": "Uploaded document added to RAG knowledge.",
        "file": uploaded_name,
        "stored_as": str(save_path),
        "preview": text[:500]
    }


@app.post("/github/analyze")
def github_analyze(payload: GitHubAnalyzeRequest):
    try:
        from agents.github_agent import GitHubAgent

        agent = GitHubAgent()
        repo = payload.repo.strip()
        local_path = payload.local_path.strip()
        result = agent.analyze(
            repo_ref=repo or None,
            local_path=local_path or None,
        )
        if result.get("error"):
            return JSONResponse({"error": result["error"]}, status_code=400)

        return {
            "route": "github",
            "result": result,
            "final": result.get("final", result.get("analysis", "")),
        }
    except Exception as e:
        return JSONResponse({"error": f"Internal error: {e}"}, status_code=500)


@app.post("/resume/compare")
def resume_compare(payload: ResumeCompareRequest):
    try:
        from agents.resume_job_agent import ResumeJobAgent

        agent = ResumeJobAgent()
        result = agent.compare(
            payload.resume.strip(),
            payload.job_description.strip(),
        )
        if result.get("error"):
            return JSONResponse({"error": result["error"]}, status_code=400)

        analysis = result.get("analysis", "")
        score = result.get("match_percent")
        final = f"Match (keywords): {score}%\n\n{analysis}" if score is not None else analysis

        return {
            "route": "resume",
            "match_percent": score,
            "keyword_overlap": result.get("keyword_overlap"),
            "result": result,
            "final": final,
        }
    except Exception as e:
        return JSONResponse({"error": f"Internal error: {e}"}, status_code=500)


@app.post("/chat")
def chat(payload: ChatRequest):
    query = payload.message.strip()
    if not query:
        return JSONResponse({"error": "Empty message"}, status_code=400)
    try:
        if router_agent is None or react_loop is None or memory is None:
            return JSONResponse({"error": "Server not fully initialized"}, status_code=500)

        route = router_agent.route(query)
        result = react_loop.run(query=query, route=route)
        try:
            memory.save(query, str(result))
        except Exception:
            # Don't fail the whole request if saving memory fails
            pass

        return {"route": route, "result": result}
    except Exception as e:
        return JSONResponse({"error": f"Internal error: {e}"}, status_code=500)

@app.get("/history")
def history(limit: int = 20):
    return {"history": memory.recent(limit)}
