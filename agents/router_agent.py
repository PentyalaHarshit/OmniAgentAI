from llm import ask_llm

class RouterAgent:

    def route(self, query: str):

        q = query.lower()

        if any(word in q for word in [
            "code", "program", "algorithm",
            "debug", "python", "cpp"
        ]):
            return "coding"

        if any(word in q for word in [
            "weather", "temperature",
            "rain", "forecast"
        ]):
            return "search"

        if any(word in q for word in [
            "sports", "football", "soccer",
            "cricket", "nba", "tennis",
            "grand slam", "wimbledon"
        ]):
            return "search"

        if any(word in q for word in [
            "news", "politics",
            "election", "current events",
            "current event", "stock market",
            "stocks", "flight", "flights"
        ]):
            return "search"

        if any(word in q for word in [
            "github", "repository",
            "repo", "readme.md", "generate readme",
            "analyze repo", "repo analyzer", "repo audit",
            "suggest fixes", "open source project",
        ]):
            return "github"

        if any(word in q for word in [
            "document", "pdf",
            "rag", "txt", "csv",
            "answer questions", "answer question",
            "ask questions", "ask about"
        ]):
            return "rag"

        if any(word in q for word in [
            "travel", "trip",
            "flight", "hotel"
        ]):
            return "travel"

        if any(word in q for word in [
            "calculate", "+", "-", "*", "/"
        ]):
            return "calculator"

        if any(word in q for word in [
            "resume", "curriculum vitae", " cv ",
            "job description", "job posting", "job ad",
            "cover letter", "ats", "applicant tracking",
            "compare resume", "match score", "fit for role",
            "tailor resume", "tailor my resume",
        ]):
            return "resume"

        return "general"