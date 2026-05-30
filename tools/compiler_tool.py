import subprocess
from config import WORKSPACE_DIR, TEMP_DIR

class CompilerTool:
    def run(self, filename="main.py", input_data="", workspace=False):
        """Run a Python file. Coding agents use TEMP_DIR for main.py unless workspace=True."""
        if workspace or filename != "main.py":
            path = WORKSPACE_DIR / filename
        else:
            path = TEMP_DIR / filename
        if not path.exists():
            return {"stdout":"", "stderr":f"File not found: {path}", "returncode":1}
        try:
            stdin = input_data if input_data is not None else ""
            if stdin and not stdin.endswith("\n"):
                stdin += "\n"
            r = subprocess.run(
                ["python", str(path)],
                input=stdin,
                capture_output=True,
                text=True,
                timeout=10,
            )
            return {"stdout": r.stdout.strip(), "stderr": r.stderr.strip(), "returncode": r.returncode}
        except subprocess.TimeoutExpired:
            return {"stdout":"", "stderr":"Time limit exceeded", "returncode":124}
