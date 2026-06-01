from knowledge.code_graph import CodeGraph

graph = CodeGraph("workspace")
result = graph.build()

print("Nodes:", len(result["nodes"]))
print("Edges:", len(result["edges"]))
print("Node Count Stat:", result["node_count"])
print("Edge Count Stat:", result["edge_count"])

print("\nSample Edges:")
for edge in result["edges"][:20]:
    print(edge)
