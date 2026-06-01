from fastapi import FastAPI, Depends, HTTPException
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
