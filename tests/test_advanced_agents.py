from knowledge.graph_store import KnowledgeGraphStore
from agents.project_builder_agent import ProjectBuilderAgent
from agents.router_agent import RouterAgent


def test_router_project_build_natural_language():
    r = RouterAgent()
    q = "Build a FastAPI banking backend with login, accounts, transactions, and SQLite database."
    meta = r.route_with_meta(q)
    assert meta["route"] == "project_builder"
    assert meta["agent_label"] == "Autonomous Project Builder"


def test_match_banking_template():
    from agents.project_templates import match_template_from_query

    assert match_template_from_query(
        "Build a FastAPI banking backend with login, accounts, transactions, and SQLite database."
    ) == "banking_app"


def test_router_advanced_agents():
    r = RouterAgent()
    assert r.route("Start a multi-agent debate on SQL vs NoSQL") == "debate"
    assert r.route("Generate unit tests for main.py") == "testgen"
    assert r.route("Refactor this repository structure") == "refactor"
    assert r.route("Build knowledge graph from documents") == "knowledge_graph"
    assert r.route("Autonomous project builder for a todo API") == "project_builder"
    assert r.route("Generate code graph") == "code_graph"
    assert r.route("Analyze code relationships") == "code_graph"


def test_graph_store_build_and_query(tmp_path, monkeypatch):
    path = tmp_path / "knowledge_graph.json"
    monkeypatch.setattr("knowledge.graph_store.GRAPH_PATH", path)
    store = KnowledgeGraphStore()
    store.build_from_text("Python FastAPI uses pytest for testing.", "doc1")
    assert len(store.nodes) >= 1
    result = store.query("python")
    assert result["nodes"]


def test_project_name_extraction():
    agent = ProjectBuilderAgent()
    assert "todo" in agent._project_name("Build a todo list FastAPI app")


def test_code_graph_agent():
    from agents.code_graph_agent import CodeGraphAgent
    agent = CodeGraphAgent()
    res = agent.run()
    assert "node_count" in res
    assert "edge_count" in res
    assert len(res["nodes"]) >= 0
    assert "Code Graph" in res["final"]
