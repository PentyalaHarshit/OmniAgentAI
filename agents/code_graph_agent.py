from knowledge.code_graph import CodeGraph
from collections import defaultdict

class CodeGraphAgent:
    def run(self, query: str = "") -> dict:
        graph = CodeGraph("workspace").build()
        nodes = graph["nodes"]
        edges = graph["edges"]
        
        # Group edges by source file
        edges_by_source = defaultdict(list)
        for edge in edges:
            edges_by_source[edge["source"]].append(edge)
            
        tree_lines = []
        for node in nodes:
            fid = node["id"]
            tree_lines.append(fid)
            file_edges = edges_by_source[fid]
            if file_edges:
                for i, edge in enumerate(file_edges):
                    prefix = " └── " if i == len(file_edges) - 1 else " ├── "
                    tree_lines.append(f"{prefix}{edge['relation']} {edge['target']}")
                tree_lines.append("")
                
        tree_text = "\n".join(tree_lines).strip()
        
        final = (
            f"# Code Graph\n\n"
            f"**Nodes:** {len(nodes)} | **Edges:** {len(edges)}\n\n"
            f"```\n{tree_text}\n```"
        )
        
        return {
            "nodes": nodes,
            "edges": edges,
            "node_count": len(nodes),
            "edge_count": len(edges),
            "final": final,
            "tree_text": tree_text,
            "skip_summarize": True
        }
