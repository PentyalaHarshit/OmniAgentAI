from pydantic import BaseModel, Field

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
