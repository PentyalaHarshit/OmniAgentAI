from fastapi import FastAPI, Request, UploadFile, File
from typing import List
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from pydantic import BaseModel
import time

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
    clone: bool = False


class RAGWebRequest(BaseModel):
    urls: str


class RAGGitHubRequest(BaseModel):
    repo: str
    clone: bool = True


class AgentQueryRequest(BaseModel):
    query: str = ""


class GraphQueryRequest(BaseModel):
    term: str


class ProjectBuildRequest(BaseModel):
    spec: str = ""
    template: str = ""


def _rag_engine():
    if react_loop is not None and hasattr(react_loop, "rag"):
        return react_loop.rag.rag
    from rag.rag_engine import RAGEngine

    return RAGEngine()


def _build_execution(route: str, result: dict, duration_ms: int, routing: dict | None = None) -> dict:
    from agents.router_agent import ROUTE_LABELS

    tot = result.get("tot_plan") or {}
    selected = tot.get("selected") or {}
    agent_label = (routing or {}).get("agent_label") or ROUTE_LABELS.get(route, route)
    router_method = (routing or {}).get("method", "keyword")

    raw = result.get("raw_result") or {}
    if route == "project_builder" and isinstance(raw, dict) and raw.get("pipeline"):
        steps = [
            {"id": 1, "name": "Router", "status": "completed", "detail": f"{route} ({router_method}) → {agent_label}"},
        ]
        for i, name in enumerate(raw.get("pipeline", []), start=2):
            steps.append({"id": i, "name": name, "status": "completed", "detail": "Completed"})
    else:
        steps = [
            {"id": 1, "name": "Router", "status": "completed", "detail": f"{route} ({router_method}) → {agent_label}"},
            {
                "id": 2,
                "name": "Planner (Tree of Thoughts)",
                "status": "completed",
                "detail": selected.get("path", "llm") + ": " + (selected.get("reason") or ""),
            },
            {"id": 3, "name": agent_label, "status": "completed", "detail": "Executed specialist agent"},
            {"id": 4, "name": "Summarizer", "status": "completed", "detail": "Formatted final response"},
        ]
    return {
        "route": route,
        "agent_label": agent_label,
        "router_method": router_method,
        "steps": steps,
        "tot_plan": tot,
        "raw_result": raw,
        "final": result.get("final"),
        "duration_ms": duration_ms,
    }

@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    with open("frontend/templates/index.html", "r", encoding="utf-8") as f:
        return f.read()

async def _extract_upload_text(file: UploadFile) -> tuple[str, str]:
    from rag.loaders import extract_file_bytes

    uploaded_name = Path(file.filename).name
    content = await file.read()
    text = extract_file_bytes(uploaded_name, content)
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


@app.post("/rag/upload")
async def rag_upload_files(files: List[UploadFile] = File(...)):
    if not files:
        return JSONResponse({"error": "No files selected"}, status_code=400)
    try:
        engine = _rag_engine()
        ingested = []
        for file in files:
            uploaded_name, text = await _extract_upload_text(file)
            meta = engine.add_document(uploaded_name, text)
            ingested.append(meta)
        return {
            "message": f"Indexed {len(ingested)} file(s) into RAG.",
            "sources": ingested,
            "stats": engine.stats(),
        }
    except ValueError as e:
        return JSONResponse({"error": str(e)}, status_code=400)
    except Exception as e:
        return JSONResponse({"error": f"Internal error: {e}"}, status_code=500)


@app.post("/rag/github")
def rag_ingest_github(payload: RAGGitHubRequest):
    repo = payload.repo.strip()
    if not repo:
        return JSONResponse({"error": "Repository URL or owner/repo required"}, status_code=400)
    try:
        engine = _rag_engine()
        meta = engine.ingest_github(repo, clone=payload.clone)
        return {
            "message": f"Indexed GitHub repo {meta.get('title')}",
            "source": meta,
            "stats": engine.stats(),
        }
    except ValueError as e:
        return JSONResponse({"error": str(e)}, status_code=400)
    except Exception as e:
        return JSONResponse({"error": f"Internal error: {e}"}, status_code=500)


@app.post("/rag/web")
def rag_ingest_web(payload: RAGWebRequest):
    urls = [u.strip() for u in payload.urls.replace("\n", ",").split(",") if u.strip()]
    if not urls:
        return JSONResponse({"error": "At least one URL required"}, status_code=400)
    try:
        engine = _rag_engine()
        ingested = []
        errors = []
        for url in urls:
            try:
                ingested.append(engine.ingest_web(url))
            except ValueError as e:
                errors.append({"url": url, "error": str(e)})
        if not ingested and errors:
            return JSONResponse({"error": errors[0]["error"]}, status_code=400)
        return {
            "message": f"Indexed {len(ingested)} web page(s).",
            "sources": ingested,
            "errors": errors,
            "stats": engine.stats(),
        }
    except Exception as e:
        return JSONResponse({"error": f"Internal error: {e}"}, status_code=500)


@app.get("/rag/sources")
def rag_list_sources():
    engine = _rag_engine()
    return {"sources": engine.list_sources(), "stats": engine.stats()}


@app.post('/upload')
async def upload_file(file: UploadFile = File(...)):
    """Backward-compatible single-file upload."""
    result = await rag_upload_files([file])
    if isinstance(result, JSONResponse):
        return result
    first = (result.get("sources") or [{}])[0]
    return {
        "message": result.get("message"),
        "file": first.get("title"),
        "stats": result.get("stats"),
        "preview": "",
    }


@app.post("/github/analyze")
def github_analyze(payload: GitHubAnalyzeRequest):
    try:
        from agents.github_agent import GitHubAgent

        agent = GitHubAgent()
        repo = payload.repo.strip()
        local_path = payload.local_path.strip()
        if payload.clone and repo:
            result = agent.clone_and_analyze(repo)
        else:
            result = agent.analyze(
                repo_ref=repo or None,
                local_path=local_path or None,
            )
        if result.get("error"):
            return JSONResponse({"error": result["error"]}, status_code=400)

        return {
            "route": "github",
            "health_score": result.get("health_score"),
            "health_grade": result.get("health_grade"),
            "health": result.get("health"),
            "clone": (result.get("facts") or {}).get("clone"),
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
        ats = result.get("ats_score")
        final = analysis
        if ats is not None:
            final = f"ATS score: {ats}/100\nKeyword match: {score}%\n\n{analysis}"

        return {
            "route": "resume",
            "match_percent": score,
            "ats_score": ats,
            "ats": result.get("ats"),
            "keyword_overlap": result.get("keyword_overlap"),
            "result": result,
            "final": final,
        }
    except Exception as e:
        return JSONResponse({"error": f"Internal error: {e}"}, status_code=500)


def _agent_result(route: str, result: dict):
    if result.get("error"):
        return JSONResponse({"error": result["error"]}, status_code=400)
    return {"route": route, "result": result, "final": result.get("final", "")}


@app.post("/agents/debate")
def agent_debate(payload: AgentQueryRequest):
    from agents.debate_agent import DebateAgent

    return _agent_result("debate", DebateAgent().run(payload.query))


@app.post("/agents/testgen")
def agent_testgen(payload: AgentQueryRequest):
    from agents.testgen_agent import TestGenAgent

    return _agent_result("testgen", TestGenAgent().run(payload.query))


@app.post("/agents/refactor")
def agent_refactor(payload: AgentQueryRequest):
    from agents.refactor_agent import RefactorAgent

    return _agent_result("refactor", RefactorAgent().run(payload.query))


@app.post("/agents/knowledge-graph/build")
def agent_graph_build():
    from agents.knowledge_graph_agent import KnowledgeGraphAgent

    return _agent_result("knowledge_graph", KnowledgeGraphAgent().build())


@app.post("/agents/code-graph")
def agent_code_graph():
    from agents.code_graph_agent import CodeGraphAgent

    return _agent_result("code_graph", CodeGraphAgent().run())


@app.post("/agents/knowledge-graph/query")
def agent_graph_query(payload: GraphQueryRequest):
    from agents.knowledge_graph_agent import KnowledgeGraphAgent

    return _agent_result("knowledge_graph", KnowledgeGraphAgent().query(payload.term))


@app.get("/agents/project-builder/templates")
def agent_project_templates():
    from agents.project_builder_agent import ProjectBuilderAgent

    return {"templates": ProjectBuilderAgent().list_modes()}


@app.post("/agents/project-builder")
def agent_project_builder(payload: ProjectBuildRequest):
    """Templates use instant scaffold; custom spec uses decompose + build crew."""
    template = (payload.template or "").strip().lower().replace(" ", "_")
    if template:
        from agents.project_builder_agent import ProjectBuilderAgent

        return _agent_result(
            "project_builder",
            ProjectBuilderAgent().run(payload.spec, template=template),
        )

    from crews.project_builder_crew import ProjectBuilderCrew

    spec = payload.spec.strip() or "Build a FastAPI application with SQLite"
    return _agent_result("project_builder", ProjectBuilderCrew().run(spec))


@app.get("/agents/knowledge-graph/export")
def agent_graph_export():
    from knowledge.graph_store import get_graph_store

    store = get_graph_store()
    return {
        "mermaid": store.to_mermaid(),
        "stats": {"nodes": len(store.nodes), "edges": len(store.edges)},
    }


@app.post("/chat")
def chat(payload: ChatRequest):
    query = payload.message.strip()
    if not query:
        return JSONResponse({"error": "Empty message"}, status_code=400)
    try:
        if router_agent is None or react_loop is None or memory is None:
            return JSONResponse({"error": "Server not fully initialized"}, status_code=500)

        started = time.time()
        routing = router_agent.route_with_meta(query)
        route = routing["route"]
        result = react_loop.run(query=query, route=route)
        duration_ms = int((time.time() - started) * 1000)
        execution = _build_execution(route, result, duration_ms, routing=routing)

        try:
            memory.save(query, str(result))
        except Exception:
            pass

        payload = {
            "route": route,
            "routing": routing,
            "agent_label": routing.get("agent_label", route),
            "result": result,
            "execution": execution,
        }
        if route == "resume" and isinstance(result.get("raw_result"), dict):
            raw = result["raw_result"]
            payload["ats_score"] = raw.get("ats_score")
            payload["match_percent"] = raw.get("match_percent")
        if route == "github" and isinstance(result.get("raw_result"), dict):
            raw = result["raw_result"]
            payload["health_score"] = raw.get("health_score")
            payload["health_grade"] = raw.get("health_grade")
        return payload
    except Exception as e:
        return JSONResponse({"error": f"Internal error: {e}"}, status_code=500)

@app.get("/history")
def history(limit: int = 20):
    return {"history": memory.recent(limit)}
