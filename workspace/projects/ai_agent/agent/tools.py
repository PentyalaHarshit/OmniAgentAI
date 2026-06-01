def calculator(expr: str) -> str:
    allowed = set("0123456789+-*/(). ")
    if not all(c in allowed for c in expr):
        return "Invalid expression"
    try:
        return str(eval(expr, {"__builtins__": {}}))
    except Exception as e:
        return str(e)

def search(query: str) -> str:
    return f"[search stub] Results for: {query}"
