"""Autonomous Builder templates — ready-to-scaffold project layouts."""

BUILDER_TEMPLATES = {
    "fastapi_app": {
        "label": "Build FastAPI App",
        "project_name": "fastapi_app",
        "description": "FastAPI REST API with health routes, Pydantic models, and pytest.",
        "spec_hint": "Production-ready FastAPI service with /health and sample CRUD.",
    },
    "rag_system": {
        "label": "Build RAG System",
        "project_name": "rag_system",
        "description": "Document ingestion, chunking, retrieval, and Q&A API.",
        "spec_hint": "RAG pipeline: ingest PDF/TXT, chunk, search, answer with context.",
    },
    "crewai_project": {
        "label": "Build CrewAI Project",
        "project_name": "crewai_project",
        "description": "Multi-agent CrewAI crew with researcher and writer roles.",
        "spec_hint": "CrewAI agents collaborating on a research task.",
    },
    "banking_app": {
        "label": "Build Banking App",
        "project_name": "banking_app",
        "description": "Banking demo: accounts, transfers, balance checks, audit log.",
        "spec_hint": "Secure banking API with accounts and transfers (demo only).",
    },
    "ai_agent": {
        "label": "Build AI Agent",
        "project_name": "ai_agent",
        "description": "LLM agent loop with tools, memory, and CLI entrypoint.",
        "spec_hint": "ReAct-style agent with pluggable tools and conversation memory.",
    },
    "saas_product": {
        "label": "Build SaaS Product",
        "project_name": "saas_product",
        "description": "SaaS starter: auth stubs, billing hooks, admin API, landing README.",
        "spec_hint": "Multi-tenant SaaS skeleton with users, plans, and API gateway.",
    },
}


def list_templates() -> list[dict]:
    return [
        {"id": k, "label": v["label"], "description": v["description"]}
        for k, v in BUILDER_TEMPLATES.items()
    ]


def get_template_spec(template_id: str) -> str:
    t = BUILDER_TEMPLATES.get(template_id)
    return t["spec_hint"] if t else ""


def match_template_from_query(query: str) -> str | None:
    """Map natural-language build requests to instant templates."""
    q = (query or "").lower()
    if any(x in q for x in ["bank", "banking", "transaction", "account", "login"]):
        if any(x in q for x in ["fastapi", "api", "backend", "app", "sqlite", "database"]):
            return "banking_app"
    if "crewai" in q or "crew ai" in q:
        return "crewai_project"
    if "rag" in q and any(x in q for x in ["build", "create", "generate", "system"]):
        return "rag_system"
    if "saas" in q:
        return "saas_product"
    if any(x in q for x in ["ai agent", "autonomous agent", "react agent"]):
        return "ai_agent"
    if "fastapi" in q or ("api" in q and "backend" in q):
        return "fastapi_app"
    return None


def scaffold_template(template_id: str, custom_spec: str = "") -> dict | None:
    builders = {
        "fastapi_app": _fastapi_app,
        "rag_system": _rag_system,
        "crewai_project": _crewai_project,
        "banking_app": _banking_app,
        "ai_agent": _ai_agent,
        "saas_product": _saas_product,
    }
    fn = builders.get(template_id)
    if not fn:
        return None
    return fn(custom_spec)


def _fastapi_app(custom_spec: str) -> dict:
    return {
        "project_name": "fastapi_app",
        "description": BUILDER_TEMPLATES["fastapi_app"]["description"],
        "files": {
            "README.md": """# FastAPI App

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

- `GET /health` — health check
- `GET /items` — list items
- `POST /items` — create item
""",
            "requirements.txt": "fastapi\nuvicorn[standard]\npydantic\npytest\nhttpx\n",
            "app/__init__.py": "",
            "app/main.py": '''from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="FastAPI App", version="1.0.0")

class Item(BaseModel):
    id: int
    name: str
    price: float

DB: list[Item] = [
    Item(id=1, name="Widget", price=9.99),
]

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/items", response_model=list[Item])
def list_items():
    return DB

@app.post("/items", response_model=Item)
def create_item(item: Item):
    if any(x.id == item.id for x in DB):
        raise HTTPException(status_code=400, detail="ID exists")
    DB.append(item)
    return item
''',
            "tests/test_api.py": '''from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

def test_list_items():
    r = client.get("/items")
    assert r.status_code == 200
    assert len(r.json()) >= 1
''',
            ".env.example": "APP_ENV=development\n",
        },
    }


def _rag_system(custom_spec: str) -> dict:
    return {
        "project_name": "rag_system",
        "description": BUILDER_TEMPLATES["rag_system"]["description"],
        "files": {
            "README.md": """# RAG System

```bash
pip install -r requirements.txt
python -m rag.ingest --file data/sample.txt
python -m rag.ask "What is in the document?"
```

Components: ingest → chunk → index → retrieve → answer.
""",
            "requirements.txt": "fastapi\nuvicorn\npydantic\npython-dotenv\n",
            "rag/__init__.py": "",
            "rag/chunking.py": '''def chunk_text(text: str, size: int = 800, overlap: int = 100) -> list[str]:
    text = text.strip()
    if len(text) <= size:
        return [text] if text else []
    chunks, start = [], 0
    while start < len(text):
        end = min(start + size, len(text))
        chunks.append(text[start:end].strip())
        start = end - overlap
    return [c for c in chunks if c]
''',
            "rag/store.py": '''import json
from pathlib import Path

INDEX = Path("data/index.json")

class VectorStore:
    def __init__(self):
        self.chunks: list[dict] = []
        if INDEX.exists():
            self.chunks = json.loads(INDEX.read_text(encoding="utf-8"))

    def add(self, source: str, text: str):
        from rag.chunking import chunk_text
        for i, c in enumerate(chunk_text(text)):
            self.chunks.append({"source": source, "i": i, "text": c})
        INDEX.parent.mkdir(parents=True, exist_ok=True)
        INDEX.write_text(json.dumps(self.chunks, indent=2), encoding="utf-8")

    def search(self, query: str, k: int = 3) -> list[str]:
        words = set(query.lower().split())
        scored = []
        for ch in self.chunks:
            s = sum(1 for w in words if w in ch["text"].lower())
            if s:
                scored.append((s, ch["text"]))
        scored.sort(reverse=True)
        return [t for _, t in scored[:k]]
''',
            "rag/ingest.py": '''import argparse
from pathlib import Path
from rag.store import VectorStore

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--file", required=True)
    args = p.parse_args()
    path = Path(args.file)
    VectorStore().add(path.name, path.read_text(encoding="utf-8", errors="ignore"))
    print(f"Indexed {path}")

if __name__ == "__main__":
    main()
''',
            "rag/ask.py": '''import sys
from rag.store import VectorStore

def main():
    q = " ".join(sys.argv[1:]) or "summary"
    ctx = "\\n\\n".join(VectorStore().search(q))
    print("Context:\\n", ctx or "(empty — ingest a file first)")

if __name__ == "__main__":
    main()
''',
            "data/sample.txt": "RAG systems retrieve relevant chunks before generating answers.\n",
            "app/api.py": '''from fastapi import FastAPI
from pydantic import BaseModel
from rag.store import VectorStore

app = FastAPI(title="RAG System")
store = VectorStore()

class AskRequest(BaseModel):
    question: str

@app.post("/ask")
def ask(body: AskRequest):
    chunks = store.search(body.question)
    return {"question": body.question, "context": chunks, "answer": " ".join(chunks[:2]) or "No context"}
''',
        },
    }


def _crewai_project(custom_spec: str) -> dict:
    return {
        "project_name": "crewai_project",
        "description": BUILDER_TEMPLATES["crewai_project"]["description"],
        "files": {
            "README.md": """# CrewAI Project

```bash
pip install -r requirements.txt
export OPENAI_API_KEY=your-key
python src/main.py
```

Defines a Researcher + Writer crew for structured tasks.
""",
            "requirements.txt": "crewai\ncrewai-tools\npython-dotenv\n",
            "src/__init__.py": "",
            "src/main.py": '''"""CrewAI starter — configure API keys in .env before running."""
import os
from dotenv import load_dotenv

load_dotenv()

def main():
    topic = os.getenv("CREW_TOPIC", "Benefits of multi-agent AI systems")
    print(f"CrewAI project ready. Topic: {topic}")
    print("Install crewai and wire Agent/Task/Crew here when API key is set.")
    print("See: https://docs.crewai.com/")

if __name__ == "__main__":
    main()
''',
            "src/crew.py": '''# from crewai import Agent, Task, Crew, Process
#
# researcher = Agent(role="Researcher", goal="Find facts", backstory="Expert analyst", verbose=True)
# writer = Agent(role="Writer", goal="Draft report", backstory="Technical writer", verbose=True)
#
# research_task = Task(description="Research {topic}", expected_output="Bullet facts", agent=researcher)
# write_task = Task(description="Write summary", expected_output="Markdown report", agent=writer)
#
# crew = Crew(agents=[researcher, writer], tasks=[research_task, write_task], process=Process.sequential)
''',
            ".env.example": "OPENAI_API_KEY=\nCREW_TOPIC=AI agents in production\n",
        },
    }


def _banking_app(custom_spec: str) -> dict:
    extra = f"\n\nCustom requirements:\n{custom_spec}" if custom_spec else ""
    return {
        "project_name": "banking_app",
        "description": BUILDER_TEMPLATES["banking_app"]["description"] + extra,
        "files": {
            "README.md": """# Banking App (Demo)

FastAPI + SQLite banking backend with login, accounts, and transactions.

```bash
pip install -r requirements.txt
uvicorn app:app --reload
```

**Demo login:** user `alice` / password `secret`
""",
            "requirements.txt": "fastapi\nuvicorn[standard]\npydantic\npython-jose\npasslib[bcrypt]\n",
            "database.py": '''import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "banking.db"

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_conn() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS accounts (
            id TEXT PRIMARY KEY,
            owner TEXT NOT NULL,
            balance REAL NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            from_account TEXT,
            to_account TEXT,
            amount REAL NOT NULL,
            note TEXT
        );
        """)
''',
            "models.py": '''from pydantic import BaseModel, Field

class LoginRequest(BaseModel):
    username: str
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

class Account(BaseModel):
    id: str
    owner: str
    balance: float = Field(ge=0)

class TransactionRequest(BaseModel):
    from_account: str
    to_account: str
    amount: float = Field(gt=0)
    note: str = ""
''',
            "auth.py": '''from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from passlib.context import CryptContext
from jose import jwt
from database import get_conn, init_db

SECRET = "demo-secret-change-me"
ALGO = "HS256"
pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2 = OAuth2PasswordBearer(tokenUrl="/login")

def seed_users():
    init_db()
    with get_conn() as conn:
        row = conn.execute("SELECT 1 FROM users WHERE username=?", ("alice",)).fetchone()
        if not row:
            conn.execute(
                "INSERT INTO users (username, password_hash) VALUES (?,?)",
                ("alice", pwd.hash("secret")),
            )

def authenticate_user(username: str, password: str) -> bool:
    with get_conn() as conn:
        row = conn.execute("SELECT password_hash FROM users WHERE username=?", (username,)).fetchone()
    if not row:
        return False
    return pwd.verify(password, row["password_hash"])

def create_token(username: str) -> str:
    return jwt.encode({"sub": username}, SECRET, algorithm=ALGO)

def get_current_user(token: str = Depends(oauth2)) -> str:
    try:
        payload = jwt.decode(token, SECRET, algorithms=[ALGO])
        username = payload.get("sub")
        if not username:
            raise ValueError("missing sub")
        return username
    except Exception:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
''',
            "accounts.py": '''from fastapi import APIRouter, Depends, HTTPException
from auth import get_current_user
from database import get_conn, init_db
from models import Account

router = APIRouter(prefix="/accounts", tags=["accounts"])

def seed_accounts():
    init_db()
    with get_conn() as conn:
        if not conn.execute("SELECT 1 FROM accounts LIMIT 1").fetchone():
            conn.executemany(
                "INSERT INTO accounts (id, owner, balance) VALUES (?,?,?)",
                [("A001", "Alice", 1000.0), ("B002", "Bob", 500.0)],
            )

@router.get("", response_model=list[Account])
def list_accounts(user: str = Depends(get_current_user)):
    seed_accounts()
    with get_conn() as conn:
        rows = conn.execute("SELECT id, owner, balance FROM accounts").fetchall()
    return [Account(id=r["id"], owner=r["owner"], balance=r["balance"]) for r in rows]

@router.get("/{account_id}", response_model=Account)
def get_account(account_id: str, user: str = Depends(get_current_user)):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT id, owner, balance FROM accounts WHERE id=?", (account_id,)
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Account not found")
    return Account(id=row["id"], owner=row["owner"], balance=row["balance"])
''',
            "transactions.py": '''from fastapi import APIRouter, Depends, HTTPException
from auth import get_current_user
from database import get_conn
from models import TransactionRequest, Account

router = APIRouter(prefix="/transactions", tags=["transactions"])

@router.post("", response_model=Account)
def create_transaction(body: TransactionRequest, user: str = Depends(get_current_user)):
    with get_conn() as conn:
        src = conn.execute("SELECT balance FROM accounts WHERE id=?", (body.from_account,)).fetchone()
        dst = conn.execute("SELECT balance FROM accounts WHERE id=?", (body.to_account,)).fetchone()
        if not src or not dst:
            raise HTTPException(status_code=404, detail="Account not found")
        if src["balance"] < body.amount:
            raise HTTPException(status_code=400, detail="Insufficient funds")
        conn.execute("UPDATE accounts SET balance = balance - ? WHERE id=?", (body.amount, body.from_account))
        conn.execute("UPDATE accounts SET balance = balance + ? WHERE id=?", (body.amount, body.to_account))
        conn.execute(
            "INSERT INTO transactions (from_account, to_account, amount, note) VALUES (?,?,?,?)",
            (body.from_account, body.to_account, body.amount, body.note),
        )
        row = conn.execute(
            "SELECT id, owner, balance FROM accounts WHERE id=?", (body.to_account,)
        ).fetchone()
    return Account(id=row["id"], owner=row["owner"], balance=row["balance"])
''',
            "app.py": '''from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm

from auth import authenticate_user, create_token, seed_users, get_current_user
from accounts import router as accounts_router, seed_accounts
from transactions import router as transactions_router
from models import TokenResponse

app = FastAPI(title="Banking API", version="1.0.0")
app.include_router(accounts_router)
app.include_router(transactions_router)

@app.on_event("startup")
def startup():
    seed_users()
    seed_accounts()

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/login", response_model=TokenResponse)
def login(form: OAuth2PasswordRequestForm = Depends()):
    if not authenticate_user(form.username, form.password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return TokenResponse(access_token=create_token(form.username))

@app.get("/me")
def me(user: str = Depends(get_current_user)):
    return {"username": user}
''',
            "tests/test_banking.py": '''from fastapi.testclient import TestClient
from app import app

client = TestClient(app)

def test_health():
    assert client.get("/health").json()["status"] == "ok"

def test_login_and_accounts():
    token = client.post("/login", data={"username": "alice", "password": "secret"}).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    r = client.get("/accounts", headers=headers)
    assert r.status_code == 200
    assert len(r.json()) >= 2
''',
        },
    }


def _ai_agent(custom_spec: str) -> dict:
    return {
        "project_name": "ai_agent",
        "description": BUILDER_TEMPLATES["ai_agent"]["description"],
        "files": {
            "README.md": """# AI Agent

```bash
pip install -r requirements.txt
python -m agent.run "What is 2+2?"
```

ReAct-style loop with calculator and search tools (stubs).
""",
            "requirements.txt": "python-dotenv\nrequests\n",
            "agent/__init__.py": "",
            "agent/tools.py": '''def calculator(expr: str) -> str:
    allowed = set("0123456789+-*/(). ")
    if not all(c in allowed for c in expr):
        return "Invalid expression"
    try:
        return str(eval(expr, {"__builtins__": {}}))
    except Exception as e:
        return str(e)

def search(query: str) -> str:
    return f"[search stub] Results for: {query}"
''',
            "agent/memory.py": '''class Memory:
    def __init__(self):
        self.messages: list[tuple[str, str]] = []

    def add(self, role: str, content: str):
        self.messages.append((role, content))

    def context(self, limit: int = 6) -> str:
        return "\\n".join(f"{r}: {c}" for r, c in self.messages[-limit:])
''',
            "agent/loop.py": '''from agent.tools import calculator, search
from agent.memory import Memory

TOOLS = {"calculator": calculator, "search": search}

class Agent:
    def __init__(self):
        self.memory = Memory()

    def run(self, query: str) -> str:
        self.memory.add("user", query)
        q = query.lower()
        if "calculate" in q or any(c in q for c in "+-*/"):
            expr = query.split("calculate", 1)[-1].strip() or query
            out = calculator(expr)
        elif "search" in q:
            out = search(query)
        else:
            out = f"Agent received: {query}. Try 'calculate 2+2' or 'search Python'."
        self.memory.add("assistant", out)
        return out
''',
            "agent/run.py": '''import sys
from agent.loop import Agent

def main():
    q = " ".join(sys.argv[1:]) or "Hello agent"
    print(Agent().run(q))

if __name__ == "__main__":
    main()
''',
            ".env.example": "LLM_API_KEY=\n",
        },
    }


def _saas_product(custom_spec: str) -> dict:
    return {
        "project_name": "saas_product",
        "description": BUILDER_TEMPLATES["saas_product"]["description"],
        "files": {
            "README.md": """# SaaS Product Starter

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Includes users, subscription plans (stub), and admin routes.
""",
            "requirements.txt": "fastapi\nuvicorn\npydantic\npython-dotenv\n",
            "app/__init__.py": "",
            "app/models.py": '''from pydantic import BaseModel

class User(BaseModel):
    id: int
    email: str
    plan: str = "free"

class Plan(BaseModel):
    id: str
    name: str
    price_usd: float
''',
            "app/billing.py": '''PLANS = {
    "free": {"name": "Free", "price_usd": 0},
    "pro": {"name": "Pro", "price_usd": 29},
    "team": {"name": "Team", "price_usd": 99},
}

def upgrade(user_id: int, plan: str) -> dict:
    if plan not in PLANS:
        raise ValueError("Unknown plan")
    return {"user_id": user_id, "plan": plan, "status": "active"}
''',
            "app/main.py": '''from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from app.billing import PLANS, upgrade

app = FastAPI(title="SaaS Starter")
users = {1: {"id": 1, "email": "demo@example.com", "plan": "free"}}

class Signup(BaseModel):
    email: str

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/plans")
def list_plans():
    return PLANS

@app.post("/signup")
def signup(body: Signup):
    uid = len(users) + 1
    users[uid] = {"id": uid, "email": body.email, "plan": "free"}
    return users[uid]

@app.post("/users/{user_id}/upgrade")
def user_upgrade(user_id: int, plan: str):
    try:
        return upgrade(user_id, plan)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
''',
            "docs/ROADMAP.md": """# SaaS Roadmap
- [ ] Auth (OAuth / JWT)
- [ ] Stripe billing webhooks
- [ ] Tenant isolation
- [ ] Admin dashboard
""",
            ".env.example": "STRIPE_SECRET_KEY=\nJWT_SECRET=\n",
        },
    }
