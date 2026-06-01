from llm import ask_llm, is_llm_unavailable


class ArchitectureAgent:
  def run(self, user_request: str, plan_text: str) -> dict:
      prompt = f"""You are a software architect.

User request:
{user_request}

Task decomposition:
{plan_text[:6000]}

Produce a concise architecture brief:

## Components
## Data flow
## API surface
## Security notes
## File layout
"""
      arch = ask_llm(prompt, system="You design clear, pragmatic system architectures.", timeout=90)
      if is_llm_unavailable(arch):
          arch = (
              "## Components\nAPI layer, domain services, persistence.\n\n"
              "## Data flow\nClient → FastAPI routes → services → SQLite.\n\n"
              "## File layout\napp.py, models.py, database.py, auth.py, accounts.py, transactions.py"
          )
      return {"architecture": arch}
