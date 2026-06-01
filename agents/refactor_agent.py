from pathlib import Path

from llm import ask_llm, is_llm_unavailable
from tools.github_tool import GitHubTool


class RefactorAgent:
    """Repository refactoring analysis and recommendations."""

    def run(self, query: str, repo_path: str | None = None) -> dict:
        tool = GitHubTool()
        facts = tool.analyze_local_repo(repo_path) if repo_path else tool.analyze_local_repo()
        if facts.get("error"):
            return facts

        context = self._format_context(facts)
        prompt = f"""Analyze this repository for refactoring opportunities.

User request:
{query or 'Suggest structural improvements'}

Repository snapshot:
{context[:12000]}

Return sections:
## Current structure issues
## Recommended refactors (prioritized)
## Suggested folder layout
## File-level actions (move/rename/split/merge)
## Quick wins (safe, low risk)
## Risky changes to avoid
"""

        plan = ask_llm(
            prompt,
            system="You are a senior staff engineer focused on maintainable repo structure.",
            timeout=120,
        )

        if is_llm_unavailable(plan):
            plan = self._fallback_plan(facts)

        health = facts.get("health") or {}
        final = (
            f"# Repository refactoring\n\n"
            f"**Repo:** {facts.get('repo_name')} | **Health:** {health.get('score', '?')}/100\n\n"
            f"{plan}"
        )

        return {
            "facts": facts,
            "refactor_plan": plan,
            "suggested_fixes": facts.get("suggested_fixes", []),
            "final": final,
            "skip_summarize": True,
        }

    def _format_context(self, facts: dict) -> str:
        lines = [
            f"Path: {facts.get('path')}",
            f"Files: {facts.get('total_files')}",
            f"Top types: {facts.get('top_file_types')}",
            f"Top level: {', '.join(facts.get('top_level', [])[:30])}",
        ]
        for name, body in list((facts.get("key_snippets") or {}).items())[:3]:
            lines.append(f"\n--- {name} ---\n{body[:800]}")
        return "\n".join(lines)

    def _fallback_plan(self, facts: dict) -> str:
        fixes = facts.get("suggested_fixes") or []
        fix_text = "\n".join(f"- {f}" for f in fixes) or "- None detected"
        return f"""## Current structure issues
- Monolithic or flat layout detected from file scan.

## Recommended refactors
{fix_text}

## Suggested folder layout
- `src/` for application code
- `tests/` for pytest
- `docs/` for documentation

## Quick wins
- Add README, requirements.txt, and .gitignore if missing.
"""
