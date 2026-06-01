import json
import re
from pathlib import Path

from config import WORKSPACE_DIR
from llm import ask_llm, is_llm_unavailable
from agents.project_templates import BUILDER_TEMPLATES, list_templates, scaffold_template

PROJECTS_ROOT = WORKSPACE_DIR / "projects"


class ProjectBuilderAgent:
    """Autonomous project scaffolder — templates or custom spec."""

    def list_modes(self) -> list[dict]:
        return list_templates()

    def run(self, spec: str, template: str | None = None) -> dict:
        template = (template or "").strip().lower().replace(" ", "_")
        spec = (spec or "").strip()

        if template:
            if template not in BUILDER_TEMPLATES:
                return {
                    "error": f"Unknown template '{template}'. "
                    f"Valid: {', '.join(BUILDER_TEMPLATES.keys())}",
                }
            plan = scaffold_template(template, spec)
            mode_label = BUILDER_TEMPLATES[template]["label"]
            if not plan:
                return {"error": "Template scaffold failed."}
        else:
            if not spec:
                return {
                    "error": "Pick a builder template or describe your project.",
                    "needs_input": True,
                    "templates": list_templates(),
                }
            mode_label = "Custom build"
            plan = self._llm_plan(spec)

        name = plan.get("project_name") or self._project_name(spec or template)
        project_dir = PROJECTS_ROOT / name
        project_dir.mkdir(parents=True, exist_ok=True)

        files_written = self._write_files(project_dir, plan)
        description = plan.get("description", spec[:200] if spec else mode_label)

        final = (
            f"# {mode_label}\n\n"
            f"**Project:** `{name}`\n"
            f"**Location:** `workspace/projects/{name}`\n\n"
            f"{description}\n\n"
            f"### Files created ({len(files_written)})\n"
            + "\n".join(f"- `{f}`" for f in files_written)
        )

        return {
            "template": template or None,
            "mode": mode_label,
            "project_name": name,
            "project_path": str(project_dir),
            "files": files_written,
            "final": final,
            "skip_summarize": True,
        }

    def _write_files(self, project_dir: Path, plan: dict) -> list[str]:
        written = []
        files = plan.get("files") or {}
        if isinstance(files, list):
            for item in files[:12]:
                rel = item.get("path", "").replace("\\", "/").lstrip("/")
                if rel:
                    self._write_one(project_dir, rel, item.get("content", ""))
                    written.append(rel)
        else:
            for rel, content in files.items():
                self._write_one(project_dir, rel, content)
                written.append(rel)
        return written

    def _write_one(self, root: Path, rel: str, content: str):
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content or "", encoding="utf-8")

    def _llm_plan(self, spec: str) -> dict:
        name = self._project_name(spec)
        plan_prompt = f"""Design a minimal but complete project scaffold.

Specification:
{spec}

Return JSON only:
{{
  "project_name": "{name}",
  "description": "...",
  "files": [
    {{"path": "README.md", "content": "..."}}
  ]
}}
Max 8 files. Python preferred.
"""
        raw = ask_llm(
            plan_prompt,
            system="You output only valid JSON for project scaffolding.",
            timeout=120,
        )
        parsed = self._parse_json(raw)
        if parsed:
            return parsed
        return {
            "project_name": name,
            "description": spec[:200],
            "files": self._minimal_files(name, spec),
        }

    def _minimal_files(self, name: str, spec: str) -> dict:
        return {
            "README.md": f"# {name}\n\n{spec}\n",
            "requirements.txt": "python-dotenv\n",
            "src/main.py": f'print("Project {name} ready")\n',
        }

    def _project_name(self, spec: str) -> str:
        m = re.search(r"project\s+name[:\s]+([\w-]+)", spec, re.I)
        if m:
            return m.group(1).lower()
        words = re.findall(r"[a-z]{3,}", spec.lower())[:3]
        return "_".join(words) or "new_app"

    def _parse_json(self, raw: str) -> dict | None:
        if not raw or is_llm_unavailable(raw):
            return None
        text = raw.strip()
        if "```" in text:
            m = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
            if m:
                text = m.group(1)
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return None
