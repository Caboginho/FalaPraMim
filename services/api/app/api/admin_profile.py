from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, get_current_user, require_seller
from app.db.session import get_db
from app.models.admin_profile import AdminProfile
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.admin_profile import AdminProfileIn, AdminProfileOut

router = APIRouter(prefix="/admin/profile", tags=["admin"])


@router.get("", response_model=AdminProfileOut)
def get_admin_profile(
    user: CurrentUser = Depends(require_seller),
    db: Session = Depends(get_db),
) -> AdminProfile:
    profile = db.execute(
        select(AdminProfile).where(AdminProfile.user_id == user.id)
    ).scalar_one_or_none()
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Admin profile not found"
        )
    return profile


@router.put("", response_model=AdminProfileOut)
def upsert_admin_profile(
    payload: AdminProfileIn,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AdminProfile:
    db_user = db.execute(select(User).where(User.id == user.id)).scalar_one_or_none()
    if db_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )
    if db_user.role != UserRole.ADMIN:
        db_user.role = UserRole.ADMIN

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
    else:
        for key, value in payload.model_dump().items():
            setattr(profile, key, value)
    db.commit()
    db.refresh(profile)
    return profile
