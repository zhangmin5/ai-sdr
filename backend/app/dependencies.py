"""FastAPI dependencies for authentication."""
from fastapi import Depends, HTTPException, Header
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User, UserRole
from app.services.auth import decode_access_token, hash_api_key

# auto_error=False so endpoints without auth don't 401
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)


def get_current_user(
    token: str | None = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User | None:
    """Extract current user from JWT token. Returns None if no token provided."""
    if token is None:
        return None
    payload = decode_access_token(token)
    if payload is None:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    user_id: int | None = payload.get("sub")
    if user_id is None:
        raise HTTPException(status_code=401, detail="Invalid token payload")
    user = db.query(User).filter(User.id == int(user_id)).first()
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    return user


def get_current_active_user(
    user: User | None = Depends(get_current_user),
) -> User:
    """Require an active user (must provide valid token)."""
    if user is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Inactive user")
    return user


def require_role(*roles: UserRole):
    """Dependency factory: check that the current user has one of the given roles."""
    def _checker(user: User = Depends(get_current_active_user)) -> User:
        if user.role not in roles:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return user
    return _checker


def get_api_key_user(
    api_key: str | None = Header(None, alias="X-API-Key"),
    db: Session = Depends(get_db),
) -> User | None:
    """Authenticate via API key header. Returns None if no key provided."""
    from app.models.user import APIKey
    if api_key is None:
        return None
    key_hash = hash_api_key(api_key)
    record = db.query(APIKey).filter(APIKey.key_hash == key_hash, APIKey.is_active == True).first()
    if record is None:
        raise HTTPException(status_code=401, detail="Invalid API key")
    # Update last_used
    from datetime import datetime, timezone
    record.last_used = datetime.now(timezone.utc)
    db.commit()
    user = db.query(User).filter(User.id == record.user_id).first()
    if user is None or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found or inactive")
    return user
