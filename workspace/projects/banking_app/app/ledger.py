from app.models import Account, Transfer

class Ledger:
    def __init__(self):
        self.accounts: dict[str, Account] = {
            "A001": Account(id="A001", owner="Alice", balance=1000.0),
            "B002": Account(id="B002", owner="Bob", balance=500.0),
        }
        self.audit: list[str] = []

    def transfer(self, t: Transfer) -> Account:
        src = self.accounts.get(t.from_id)
        dst = self.accounts.get(t.to_id)
        if not src or not dst:
            raise ValueError("Account not found")
        if src.balance < t.amount:
            raise ValueError("Insufficient funds")
        src.balance -= t.amount
        dst.balance += t.amount
        self.audit.append(f"TRANSFER {t.amount} {t.from_id}->{t.to_id}")
        return dst
