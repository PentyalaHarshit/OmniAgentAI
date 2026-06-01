from agents.project_templates import scaffold_template, list_templates, BUILDER_TEMPLATES
from agents.project_builder_agent import ProjectBuilderAgent
from pathlib import Path
import tempfile
import shutil


def test_list_templates():
    ids = {t["id"] for t in list_templates()}
    assert "fastapi_app" in ids
    assert "saas_product" in ids
    assert len(ids) == 6


def test_scaffold_fastapi_has_main():
    plan = scaffold_template("fastapi_app", "")
    assert plan["project_name"] == "fastapi_app"
    assert "app/main.py" in plan["files"]
    assert "fastapi" in plan["files"]["requirements.txt"]


def test_build_template_writes_files(tmp_path, monkeypatch):
    root = tmp_path / "projects"
    monkeypatch.setattr("agents.project_builder_agent.PROJECTS_ROOT", root)
    result = ProjectBuilderAgent().run("", template="rag_system")
    assert "error" not in result
    assert (root / "rag_system" / "rag" / "store.py").exists()
    assert (root / "rag_system" / "README.md").exists()
