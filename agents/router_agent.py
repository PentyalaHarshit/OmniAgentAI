import re

from llm import ask_llm, is_llm_unavailable

VALID_ROUTES = {
    "coding",
    "project_builder",
    "weather",
    "sports",
    "news",
    "github",
    "rag",
    "calculator",
    "travel",
    "resume",
    "debate",
    "testgen",
    "refactor",
    "knowledge_graph",
    "code_graph",
    "search",
    "general",
}

ROUTE_LABELS = {
    "coding": "Coding Crew",
    "project_builder": "Autonomous Project Builder",
    "weather": "Weather Agent",
    "sports": "Sports Agent",
    "news": "News Agent",
    "github": "GitHub Agent",
    "rag": "RAG Agent",
    "calculator": "Calculator Agent",
    "travel": "Travel Agent",
    "resume": "Resume / Job Agent",
    "debate": "Multi-Agent Debate",
    "testgen": "Unit Test Generator",
    "refactor": "Repository Refactoring",
    "knowledge_graph": "Knowledge Graph",
    "code_graph": "Code Graph Agent",
    "search": "Search Agent",
    "general": "General LLM",
}


class RouterAgent:
    def route(self, query: str) -> str:
        result = self.route_with_meta(query)
        return result["route"]

    def route_with_meta(self, query: str) -> dict:
        q = (query or "").lower().strip()
        if not q:
            return {"route": "general", "method": "default", "agent_label": ROUTE_LABELS["general"]}

        keyword = self._keyword_route(q)
        if keyword:
            return {
                "route": keyword,
                "method": "keyword",
                "agent_label": ROUTE_LABELS.get(keyword, keyword),
            }

        llm_route = self._llm_route(query)
        if llm_route:
            return {
                "route": llm_route,
                "method": "llm",
                "agent_label": ROUTE_LABELS.get(llm_route, llm_route),
            }

        return {"route": "general", "method": "fallback", "agent_label": ROUTE_LABELS["general"]}

    def _llm_route(self, query: str) -> str | None:
        prompt = f"""Classify the query into exactly one category:

coding
project_builder
weather
sports
news
github
rag
calculator
travel
resume
debate
testgen
refactor
knowledge_graph
code_graph
search
general

Rules:
- Use project_builder for requests to build/create/generate/scaffold apps, APIs, backends, systems, banking apps, SaaS, RAG apps.
- Use coding for algorithm/debug/snippets without building a full project.
- Use search for live web facts, news, sports scores, weather (if not explicit weather route).

Query:
{query}

Return only the category name, nothing else."""

        raw = ask_llm(prompt, system="You are a routing classifier.", timeout=15)
        if is_llm_unavailable(raw):
            return None

        token = raw.strip().lower().split()[0].strip(".,:;")
        token = token.replace("-", "_")
        if token in VALID_ROUTES:
            return token

        for route in VALID_ROUTES:
            if route in raw.lower():
                return route
        return None

    def _keyword_route(self, q: str) -> str | None:
        if any(word in q for word in ["code graph", "code relationship", "code relationships", "analyze code relationships"]):
            return "code_graph"

        if self._is_project_build_request(q):
            return "project_builder"

        if any(word in q for word in ["code", "program", "algorithm", "debug", "python", "cpp"]):
            if not self._is_project_build_request(q):
                return "coding"

        if any(word in q for word in ["weather", "temperature", "rain", "forecast"]):
            return "search"

        if any(word in q for word in [
            "sports", "football", "soccer", "cricket", "nba", "tennis",
            "grand slam", "wimbledon",
        ]):
            return "search"

        if any(word in q for word in [
            "news", "politics", "election", "current events", "current event",
            "stock market", "stocks",
        ]):
            return "search"

        if any(word in q for word in ["flight", "flights", "travel", "trip", "hotel"]):
            return "travel"

        if any(word in q for word in [
            "refactor", "refactoring", "restructure repo", "repository refactor",
        ]):
            return "refactor"

        if any(word in q for word in [
            "github", "repository", "readme.md", "analyze repo", "repo analyzer",
        ]) and "repo" in q:
            return "github"


        if any(word in q for word in ["knowledge graph", "build graph", "entity graph", "graph query"]):
            return "knowledge_graph"

        if any(word in q for word in [
            "document", "pdf", "rag", "txt", "csv",
            "answer questions", "ask questions",
        ]):
            return "rag"

        if any(word in q for word in ["debate", "multi-agent debate", "argue for", "argue against"]):
            return "debate"

        if any(word in q for word in ["unit test", "pytest", "generate test", "write tests for"]):
            return "testgen"

        if "calculate" in q or "calculator" in q:
            return "calculator"
        if re.search(r"\d\s*[\+\*/]\s*\d", q) or re.search(r"\d\s*-\s*\d", q):
            return "calculator"

        if any(word in q for word in ["resume", "curriculum vitae", " cv ", "job description", "ats"]):
            return "resume"

        return None

    def _is_project_build_request(self, q: str) -> bool:
        if any(x in q for x in ["knowledge graph", "code graph", "code relationship", "code relationships", "build graph", "entity graph", "graph query"]):
            return False
        if any(x in q for x in ["unit test", "pytest", "generate test", "write tests", "test generation"]):
            return False
        if any(x in q for x in ["debate", "multi-agent debate"]):
            return False
        if any(x in q for x in ["refactor", "refactoring"]):
            return False
        if any(
            x in q
            for x in [
                "build",
                "create",
                "generate",
                "make",
                "scaffold",
                "backend",
                "frontend",
                "api",
                "application",
                "system",
            ]
        ):
            return True

        phrases = [
            "build project", "create project", "project builder", "autonomous project",
            "build fastapi", "build rag", "build banking", "build saas",
        ]
        if any(p in q for p in phrases):
            return True

        targets = (
            "app", "fastapi", "flask", "django", "banking", "saas", "platform",
            "website", "service", "sqlite", "postgres",
        )
        if re.search(r"\b(build|create|make|scaffold|generate)\b", q):
            return any(t in q for t in targets)
        return False
