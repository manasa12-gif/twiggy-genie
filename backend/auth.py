import os
from datetime import datetime, timezone

import bcrypt
import jwt
from dotenv import load_dotenv
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer
from sqlalchemy.orm import Session

from database import SessionLocal
import models

load_dotenv()

# The default is only for your laptop. On the live server we set a real JWT_SECRET.
SECRET = os.getenv("JWT_SECRET", "local-dev-secret-key-at-least-32-bytes-long-123456")
ALGO = "HS256"
# Every token is valid until the end of 31 Jan 2027, the date the live link must stay up.
TOKEN_VALID_UNTIL = datetime(2027, 2, 1, 0, 0, tzinfo=timezone.utc)
bearer = HTTPBearer(auto_error=False)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode(), hashed.encode())


def create_token(user_id: int) -> str:
    payload = {
        "sub": str(user_id),
        "exp": TOKEN_VALID_UNTIL,
    }
    return jwt.encode(payload, SECRET, algorithm=ALGO)


def get_current_user(creds=Depends(bearer), db: Session = Depends(get_db)):
    if creds is None:
        raise HTTPException(status_code=401, detail="Missing bearer token")
    try:
        data = jwt.decode(creds.credentials, SECRET, algorithms=[ALGO])
        user_id = int(data["sub"])
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    user = db.get(models.User, user_id)
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    return user