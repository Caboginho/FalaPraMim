from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser
from app.models.business import (
    Business,
    BusinessMember,
    BusinessRole,
    MembershipStatus,
)

MANAGEMENT_ROLES = {BusinessRole.OWNER, BusinessRole.MANAGER}


def resolve_business_membership(
    db: Session,
    user: CurrentUser,
    business_id: str | None,
    *,
    allowed_roles: set[BusinessRole] | None = None,
) -> tuple[Business, BusinessMember]:
    stmt = (
        select(Business, BusinessMember)
        .join(BusinessMember, BusinessMember.business_id == Business.id)
        .where(
            BusinessMember.user_id == user.id,
            BusinessMember.status == MembershipStatus.ACTIVE,
            Business.status == "active",
        )
        .order_by(Business.public_name)
    )
    if business_id:
        stmt = stmt.where(Business.id == business_id)

    matches = list(db.execute(stmt).all())
    if business_id and not matches:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Você não tem acesso ativo a este negócio",
        )
    if not business_id and not matches:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="É necessária uma associação ativa a um negócio",
        )
    if not business_id and len(matches) > 1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Informe X-Business-Id quando houver mais de um negócio ativo",
        )

    business, membership = matches[0]
    if allowed_roles is not None and membership.role not in allowed_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Seu papel não permite esta operação",
        )
    return business, membership
