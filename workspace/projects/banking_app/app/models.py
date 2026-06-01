from pydantic import BaseModel, Field

class Account(BaseModel):
    id: str
    owner: str
    balance: float = Field(ge=0)

class Transfer(BaseModel):
    from_id: str
    to_id: str
    amount: float = Field(gt=0)
