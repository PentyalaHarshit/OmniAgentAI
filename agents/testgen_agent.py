import re
from pathlib import Path

from config import BASE_DIR, WORKSPACE_DIR
from llm import ask_llm, is_llm_unavailable

TESTS_DIR = WORKSPACE_DIR / "tests"


class TestGenAgent:
    """Generate pytest unit tests for Python modules."""

    def _resolve_module(self, query: str) -> Path | None:
        q = query.strip()
        m = re.search(r"[\w./\\-]+\.py", q)
        if m:
            name = Path(m.group(0)).name
            path = WORKSPACE_DIR / name
            if path.exists():
                return path
        default = WORKSPACE_DIR / "main.py"
        return default if default.exists() else None

    def run(self, query: str, module_path: str | None = None) -> dict:
        if module_path:
            path = Path(module_path)
            if not path.is_absolute():
                path = WORKSPACE_DIR / path.name
        else:
            path = self._resolve_module(query)

        if not path or not path.exists():
            return {
                "error": "No Python file found. Add main.py to workspace/ or specify a .py file.",
                "needs_input": True,
            }

        source = path.read_text(encoding="utf-8", errors="ignore")
        prompt = f"""Write pytest unit tests for this Python module.
Use only stdlib and pytest. Mock external I/O where needed.
Return ONLY valid Python test code (no markdown fences).

Module: {path.name}
---
{source[:10000]}
"""

        tests_code = ask_llm(
            prompt,
            system="You are an expert test engineer. Output runnable pytest code only.",
            timeout=120,
        )

        if is_llm_unavailable(tests_code):
            tests_code = self._fallback_tests(path.name, source)

        tests_code = self._strip_fences(tests_code)
        TESTS_DIR.mkdir(parents=True, exist_ok=True)
        out_name = f"test_generated_{path.stem}.py"
        out_path = TESTS_DIR / out_name
        counter = 1
        while out_path.exists() and counter < 20:
            out_path = TESTS_DIR / f"test_generated_{path.stem}_{counter}.py"
            counter += 1

        header = f'"""Auto-generated tests for {path.name}"""\nimport pytest\n\n'
        if "import pytest" not in tests_code:
            tests_code = header + tests_code
        out_path.write_text(tests_code, encoding="utf-8")

        run_result = self._try_run_pytest(out_path)

        final = (
            f"Generated tests: {out_path.relative_to(WORKSPACE_DIR.parent)}\n"
            f"Source module: {path.name}\n\n"
            f"### Pytest run\n{run_result.get('summary', 'not run')}\n\n"
            f"### Preview\n```python\n{tests_code[:1500]}\n```"
        )

        return {
            "source_file": str(path),
            "test_file": str(out_path),
            "tests_code": tests_code,
            "pytest": run_result,
            "final": final,
            "skip_summarize": True,
        }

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

    def _fallback_tests(self, module_name: str, source: str) -> str:
        mod = module_name.replace(".py", "")
        return f'''import importlib.util
from pathlib import Path

def test_module_importable():
    path = Path(__file__).resolve().parents[1] / "workspace" / "{module_name}"
    spec = importlib.util.spec_from_file_location("{mod}", path)
    assert spec is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod is not None
'''

    def _try_run_pytest(self, path: Path) -> dict:
        import subprocess

        try:
            proc = subprocess.run(
                ["python", "-m", "pytest", str(path), "-q", "--tb=short"],
                capture_output=True,
                text=True,
                timeout=30,
                cwd=str(BASE_DIR),
            )
            summary = (proc.stdout or "") + (proc.stderr or "")
            return {
                "returncode": proc.returncode,
                "summary": summary.strip() or f"exit {proc.returncode}",
                "passed": proc.returncode == 0,
            }
        except Exception as e:
            return {"summary": f"Could not run pytest: {e}", "passed": None}
