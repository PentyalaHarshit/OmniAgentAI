import subprocess
from config import WORKSPACE_DIR, TEMP_DIR

class CompilerTool:
    def run(self, filename="main.py", input_data=""):
        if filename == "main.py":
            path = TEMP_DIR / filename
        else:
            path = WORKSPACE_DIR / filename
        if not path.exists():
            return {"stdout":"", "stderr":f"File not found: {path}", "returncode":1}
        try:
            r = subprocess.run(["python", str(path)], input=input_data, capture_output=True, text=True, timeout=10)
            return {"stdout": r.stdout.strip(), "stderr": r.stderr.strip(), "returncode": r.returncode}
        except subprocess.TimeoutExpired:
            return {"stdout":"", "stderr":"Time limit exceeded", "returncode":124}
