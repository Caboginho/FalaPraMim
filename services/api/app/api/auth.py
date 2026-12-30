from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, get_current_user, get_db
from app.core.businesses import ensure_legacy_business
from app.core.security import hash_password, issue_access_token, verify_password
from app.models.admin_profile import AdminProfile
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.admin_profile import AdminProfileIn
from app.schemas.auth import (
    AdminBootstrapIn,
    AuthTokenOut,
    LoginIn,
    RegisterIn,
)

router = APIRouter(prefix="/auth", tags=["auth"])


def _token_response(user: User, request: Request) -> AuthTokenOut:
    token = issue_access_token(
        user.id,
        user.token_version,
        request.app.state.auth_secret,
    )
    return AuthTokenOut(
        access_token=token,
        user={
            "id": user.id,
            "email": user.email,
            "name": user.name,
            "role": user.role.value,
        },
    )


@router.post(
    "/register", response_model=AuthTokenOut, status_code=status.HTTP_201_CREATED
)
def register(payload: RegisterIn, request: Request, db: Session = Depends(get_db)):
    existing = db.execute(
        select(User).where(User.email == payload.email)
    ).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )
    user = User(
        google_sub=f"local:{uuid.uuid4()}",
        email=payload.email,
        name=payload.name.strip(),
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return _token_response(user, request)


@router.post("/login", response_model=AuthTokenOut)
def login(payload: LoginIn, request: Request, db: Session = Depends(get_db)):
    user = db.execute(
        select(User).where(User.email == payload.email)
    ).scalar_one_or_none()
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return _token_response(user, request)


@router.post("/logout")
def logout(
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    user = db.execute(select(User).where(User.id == current.id)).scalar_one()
    user.token_version += 1
    db.commit()
    return {"status": "ok"}


@router.post("/bootstrap-admin")
def bootstrap_admin(
    payload: AdminBootstrapIn, request: Request, db: Session = Depends(get_db)
) -> dict[str, str]:
    admin_secret = request.app.state.admin_secret
    if not admin_secret:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Admin secret not set"
        )
    provided_secret = request.headers.get("X-Admin-Secret")
    if provided_secret != admin_secret:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid secret"
        )

    user = db.execute(
        select(User).where(User.email == payload.email)
    ).scalar_one_or_none()
    if user is None:
        user = User(
            google_sub=f"bootstrap:{payload.email}",
            email=payload.email,
            name=None,
            role=UserRole.ADMIN,
        )
        db.add(user)
    else:
        user.role = UserRole.ADMIN
    db.commit()
    return {"status": "ok"}


@router.post("/upgrade-admin")
def upgrade_admin(
    payload: AdminProfileIn,
    request: Request,
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    if (
        current.role != UserRole.ADMIN
        and not getattr(request.app.state, "allow_self_admin_upgrade", False)
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Self-service administrator setup is disabled",
        )
    user = db.execute(select(User).where(User.id == current.id)).scalar_one_or_none()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )
    user.role = UserRole.ADMIN
    profile = db.execute(
        select(AdminProfile).where(AdminProfile.user_id == user.id)
    ).scalar_one_or_none()
    if profile is None:
        profile = AdminProfile(
            user_id=user.id,
            owner_email=user.email,
            **payload.model_dump(),
        )
        db.add(profile)
        db.flush()
    else:
        for key, value in payload.model_dump().items():
            setattr(profile, key, value)
    ensure_legacy_business(db, user, profile)
    db.commit()
    return {"status": "ok"}
