from llm import ask_llm, is_llm_unavailable


class DebateAgent:
    """Multi-agent debate: Advocate, Critic, and Judge."""

    def run(self, topic: str, rounds: int = 1) -> dict:
        topic = (topic or "").strip()
        if not topic:
            return {"error": "Provide a topic or question to debate.", "needs_input": True}

        rounds = max(1, min(rounds, 2))
        transcript = []

        advocate_sys = "You are the Advocate agent. Argue clearly FOR the best answer or position."
        critic_sys = "You are the Critic agent. Challenge weaknesses, risks, and alternatives."
        judge_sys = "You are the Judge agent. Weigh both sides and give a fair final recommendation."

        advocate = ask_llm(
            f"Topic:\n{topic}\n\nGive your opening position (bullet points ok).",
            system=advocate_sys,
            timeout=90,
        )
        transcript.append({"agent": "Advocate", "round": 1, "text": advocate})

        critic = ask_llm(
            f"Topic:\n{topic}\n\nAdvocate said:\n{advocate}\n\nGive your critique and counterpoints.",
            system=critic_sys,
            timeout=90,
        )
        transcript.append({"agent": "Critic", "round": 1, "text": critic})

        if rounds >= 2 and not is_llm_unavailable(advocate):
            rebuttal = ask_llm(
                f"Topic:\n{topic}\n\nCritic said:\n{critic}\n\nBrief rebuttal as Advocate.",
                system=advocate_sys,
                timeout=90,
            )
            transcript.append({"agent": "Advocate", "round": 2, "text": rebuttal})

        debate_text = "\n\n".join(
            f"### {t['agent']} (round {t['round']})\n{t['text']}" for t in transcript
        )

        verdict = ask_llm(
            f"Topic:\n{topic}\n\nDebate transcript:\n{debate_text}\n\n"
            "Provide: (1) Summary of key agreements (2) Summary of disagreements "
            "(3) Final recommendation with confidence High/Medium/Low",
            system=judge_sys,
            timeout=90,
        )

        if is_llm_unavailable(verdict):
            verdict = (
                "LLM unavailable — debate transcript captured above. "
                "Re-run with Ollama for Judge synthesis."
            )

        final = f"# Multi-Agent Debate\n\n**Topic:** {topic}\n\n{debate_text}\n\n## Judge verdict\n{verdict}"

        return {
            "topic": topic,
            "transcript": transcript,
            "verdict": verdict,
            "final": final,
            "skip_summarize": True,
        }
