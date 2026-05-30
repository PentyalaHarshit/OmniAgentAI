from llm import ask_llm

class DebuggingAgent:
    def fix(self, query: str, code: str, observation: dict) -> str:
        prompt = f"""
You are a Debugging Agent. Fix the Python code.
Problem: {query}
Code:
{code}
Observation:
{observation}
Return ONLY fixed Python code. No markdown.
"""
        return ask_llm(prompt)
