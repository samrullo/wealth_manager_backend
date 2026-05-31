import base64
import hashlib
import hmac
from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.orm import Session

from wealth_manager_backend.config import get_settings
from wealth_manager_backend.database import get_db
from wealth_manager_backend.models import AuthUser, User


pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/token")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    if hashed_password.startswith("pbkdf2_sha256$"):
        return verify_django_pbkdf2_sha256(password, hashed_password)
    return pwd_context.verify(password, hashed_password)


def verify_django_pbkdf2_sha256(password: str, encoded: str) -> bool:
    try:
        algorithm, iterations, salt, expected_hash = encoded.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), int(iterations))
        actual_hash = base64.b64encode(digest).decode().strip()
    except Exception:
        return False
    return hmac.compare_digest(actual_hash, expected_hash)


def create_access_token(subject: str, expires_delta: timedelta | None = None) -> str:
    settings = get_settings()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.access_token_expire_minutes)
    )
    payload = {"sub": subject, "exp": expire}
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def authenticate_user(db: Session, username: str, password: str) -> AuthUser | None:
    user = db.scalar(select(AuthUser).where(AuthUser.username == username))
    if user is None or not verify_password(password, user.hashed_password):
        return None
    return user


def get_current_auth_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> AuthUser:
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, get_settings().jwt_secret_key, algorithms=[get_settings().jwt_algorithm])
        user_id = int(payload.get("sub"))
    except (JWTError, TypeError, ValueError) as exc:
        raise credentials_error from exc
    user = db.get(AuthUser, user_id)
    if user is None:
        raise credentials_error
    return user


def get_current_profile(
    current_user: Annotated[AuthUser, Depends(get_current_auth_user)],
) -> User | None:
    return current_user.investment_user
