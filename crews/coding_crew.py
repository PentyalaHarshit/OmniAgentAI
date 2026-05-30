from llm import ask_llm, is_llm_unavailable
from tools.compiler_tool import CompilerTool
from tools.filesystem_tool import FileSystemTool
from agents.debugging_agent import DebuggingAgent
from agents.reviewer_agent import ReviewerAgent


class CodingCrew:
    def __init__(self):
        self.compiler = CompilerTool()
        self.fs = FileSystemTool()
        self.debugger = DebuggingAgent()
        self.reviewer = ReviewerAgent()

    def algorithm_agent(self, query: str, context: str) -> str:
        prompt = f"""
You are an Algorithm Agent. Choose the best algorithm.

Problem:
{query}

RAG context:
{context}

Return:
1. Approach
2. Edge cases
3. Time complexity
4. Space complexity
"""
        algo = ask_llm(prompt)
        if is_llm_unavailable(algo) or (isinstance(algo, str) and "LLM unavailable" in algo):
            if "bfs" in query.lower() or "breadth first" in query.lower():
                return (
                    "Approach: Use a queue to visit nodes breadth-first. "
                    "Start from the source, mark visited nodes, and enqueue neighbors. "
                    "Continue until the target or all reachable nodes are processed.\n"
                    "Edge cases: empty graph, isolated nodes, cycles.\n"
                    "Time complexity: O(V + E).\n"
                    "Space complexity: O(V)."
                )
            if "dfs" in query.lower() or "depth first" in query.lower():
                return (
                    "Approach: Use recursion or a stack to traverse depth-first. "
                    "Visit a node, then recursively or iteratively visit each unvisited neighbor.\n"
                    "Edge cases: empty graph, cycles, deep recursion.\n"
                    "Time complexity: O(V + E).\n"
                    "Space complexity: O(V)."
                )
            return "LLM unavailable: fallback algorithm plan not available."
        return algo

    def coding_agent(self, query: str, algo: str) -> str:
        prompt = f"""
You are a Coding Agent.

Write ONLY Python code.
Do not use markdown.
Do not explain.

Problem:
{query}

Algorithm plan:
{algo}

If input is unclear, write a simple runnable solution.
"""
        code = ask_llm(prompt)
        if is_llm_unavailable(code) or (isinstance(code, str) and "LLM unavailable" in code):
            if "bfs" in query.lower() or "breadth first" in query.lower():
                return (
                    "from collections import deque\n"
                    "def bfs(graph, start):\n"
                    "    visited = set([start])\n"
                    "    queue = deque([start])\n"
                    "    order = []\n"
                    "    while queue:\n"
                    "        node = queue.popleft()\n"
                    "        order.append(node)\n"
                    "        for neighbor in graph.get(node, []):\n"
                    "            if neighbor not in visited:\n"
                    "                visited.add(neighbor)\n"
                    "                queue.append(neighbor)\n"
                    "    return order\n\n"
                    "def main():\n"
                    "    graph = { 'A': ['B', 'C'], 'B': ['D'], 'C': ['E'], 'D': [], 'E': [] }\n"
                    "    print(bfs(graph, 'A'))\n\n"
                    "if __name__ == '__main__':\n"
                    "    main()\n"
                )
            if "dfs" in query.lower() or "depth first" in query.lower():
                return (
                    "def dfs(graph, start):\n"
                    "    visited = set()\n"
                    "    order = []\n"
                    "    def visit(node):\n"
                    "        if node in visited:\n"
                    "            return\n"
                    "        visited.add(node)\n"
                    "        order.append(node)\n"
                    "        for neighbor in graph.get(node, []):\n"
                    "            visit(neighbor)\n"
                    "    visit(start)\n"
                    "    return order\n\n"
                    "def main():\n"
                    "    graph = { 'A': ['B', 'C'], 'B': ['D'], 'C': ['E'], 'D': [], 'E': [] }\n"
                    "    print(dfs(graph, 'A'))\n\n"
                    "if __name__ == '__main__':\n"
                    "    main()\n"
                )
            # use a fallback stub even if the LLM returned its own error string as code
            return (
                "def main():\n"
                "    print('LLM unavailable: cannot generate requested code at this time.')\n\n"
                "if __name__ == '__main__':\n"
                "    main()\n"
            )
        return code

    def run(self, query: str, context: str = "") -> dict:
        algo = self.algorithm_agent(query, context)

        code = self.coding_agent(query, algo)

        self.fs.write_file("main.py", code)

        obs = self.compiler.run(
            "main.py",
            input_data="2 3\n"
        )

        attempts = 0

        while attempts < 2 and (
            obs.get("stderr") or obs.get("returncode") != 0
        ):
            code = self.debugger.fix(query, code, obs)

            self.fs.write_file("main.py", code)

            obs = self.compiler.run(
                "main.py",
                input_data="2 3\n"
            )

            attempts += 1

        review = self.reviewer.review(code, obs)

        return {
            "algorithm": algo,
            "code": code,
            "observation": obs,
            "review": review
        }