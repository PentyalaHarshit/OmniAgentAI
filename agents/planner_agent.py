from tot.tree_of_thoughts import TreeOfThoughts

class PlannerAgent:
    def __init__(self):
        self.tot = TreeOfThoughts()

    def plan(self, query: str, route: str) -> dict:
        return self.tot.plan(query, route)
