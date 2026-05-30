def score_path(path: str, route: str) -> int:
    scores={"rag":4,"mcp":4,"tool":4,"llm":1}
    if route in ["calculator","weather","coding"] and path=="tool": return 10
    if route=="rag" and path=="rag": return 10
    if route=="github" and path=="mcp": return 10
    if route in ["news","sports","travel"] and path in ["tool","mcp"]: return 7
    return scores.get(path,1)
