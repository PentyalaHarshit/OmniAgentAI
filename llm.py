import requests
from config import OLLAMA_BASE_URL, OLLAMA_MODEL


def is_llm_unavailable(response: str) -> bool:
    return isinstance(response, str) and response.startswith("[LLM unavailable")


def ask_llm(prompt: str, system: str = "", timeout: int = 300) -> str:

    if system:
        full_prompt = f"""
System:
{system}

User:
{prompt}
"""
    else:
        full_prompt = prompt

    try:
        r = requests.post(
            f"{OLLAMA_BASE_URL}/api/generate",
            json={
                "model": OLLAMA_MODEL,
                "prompt": full_prompt,
                "stream": False
            },
            timeout=timeout
        )

        r.raise_for_status()

        return r.json().get("response", "").strip()

    except Exception as e:
        return f"[LLM unavailable: {e}]"