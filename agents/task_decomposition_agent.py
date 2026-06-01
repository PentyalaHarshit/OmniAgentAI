from llm import ask_llm, is_llm_unavailable


class TaskDecompositionAgent:
    def run(self, user_request: str) -> dict:
        user_request = (user_request or "").strip()
        if not user_request:
            return {"error": "Provide a project request to decompose.", "needs_input": True}

        prompt = f"""
You are a senior software architect.

Break this project request into clear implementation tasks.

User request:
{user_request}

Return in this format:

Project Name:
Modules:
1.
2.
3.

Files To Create:
1. path/to/file.py - short purpose
2.

Build Steps:
1.
2.
3.

Testing Plan:
1.
2.
3.
"""
        result = ask_llm(prompt, timeout=120)

        if is_llm_unavailable(result):
            result = self._fallback_plan(user_request)

        return {
            "request": user_request,
            "plan": result,
        }

    def _fallback_plan(self, user_request: str) -> str:
        return f"""Project Name:
custom_project

Modules:
1. API layer
2. Data models
3. Documentation

Files To Create:
1. app.py - FastAPI main backend application
2. models.py - Pydantic request and response models
3. database.py - SQLite database connection and tables
4. README.md - Project setup and usage guide

Build Steps:
1. Scaffold files
2. Implement core endpoints
3. Add tests

Testing Plan:
1. Health check test
2. API integration test

(Note: LLM unavailable — using default decomposition for: {user_request[:200]})
"""
