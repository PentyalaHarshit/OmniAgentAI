# OmniAgentAI

Agentic multi-tool chatbot using Ollama, Router Agent, Tree of Thoughts, ReAct loop, RAG-style knowledge search, MCP-style mock tools, coding/compiler/debugging/reviewer flow, weather, sports/news/search mocks, calculator, and memory.

## Run

```bash
cp .env.example .env
pip install -r requirements.txt
ollama pull qwen2.5-coder:14b
uvicorn app:app --reload
```

Open http://127.0.0.1:8000

## Dashboard

- **Agent Execution Panel** — live route, ToT plan steps, timing, raw output
- **Repo Health Score** — 0–100 grade from README, tests, CI, security checks
- **ATS Resume Score** — keyword, sections, metrics, contact, formatting breakdown
- **GitHub Clone + Analysis** — shallow clone to `workspace/repos/` then analyze

## Try

- Write Python code to add two numbers
- Calculate 45 * 12
- What is weather in Dallas?
- Search latest politics news
- Explain document using RAG
- Analyze a GitHub repo (health review, fix suggestions, generated README) — panel or `Analyze https://github.com/owner/repo`
- Compare resume with job description (Resume vs Job panel, or chat with `RESUME:` / `JOB DESCRIPTION:` sections)
