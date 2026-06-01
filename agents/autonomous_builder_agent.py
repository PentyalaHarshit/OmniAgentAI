import re
from pathlib import Path

from config import WORKSPACE_DIR
from llm import ask_llm, is_llm_unavailable

PROJECTS_ROOT = WORKSPACE_DIR / "projects"


class AutonomousBuilderAgent:
    def __init__(self):
        pass

    def build_file(self, filename: str, description: str, project_name: str = "generated_project"):
        filename = filename.replace("\\", "/").lstrip("/")
        project_dir = PROJECTS_ROOT / self._safe_name(project_name)
        project_dir.mkdir(parents=True, exist_ok=True)

        prompt = f"""
Create production-ready Python code for this file.

File name:
{filename}

Description:
{description}

Return ONLY code. No markdown fences. No explanation.
"""
        code = ask_llm(prompt, timeout=90)
        code = self._strip_fences(code)

        if is_llm_unavailable(code) or not code.strip():
            code = self._stub_file(filename, description)

        target = project_dir / filename
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(code, encoding="utf-8")

        return {
            "file": filename,
            "path": str(target),
            "status": "created",
        }

    def _safe_name(self, name: str) -> str:
        cleaned = re.sub(r"[^\w.-]+", "_", (name or "generated_project").lower()).strip("_")
        return cleaned[:60] or "generated_project"

    def _strip_fences(self, code: str) -> str:
        code = (code or "").strip()
        if code.startswith("```"):
            lines = code.split("\n")
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            code = "\n".join(lines)
        return code

    def _stub_file(self, filename: str, description: str) -> str:
        if filename.endswith(".md"):
            return f"# {filename}\n\n{description}\n"
        if filename.endswith(".py"):
            return f'"""{description}"""\n\n\ndef main():\n    pass\n\nif __name__ == "__main__":\n    main()\n'
        return f"# {description}\n"
