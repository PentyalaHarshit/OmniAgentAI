from agents.router_agent import RouterAgent
from tools.github_tool import GitHubTool


def test_router_github_analyzer():
    router = RouterAgent()
    assert router.route("Analyze this GitHub repo and suggest fixes") == "github"
    assert router.route("Generate readme for my repository") == "github"


def test_parse_repo_ref():
    tool = GitHubTool()
    assert tool.parse_repo_ref("https://github.com/octocat/Hello-World") == "octocat/Hello-World"
    assert tool.parse_repo_ref("octocat/Hello-World") == "octocat/Hello-World"


def test_analyze_local_repo():
    tool = GitHubTool()
    facts = tool.analyze_local_repo()
    assert "error" not in facts
    assert facts.get("repo_name")
    assert facts.get("total_files", 0) >= 0
    assert "checks" in facts
    assert isinstance(facts.get("suggested_fixes"), list)
