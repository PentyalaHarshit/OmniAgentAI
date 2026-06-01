from fastapi import APIRouter, Depends, HTTPException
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
