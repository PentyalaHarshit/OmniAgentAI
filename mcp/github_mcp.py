from agents.github_agent import GitHubAgent


class GitHubMCP:
    def __init__(self):
        self.agent = GitHubAgent()

    def run(self, query: str):
        result = self.agent.run(query)
        result["mcp"] = "github"
        if result.get("final"):
            result["result"] = result["final"]
        elif result.get("analysis"):
            result["result"] = result["analysis"]
        elif result.get("answer"):
            result["result"] = result["answer"]
        return result
