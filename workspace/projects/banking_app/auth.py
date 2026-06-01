from fastapi import Depends, HTTPException, status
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
