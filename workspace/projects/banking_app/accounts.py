from fastapi import APIRouter, Depends, HTTPException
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
