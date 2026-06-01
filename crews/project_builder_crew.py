import re
from pathlib import Path

from agents.architecture_agent import ArchitectureAgent
from agents.autonomous_builder_agent import AutonomousBuilderAgent
from agents.project_builder_agent import ProjectBuilderAgent
from agents.project_templates import match_template_from_query, scaffold_template
from agents.reviewer_agent import ReviewerAgent
from agents.task_decomposition_agent import TaskDecompositionAgent
from agents.testgen_agent import TestGenAgent
from config import WORKSPACE_DIR

PROJECTS_ROOT = WORKSPACE_DIR / "projects"


class ProjectBuilderCrew:
    def __init__(self):
        self.decomposer = TaskDecompositionAgent()
        self.architect = ArchitectureAgent()
        self.builder = AutonomousBuilderAgent()
        self.template_builder = ProjectBuilderAgent()
        self.testgen = TestGenAgent()
        self.reviewer = ReviewerAgent()

    def run(self, user_request: str) -> dict:
        user_request = (user_request or "").strip()
        if not user_request:
            return {"error": "Describe the project to build.", "needs_input": True}

        pipeline = [
            "Task Decomposition Agent",
            "Architecture Agent",
            "Code Generator",
            "Unit Test Generator",
            "Reviewer",
        ]

        plan_result = self.decomposer.run(user_request)
        if plan_result.get("error"):
            return plan_result
        plan_text = plan_result.get("plan", "")

        arch_result = self.architect.run(user_request, plan_text)
        architecture = arch_result.get("architecture", "")

        template_id = match_template_from_query(user_request)
        if template_id:
            built = self.template_builder.run(user_request, template=template_id)
            if built.get("error"):
                return built
            project_name = built.get("project_name", template_id)
            files_written = [
                {"file": f, "path": str(PROJECTS_ROOT / project_name / f), "status": "template"}
                for f in built.get("files", [])
            ]
            mode = f"template:{template_id}"
        else:
            project_name = self._parse_project_name(plan_text) or self._guess_project_name(user_request)
            files = self._parse_files_from_plan(plan_text) or self._default_files(user_request)
            files_written = []
            for filename, description in files:
                files_written.append(
                    self.builder.build_file(filename, description, project_name=project_name)
                )
            mode = "llm_files"

        test_note = ""
        app_py = PROJECTS_ROOT / project_name / "app.py"
        if app_py.exists():
            test_result = self.testgen.run(f"Generate tests for {app_py}")
            test_note = test_result.get("test_file", "")
            if test_result.get("test_file"):
                files_written.append(
                    {"file": Path(test_result["test_file"]).name, "path": test_result["test_file"], "status": "tests"}
                )

        review = self.reviewer.review(
            code=str(files_written),
            observation=f"{plan_text}\n\n{architecture}",
        )

        file_list = "\n".join(f"- `{f.get('file')}` ({f.get('status', 'created')})" for f in files_written)
        final = (
            f"# Autonomous Project Builder\n\n"
            f"**Mode:** {mode}\n"
            f"**Project:** `{project_name}`\n"
            f"**Location:** `workspace/projects/{project_name}/`\n\n"
            f"## Pipeline\n" + "\n".join(f"1. {s}" for s in pipeline) + "\n\n"
            f"## Task decomposition\n{plan_text}\n\n"
            f"## Architecture\n{architecture}\n\n"
            f"## Files\n{file_list}\n\n"
            f"## Tests\n{test_note or 'See tests/ folder'}\n\n"
            f"## Review\n{review}"
        )

        return {
            "plan": plan_result,
            "architecture": architecture,
            "template": template_id,
            "project_name": project_name,
            "created_files": files_written,
            "review": review,
            "pipeline": pipeline,
            "final": final,
            "skip_summarize": True,
        }

    def _parse_project_name(self, plan_text: str) -> str | None:
        m = re.search(r"Project Name:\s*(.+)", plan_text, re.I)
        if m:
            return m.group(1).strip().split("\n")[0].strip()
        return None

    def _guess_project_name(self, request: str) -> str:
        if "bank" in request.lower():
            return "banking_app"
        words = re.findall(r"[a-z]{3,}", request.lower())[:3]
        return "_".join(words) if words else "generated_project"

    def _parse_files_from_plan(self, plan_text: str) -> list[tuple[str, str]]:
        files = []
        section = False
        for line in plan_text.splitlines():
            if re.match(r"Files To Create:", line, re.I):
                section = True
                continue
            if section and re.match(r"^[A-Za-z].*:", line) and "Files" not in line:
                break
            if not section:
                continue
            m = re.match(r"^\s*\d+[\.)]\s*(.+)", line)
            if not m:
                continue
            entry = m.group(1).strip()
            if " - " in entry:
                path, desc = entry.split(" - ", 1)
            elif ":" in entry and ("." in entry.split(":")[0] or "/" in entry.split(":")[0]):
                path, desc = entry.split(":", 1)
            else:
                path, desc = entry, entry
            path = path.strip().strip("`")
            if path and "." in path:
                files.append((path, desc.strip()))
        return files[:12]

    def _default_files(self, user_request: str) -> list[tuple[str, str]]:
        q = user_request.lower()
        if "bank" in q:
            return [
                ("app.py", "FastAPI banking app entry with routers"),
                ("database.py", "SQLite schema and connection"),
                ("models.py", "Pydantic models"),
                ("auth.py", "Login and JWT auth"),
                ("accounts.py", "Account routes"),
                ("transactions.py", "Transfer routes"),
                ("requirements.txt", "Dependencies"),
                ("README.md", "Setup guide"),
            ]
        if "fastapi" in q or "api" in q:
            return [
                ("app.py", "FastAPI main application"),
                ("models.py", "Pydantic models"),
                ("database.py", "SQLite database"),
                ("requirements.txt", "Dependencies"),
                ("README.md", "Documentation"),
            ]
        return [
            ("app.py", "Main application"),
            ("models.py", "Data models"),
            ("README.md", "Documentation"),
        ]
