from tools.github_tool import GitHubTool
from llm import ask_llm, is_llm_unavailable


class GitHubAgent:
    def __init__(self):
        self.tool = GitHubTool()

    def _format_facts(self, facts: dict) -> str:
        lines = [
            f"Source: {facts.get('source')}",
            f"Repository: {facts.get('full_name') or facts.get('repo_name')}",
        ]
        if facts.get("path"):
            lines.append(f"Path: {facts['path']}")
        if facts.get("html_url"):
            lines.append(f"URL: {facts['html_url']}")
        if facts.get("description"):
            lines.append(f"Description: {facts['description']}")
        if facts.get("language"):
            lines.append(f"Primary language: {facts['language']}")
        if facts.get("stars") is not None:
            lines.append(f"Stars: {facts['stars']} | Forks: {facts.get('forks')} | Open issues: {facts.get('open_issues')}")
        lines.append(f"Files: {facts.get('total_files', 'n/a')}")
        if facts.get("top_file_types"):
            lines.append(f"File types: {facts['top_file_types']}")
        if facts.get("top_level"):
            lines.append("Top level: " + ", ".join(facts["top_level"][:25]))

        checks = facts.get("checks") or {}
        check_line = ", ".join(f"{k}={v}" for k, v in sorted(checks.items()))
        lines.append(f"Checks: {check_line}")

        snippets = facts.get("key_snippets") or {}
        for name, body in list(snippets.items())[:4]:
            lines.append(f"\n--- {name} ---\n{body[:1200]}")

        rule_fixes = facts.get("suggested_fixes") or []
        if rule_fixes:
            lines.append("\nRule-based fixes already detected:")
            for i, fix in enumerate(rule_fixes, 1):
                lines.append(f"{i}. {fix}")

        return "\n".join(lines)

    def _fallback_report(self, facts: dict) -> str:
        fixes = facts.get("suggested_fixes") or ["No automatic fixes detected."]
        fix_text = "\n".join(f"- {f}" for f in fixes)
        readme = self._template_readme(facts)
        return f"""## Repository analysis
{self._format_facts(facts)}

## Suggested fixes
{fix_text}

## Generated README (template)
{readme}
"""

    def _template_readme(self, facts: dict) -> str:
        name = facts.get("full_name") or facts.get("repo_name") or "Project"
        lang = facts.get("language") or "your stack"
        desc = facts.get("description") or "Short description of what this project does."
        return f"""# {name.split('/')[-1] if '/' in name else name}

{desc}

## Features
- Describe key capabilities

## Requirements
- {lang} runtime and dependencies (see requirements file)

## Installation
```bash
git clone <repo-url>
cd {facts.get('repo_name', 'project')}
# install dependencies
```

## Usage
```bash
# example command
```

## Tests
```bash
# pytest or npm test
```

## License
See LICENSE file.
"""

    def clone_and_analyze(self, repo_ref: str) -> dict:
        facts = self.tool.clone_and_analyze(repo_ref)
        if facts.get("error"):
            return facts
        return self._analyze_facts(facts)

    def analyze(self, repo_ref: str | None = None, local_path: str | None = None) -> dict:
        facts = self.tool.analyze(repo_ref=repo_ref, local_path=local_path)
        if facts.get("error"):
            return facts
        return self._analyze_facts(facts)

    def _analyze_facts(self, facts: dict) -> dict:
        if facts.get("error"):
            return facts

        context = self._format_facts(facts)
        system = """You are a senior open-source maintainer and DevOps engineer.
Analyze repositories thoroughly and give practical, prioritized advice."""

        analysis_prompt = f"""Analyze this repository snapshot.

Return sections with these exact headings:

## Overview
What the project likely does and its maturity (2-4 sentences).

## Health score
Score 0-100 and brief justification.

## Strengths
Bullet list.

## Risks & gaps
Bullet list (security, docs, tests, CI, dependencies).

## Suggested fixes
Prioritized actionable fixes (build on any rule-based fixes listed in context).

## Quick wins
3 tasks that take under an hour.

---
{context[:14000]}
"""

        analysis = ask_llm(analysis_prompt, system=system, timeout=120)

        readme_prompt = f"""Write a complete README.md for this repository.
Use markdown. Include: title, description, features, prerequisites, installation, usage, testing, contributing, license.
Base content only on the snapshot below; use placeholders where information is missing.

---
{context[:10000]}
"""

        generated_readme = ask_llm(
            readme_prompt,
            system="You write clear, professional open-source README files.",
            timeout=120,
        )

        result = {
            "facts": facts,
            "analysis": analysis,
            "generated_readme": generated_readme,
            "suggested_fixes": facts.get("suggested_fixes", []),
        }

        if is_llm_unavailable(analysis):
            report = self._fallback_report(facts)
            result["analysis"] = report
            result["generated_readme"] = self._template_readme(facts)
            result["llm_note"] = "LLM unavailable; using rule-based analysis and README template."

        elif is_llm_unavailable(generated_readme):
            result["generated_readme"] = self._template_readme(facts)

        health = facts.get("health") or {}
        result["health_score"] = health.get("score", 0)
        result["health_grade"] = health.get("grade", "—")
        result["health"] = health
        passed = sum(1 for k, v in (facts.get("checks") or {}).items() if k.startswith("has_") and v)
        total = sum(1 for k in (facts.get("checks") or {}) if k.startswith("has_"))
        result["health_checks_passed"] = f"{passed}/{total}" if total else "n/a"

        result["final"] = (
            f"Repo health score: {result['health_score']}/100 ({result['health_grade']})\n\n"
            f"{result['analysis']}\n\n"
            f"---\n\n## Generated README\n\n{result['generated_readme']}"
        )
        return result

    def run(self, query: str) -> dict:
        q = query.strip()
        lower = q.lower()

        repo_ref = self.tool.parse_repo_ref(q)
        wants_analyze = any(
            w in lower
            for w in (
                "analyze", "analys", "audit", "review repo",
                "suggest fix", "generate readme", "readme for",
                "repo analyzer", "repository analyzer",
            )
        )

        wants_clone = any(w in lower for w in ("clone", "git clone", "clone and analyze"))

        if wants_clone and repo_ref:
            return self.clone_and_analyze(repo_ref)

        if wants_analyze or repo_ref:
            return self.analyze(repo_ref=repo_ref or q)

        if "list" in lower and ("repo" in lower or "repos" in lower):
            repos = self.tool.list_user_repos()
            if isinstance(repos, dict) and repos.get("error"):
                return self.analyze()
            names = []
            if isinstance(repos, list):
                for r in repos[:15]:
                    if isinstance(r, dict) and r.get("full_name"):
                        names.append(r["full_name"])
            return {
                "repos": names,
                "answer": "Your repos:\n" + "\n".join(f"- {n}" for n in names)
                if names
                else "Could not list repos. Paste a GitHub URL to analyze, e.g. https://github.com/owner/repo",
            }

        return {
            "answer": (
                "GitHub Repo Analyzer — try:\n"
                "- Analyze https://github.com/owner/repo\n"
                "- Analyze this repository and suggest fixes\n"
                "- Generate README for owner/repo\n\n"
                "Or use the **GitHub Repo Analyzer** panel on the page."
            ),
            "needs_input": True,
        }
