from fastapi import FastAPI, HTTPException
from app.ledger import Ledger
from app.models import Transfer

app = FastAPI(title="Banking Demo")
ledger = Ledger()

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/accounts")
def list_accounts():
    return list(ledger.accounts.values())

@app.post("/transfer")
def transfer(body: Transfer):
    try:
        return ledger.transfer(body)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/audit")
def audit_log():
    return {"events": ledger.audit}
