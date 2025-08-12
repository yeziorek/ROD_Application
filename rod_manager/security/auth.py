"""Authentication and authorization services."""
from __future__ import annotations
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session
from functools import wraps
from typing import Callable, Any

from rod_manager.domain.models import User, Permission
from rod_manager.security.passwords import verify_password, hash_password

LOCKOUT_THRESHOLD = 5
LOCKOUT_MINUTES = 15

class AuthError(Exception):
    pass


def create_user(session: Session, username: str, password: str) -> User:
    user = User(username=username, password_hash=hash_password(password))
    session.add(user)
    session.commit()
    return user


def login(session: Session, username: str, password: str) -> User:
    user = session.query(User).filter_by(username=username).first()
    if not user or not user.is_active:
        raise AuthError("Invalid credentials")
    now = datetime.now(timezone.utc)
    if user.locked_until and user.locked_until > now:
        raise AuthError("Account locked")
    if not verify_password(password, user.password_hash):
        user.failed_attempts += 1
        if user.failed_attempts >= LOCKOUT_THRESHOLD:
            user.locked_until = now + timedelta(minutes=LOCKOUT_MINUTES)
        session.commit()
        raise AuthError("Invalid credentials")
    # success
    user.failed_attempts = 0
    user.locked_until = None
    session.commit()
    return user


def ensure_permission(user: User, code: str) -> bool:
    return any(code == perm.code for role in user.roles for perm in role.permissions)


def require_permission(code: str):
    def decorator(fn: Callable[..., Any]):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = kwargs.get('current_user')
            if not user or not ensure_permission(user, code):
                raise AuthError(f"Missing permission: {code}")
            return fn(*args, **kwargs)
        return wrapper
    return decorator
