from __future__ import annotations

from dataclasses import dataclass

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.admin_profile import AdminProfile
from app.models.enums import UserRole
from app.models.user import User


@dataclass(frozen=True)
class CurrentUser:
    id: str
    email: str
    role: UserRole


def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
) -> CurrentUser:
    authorization = request.headers.get("Authorization", "")
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized"
        )
    payload = decode_access_token(token, request.app.state.auth_secret)
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token"
        )
    user = db.execute(
        select(User).where(User.id == str(payload["sub"]))
    ).scalar_one_or_none()
    if user is None or user.token_version != int(payload["ver"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or revoked token"
        )
    return CurrentUser(id=user.id, email=user.email, role=user.role)


def require_admin(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    if user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")
    return user


def require_seller(
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CurrentUser:
    if user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Platform administrator role required",
        )
    profile = db.execute(
        select(AdminProfile.id).where(AdminProfile.user_id == user.id)
    ).scalar_one_or_none()
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Seller profile required",
        )
    return user


__all__ = [
    "CurrentUser",
    "get_current_user",
    "require_admin",
    "require_seller",
    "get_db",
]
