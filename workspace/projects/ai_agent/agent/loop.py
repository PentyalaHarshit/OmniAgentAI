from agent.tools import calculator, search
from agent.memory import Memory

TOOLS = {"calculator": calculator, "search": search}

class Agent:
    def __init__(self):
        self.memory = Memory()

    def run(self, query: str) -> str:
        self.memory.add("user", query)
        q = query.lower()
        if "calculate" in q or any(c in q for c in "+-*/"):
            expr = query.split("calculate", 1)[-1].strip() or query
            out = calculator(expr)
        elif "search" in q:
            out = search(query)
        else:
            out = f"Agent received: {query}. Try 'calculate 2+2' or 'search Python'."
        self.memory.add("assistant", out)
        return out
