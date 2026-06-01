from fastapi import FastAPI, HTTPException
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
