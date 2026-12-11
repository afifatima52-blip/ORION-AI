

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from sqlalchemy import or_

from backend.app.models.user import User
from backend.app.schemas.user import UserCreate
from backend.app.core.security import (
    hash_password,
    verify_password
)


# =====================================================
# CREATE USER
# =====================================================

def create_user(
    db: Session,
    user_data: UserCreate
) -> User:
    """
    Create a new user with a securely hashed password.
    Every newly registered account receives the viewer role.
    """

    username = user_data.username.strip()
    email = str(user_data.email).strip().lower()
    password = user_data.password

    if not username:
        raise ValueError("Username is required.")

    if not email:
        raise ValueError("Email is required.")

    if not password:
        raise ValueError("Password is required.")

    # Check for existing username or email
    existing_user = db.query(User).filter(
        or_(
            User.username == username,
            User.email == email
        )
    ).first()

    if existing_user:
        raise ValueError(
            "Username or email already exists."
        )

    # Hash password before storing it
    hashed_password = hash_password(password)

    new_user = User(
        username=username,
        email=email,
        hashed_password=hashed_password,
        role="viewer",
        is_active=True
    )

    try:

        db.add(new_user)

        db.commit()

        db.refresh(new_user)

    except IntegrityError:

        db.rollback()

        raise ValueError(
            "Username or email already exists."
        )

    except Exception:

        db.rollback()

        raise

    return new_user


# =====================================================
# AUTHENTICATE USER
# =====================================================

def authenticate_user(
    db: Session,
    username: str,
    password: str
) -> User | None:
    """
    Authenticate a user using the stored password hash.

    Returns:
        User object if authentication succeeds.
        None if credentials are invalid or account is inactive.
    """

    if (
        not isinstance(username, str)
        or not isinstance(password, str)
        or not username.strip()
        or not password
    ):
        return None

    # Find user by username
    user = db.query(User).filter(
        User.username == username.strip()
    ).first()

    # Reject missing or inactive accounts
    if user is None or not user.is_active:
        return None

    # Verify password without modifying it
    try:

        password_valid = verify_password(
            password,
            user.hashed_password
        )

    except (ValueError, TypeError):

        return None

    if not password_valid:
        return None

    return user
