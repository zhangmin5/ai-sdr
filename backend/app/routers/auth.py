"""Authentication and user management router."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session
from typing import Optional

from app.database import get_db
from app.models.user import User, UserRole, APIKey
from app.services.auth import (
    hash_password,
    verify_password,
    create_access_token,
    generate_api_key,
    hash_api_key,
)
from app.dependencies import get_current_active_user

router = APIRouter()


# ---- Schemas ----

class RegisterRequest(BaseModel):
    email: str
    password: str
    full_name: str = ""


class LoginRequest(BaseModel):
    email: str
    password: str


class UserResponse(BaseModel):
    id: int
    email: str
    full_name: str
    avatar_url: Optional[str] = None
    role: str
    team_id: Optional[int] = None
    is_active: bool
    last_login: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class UpdateProfileRequest(BaseModel):
    full_name: Optional[str] = None
    avatar_url: Optional[str] = None


class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str


class APIKeyCreate(BaseModel):
    name: str = "Default"


class APIKeyResponse(BaseModel):
    id: int
    name: str
    key_prefix: str
    last_used: Optional[datetime] = None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class APIKeyCreateResponse(BaseModel):
    id: int
    name: str
    key: str  # full key, only shown once
    key_prefix: str


# ---- Endpoints ----

@router.post("/register", response_model=TokenResponse)
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    """Register a new user."""
    if not data.email or not data.password:
        raise HTTPException(status_code=422, detail="Email and password are required")
    existing = db.query(User).filter(User.email == data.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    user = User(
        email=data.email,
        hashed_password=hash_password(data.password),
        full_name=data.full_name,
        role=UserRole.agent,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token({"sub": str(user.id)})
    return TokenResponse(access_token=token, user=user)


@router.post("/login", response_model=TokenResponse)
def login(data: LoginRequest, db: Session = Depends(get_db)):
    """Login with email and password."""
    user = db.query(User).filter(User.email == data.email).first()
    if not user or not verify_password(data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is deactivated")
    # Update last_login
    user.last_login = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user)
    token = create_access_token({"sub": str(user.id)})
    return TokenResponse(access_token=token, user=user)


@router.get("/me", response_model=UserResponse)
def get_profile(user: User = Depends(get_current_active_user)):
    """Get current user profile."""
    return user


@router.put("/me", response_model=UserResponse)
def update_profile(
    data: UpdateProfileRequest,
    user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """Update current user profile."""
    if data.full_name is not None:
        user.full_name = data.full_name
    if data.avatar_url is not None:
        user.avatar_url = data.avatar_url
    db.commit()
    db.refresh(user)
    return user


@router.put("/change-password")
def change_password(
    data: ChangePasswordRequest,
    user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """Change current user's password."""
    if not verify_password(data.old_password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    user.hashed_password = hash_password(data.new_password)
    db.commit()
    return {"message": "Password changed successfully"}


@router.post("/api-keys", response_model=APIKeyCreateResponse)
def create_api_key(
    data: APIKeyCreate,
    user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """Create a new API key."""
    raw_key = generate_api_key()
    key_hash = hash_api_key(raw_key)
    prefix = raw_key[:8]
    api_key = APIKey(
        user_id=user.id,
        name=data.name,
        key_hash=key_hash,
        key_prefix=prefix,
    )
    db.add(api_key)
    db.commit()
    db.refresh(api_key)
    return APIKeyCreateResponse(
        id=api_key.id,
        name=api_key.name,
        key=raw_key,
        key_prefix=prefix,
    )


@router.get("/api-keys", response_model=list[APIKeyResponse])
def list_api_keys(
    user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """List current user's API keys (prefix only)."""
    keys = db.query(APIKey).filter(APIKey.user_id == user.id).all()
    return keys


@router.delete("/api-keys/{key_id}")
def revoke_api_key(
    key_id: int,
    user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """Revoke (soft-delete) an API key."""
    api_key = db.query(APIKey).filter(APIKey.id == key_id, APIKey.user_id == user.id).first()
    if not api_key:
        raise HTTPException(status_code=404, detail="API key not found")
    api_key.is_active = False
    db.commit()
    return {"message": "API key revoked"}
