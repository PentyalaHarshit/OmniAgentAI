from config import WORKSPACE_DIR, TEMP_DIR

class FileSystemTool:
    def write_file(self, filename: str, content: str):
        # Save generated runtime code outside the watched project workspace to avoid triggering reloads.
        if filename == "main.py":
            path = TEMP_DIR / filename
        else:
            path = WORKSPACE_DIR / filename
        path.write_text(content, encoding="utf-8")
        return f"Wrote {path}"

    def read_file(self, filename: str):
        path = WORKSPACE_DIR / filename
        return path.read_text(encoding="utf-8") if path.exists() else ""
