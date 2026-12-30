from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.identifiers import make_slug
from app.models.admin_profile import AdminProfile
from app.models.business import Business, BusinessMember, BusinessRole, MembershipStatus
from app.models.user import User


def ensure_legacy_business(
    db: Session, user: User, profile: AdminProfile
) -> Business:
    """Keep seller profiles created by the old API attached to a business tenant."""
    business = db.execute(
        select(Business).where(Business.legacy_admin_profile_id == profile.id)
    ).scalar_one_or_none()
    if business is None:
        base_slug = make_slug(profile.business_name)
        slug = base_slug
        suffix = 2
        while db.execute(select(Business.id).where(Business.slug == slug)).first():
            slug = f"{base_slug[:72 - len(str(suffix))]}-{suffix}"
            suffix += 1
        business = Business(
            slug=slug,
            public_name=profile.business_name,
            tax_country="BR",
            timezone="America/Bahia",
            default_currency="BRL",
            status="active",
            created_by_user_id=user.id,
            legacy_admin_profile_id=profile.id,
        )
        db.add(business)
        db.flush()

    membership = db.execute(
        select(BusinessMember).where(
            BusinessMember.business_id == business.id,
            BusinessMember.user_id == user.id,
        )
    ).scalar_one_or_none()
    if membership is None:
        db.add(
            BusinessMember(
                business_id=business.id,
                user_id=user.id,
                role=BusinessRole.OWNER,
                status=MembershipStatus.ACTIVE,
            )
        )
    else:
        membership.role = BusinessRole.OWNER
        membership.status = MembershipStatus.ACTIVE
    business.public_name = profile.business_name
    return business
