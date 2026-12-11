
from datetime import datetime, timedelta, timezone
from typing import Optional

from jose import JWTError, jwt
from pwdlib import PasswordHash

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.database.connection import get_db
from backend.app.models.user import User


# ==========================================
# PASSWORD HASHING
# ==========================================

password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:

    if not isinstance(password, str) or not password:
        raise ValueError("Password cannot be empty.")

    if len(password) > 1024:
        raise ValueError("Password is too long.")

    return password_hash.hash(password)


def verify_password(
    plain_password: str,
    hashed_password: str
) -> bool:

    if not isinstance(plain_password, str):
        return False

    if not isinstance(hashed_password, str):
        return False

    if not plain_password or not hashed_password:
        return False

    try:
        return password_hash.verify(
            plain_password,
            hashed_password
        )
    except Exception:
        return False


# ==========================================
# JWT CONFIGURATION
# ==========================================

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/users/login"
)

JWT_ALGORITHM = settings.ALGORITHM
MAX_TOKEN_LENGTH = 8192
ACCESS_TOKEN_TYPE = "access"


# ==========================================
# CREATE ACCESS TOKEN
# ==========================================

def create_access_token(
    data: dict,
    expires_delta: Optional[timedelta] = None
) -> str:

    if not isinstance(data, dict):
        raise ValueError("Token data must be a dictionary.")

    subject = data.get("sub")

    if not isinstance(subject, str) or not subject.strip():
        raise ValueError("A valid token subject is required.")

    if expires_delta is not None and not isinstance(
        expires_delta, timedelta
    ):
        raise ValueError("Invalid token expiry duration.")

    now = datetime.now(timezone.utc)

    duration = (
        expires_delta
        if expires_delta is not None
        else timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )
    )

    if duration.total_seconds() <= 0:
        raise ValueError("Token expiry must be in the future.")

    to_encode = data.copy()

    to_encode.update({
        "sub": subject.strip(),
        "iat": now,
        "exp": now + duration,
        "token_type": ACCESS_TOKEN_TYPE
    })

    return jwt.encode(
        to_encode,
        settings.SECRET_KEY,
        algorithm=JWT_ALGORITHM
    )


# ==========================================
# VERIFY ACCESS TOKEN
# ==========================================

def decode_access_token(token: str) -> Optional[dict]:

    if not isinstance(token, str):
        return None

    if not token or len(token) > MAX_TOKEN_LENGTH:
        return None

    try:

        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[JWT_ALGORITHM],
            options={
                "require_exp": True,
                "require_iat": True,
                "require_sub": True
            }
        )

        subject = payload.get("sub")
        issued_at = payload.get("iat")
        expires_at = payload.get("exp")
        token_type = payload.get("token_type")

        if not isinstance(subject, str) or not subject.strip():
            return None

        if isinstance(issued_at, bool) or not isinstance(
            issued_at, (int, float)
        ):
            return None

        if isinstance(expires_at, bool) or not isinstance(
            expires_at, (int, float)
        ):
            return None

        if expires_at <= issued_at:
            return None

        if token_type != ACCESS_TOKEN_TYPE:
            return None

        return payload

    except (JWTError, TypeError, ValueError, OverflowError):
        return None


# ==========================================
# GET CURRENT AUTHENTICATED USER
# ==========================================

def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> User:

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials.",
        headers={"WWW-Authenticate": "Bearer"}
    )

    payload = decode_access_token(token)

    if payload is None:
        raise credentials_exception

    username = payload.get("sub")

    user = db.query(User).filter(
        User.username == username
    ).first()

    if user is None or not user.is_active:
        raise credentials_exception

    return user


# ==========================================
# ROLE-BASED ACCESS CONTROL
# ==========================================

def require_role(*allowed_roles: str):

    if not allowed_roles:
        raise ValueError("At least one role must be specified.")

    valid_roles = {"viewer", "analyst", "admin"}

    if not set(allowed_roles).issubset(valid_roles):
        raise ValueError("Invalid role specified.")

    def role_checker(
        current_user: User = Depends(get_current_user)
    ) -> User:

        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: insufficient permissions."
            )

        return current_user

    return role_checker



