import ast
from pathlib import Path


class CodeGraph:

    def __init__(self, root="workspace"):
        self.root = Path(root)

    def build(self):
        nodes = []
        edges = []

        for py_file in self.root.rglob("*.py"):

            file_name = str(py_file.relative_to(self.root)).replace("\\", "/")

            nodes.append({
                "id": file_name,
                "type": "file"
            })

            try:
                tree = ast.parse(
                    py_file.read_text(
                        encoding="utf-8",
                        errors="ignore"
                    )
                )
            except Exception:
                continue

            for node in ast.walk(tree):

                if isinstance(node, ast.Import):
                    for imp in node.names:
                        edges.append({
                            "source": file_name,
                            "target": imp.name,
                            "relation": "imports"
                        })

                elif isinstance(node, ast.ImportFrom):

                    if node.module:

                        edges.append({
                            "source": file_name,
                            "target": node.module,
                            "relation": "imports"
                        })

                elif isinstance(node, ast.FunctionDef):

                    edges.append({
                        "source": file_name,
                        "target": node.name,
                        "relation": "defines_function"
                    })

                elif isinstance(node, ast.ClassDef):

                    edges.append({
                        "source": file_name,
                        "target": node.name,
                        "relation": "defines_class"
                    })

        return {
            "nodes": nodes,
            "edges": edges,
            "node_count": len(nodes),
            "edge_count": len(edges)
        }