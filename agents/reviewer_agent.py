from llm import ask_llm

class ReviewerAgent:
    def review(self, code: str, observation=None) -> str:
        prompt = f"""
Review this code briefly. Include correctness, time complexity, space complexity.
Code:
{code}
Observation:{observation}
"""
        return ask_llm(prompt)
