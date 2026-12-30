from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.business_access import MANAGEMENT_ROLES, resolve_business_membership
from app.api.deps import CurrentUser, get_current_user
from app.core.identifiers import make_slug
from app.db.session import get_db
from app.models.business import (
    Business,
    BusinessMember,
    BusinessRole,
    MembershipStatus,
)
from app.models.user import User
from app.schemas.business import (
    BusinessCreate,
    BusinessLogisticsUpdate,
    BusinessMemberInvite,
    BusinessMemberOut,
    BusinessMembershipOut,
    BusinessMemberUpdate,
    BusinessOut,
    DeliveryQuoteOut,
    DeliveryQuoteRequest,
)
from app.services.routing import calculate_delivery_quote

router = APIRouter(prefix="/businesses", tags=["businesses"])


def _membership_output(
    business: Business, membership: BusinessMember
) -> BusinessMembershipOut:
    return BusinessMembershipOut(
        **BusinessOut.model_validate(business).model_dump(),
        membership_id=membership.id,
        member_role=membership.role,
        membership_status=membership.status,
    )


@router.post("", response_model=BusinessMembershipOut, status_code=201)
def create_business(
    payload: BusinessCreate,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BusinessMembershipOut:
    base_slug = make_slug(payload.public_name)
    slug = base_slug
    suffix = 2
    while db.execute(select(Business.id).where(Business.slug == slug)).first():
        slug = f"{base_slug[: 72 - len(str(suffix))]}-{suffix}"
        suffix += 1

    business = Business(
        slug=slug,
        public_name=payload.public_name,
        legal_name=payload.legal_name,
        tax_country=payload.tax_country,
        timezone=payload.timezone,
        default_currency=payload.default_currency,
        status="active",
        created_by_user_id=user.id,
    )
    membership = BusinessMember(
        business=business,
        user_id=user.id,
        role=BusinessRole.OWNER,
        status=MembershipStatus.ACTIVE,
        accepted_at=datetime.now(UTC),
    )
    db.add_all([business, membership])
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Não foi possível reservar o endereço do negócio; tente novamente",
        ) from exc
    db.refresh(business)
    db.refresh(membership)
    return _membership_output(business, membership)


@router.get("", response_model=list[BusinessMembershipOut])
def list_my_businesses(
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[BusinessMembershipOut]:
    rows = db.execute(
        select(Business, BusinessMember)
        .join(BusinessMember, BusinessMember.business_id == Business.id)
        .where(BusinessMember.user_id == user.id)
        .order_by(Business.public_name)
    ).all()
    return [_membership_output(business, member) for business, member in rows]


@router.get("/{business_id}", response_model=BusinessOut)
def get_business(
    business_id: str,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Business:
    business, _ = resolve_business_membership(db, user, business_id)
    return business


@router.put("/{business_id}/logistics", response_model=BusinessOut)
def update_business_logistics(
    business_id: str,
    payload: BusinessLogisticsUpdate,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Business:
    business, _ = resolve_business_membership(
        db, user, business_id, allowed_roles=MANAGEMENT_ROLES
    )
    business.latitude = payload.latitude
    business.longitude = payload.longitude
    business.delivery_base_cents = payload.delivery_base_cents
    business.delivery_per_km_cents = payload.delivery_per_km_cents
    business.delivery_road_factor = payload.delivery_road_factor
    business.delivery_average_speed_kmh = payload.delivery_average_speed_kmh
    business.updated_at = datetime.now(UTC)
    db.commit()
    db.refresh(business)
    return business


@router.post("/{business_id}/delivery-quote", response_model=DeliveryQuoteOut)
def quote_business_delivery(
    business_id: str,
    payload: DeliveryQuoteRequest,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DeliveryQuoteOut:
    business = db.get(Business, business_id)
    if business is None or business.status != "active":
        raise HTTPException(status_code=404, detail="Negócio não encontrado")
    try:
        quote = calculate_delivery_quote(business, payload.latitude, payload.longitude)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return DeliveryQuoteOut(
        business_id=business.id,
        currency=business.default_currency,
        distance_km=quote.distance_km,
        fee_cents=quote.fee_cents,
        eta_minutes=quote.eta_minutes,
        route_geometry=quote.route_geometry,
        routing_source=quote.routing_source,
    )


@router.get("/{business_id}/members", response_model=list[BusinessMemberOut])
def list_business_members(
    business_id: str,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[BusinessMemberOut]:
    resolve_business_membership(db, user, business_id, allowed_roles=MANAGEMENT_ROLES)
    rows = db.execute(
        select(BusinessMember, User)
        .join(User, BusinessMember.user_id == User.id)
        .where(BusinessMember.business_id == business_id)
        .order_by(User.email)
    ).all()
    return [
        BusinessMemberOut(
            id=member.id,
            business_id=member.business_id,
            user_id=member.user_id,
            email=account.email,
            name=account.name,
            role=member.role,
            status=member.status,
            accepted_at=member.accepted_at,
        )
        for member, account in rows
    ]


@router.post(
    "/{business_id}/members",
    response_model=BusinessMemberOut,
    status_code=status.HTTP_201_CREATED,
)
def invite_business_member(
    business_id: str,
    payload: BusinessMemberInvite,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BusinessMemberOut:
    _, actor = resolve_business_membership(
        db, user, business_id, allowed_roles=MANAGEMENT_ROLES
    )
    if payload.role == BusinessRole.OWNER and actor.role != BusinessRole.OWNER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Somente um proprietário pode convidar outro proprietário",
        )
    invitee = db.execute(
        select(User).where(User.email == payload.email)
    ).scalar_one_or_none()
    if invitee is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="A pessoa precisa criar uma conta antes do convite",
        )
    existing = db.execute(
        select(BusinessMember).where(
            BusinessMember.business_id == business_id,
            BusinessMember.user_id == invitee.id,
        )
    ).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Esta pessoa já tem uma associação neste negócio",
        )
    member = BusinessMember(
        business_id=business_id,
        user_id=invitee.id,
        role=payload.role,
        status=MembershipStatus.INVITED,
        invited_by_user_id=user.id,
    )
    db.add(member)
    db.commit()
    db.refresh(member)
    return BusinessMemberOut(
        id=member.id,
        business_id=business_id,
        user_id=invitee.id,
        email=invitee.email,
        name=invitee.name,
        role=member.role,
        status=member.status,
        accepted_at=member.accepted_at,
    )


@router.post(
    "/{business_id}/members/{member_id}/accept", response_model=BusinessMemberOut
)
def accept_business_invitation(
    business_id: str,
    member_id: str,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BusinessMemberOut:
    member = db.execute(
        select(BusinessMember).where(
            BusinessMember.id == member_id,
            BusinessMember.business_id == business_id,
            BusinessMember.user_id == user.id,
        )
    ).scalar_one_or_none()
    if member is None or member.status != MembershipStatus.INVITED:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Convite pendente não encontrado para esta conta",
        )
    member.status = MembershipStatus.ACTIVE
    member.accepted_at = datetime.now(UTC)
    db.commit()
    db.refresh(member)
    return BusinessMemberOut(
        id=member.id,
        business_id=business_id,
        user_id=user.id,
        email=user.email,
        name=db.get(User, user.id).name,
        role=member.role,
        status=member.status,
        accepted_at=member.accepted_at,
    )


@router.patch("/{business_id}/members/{member_id}", response_model=BusinessMemberOut)
def update_business_member(
    business_id: str,
    member_id: str,
    payload: BusinessMemberUpdate,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BusinessMemberOut:
    _, actor = resolve_business_membership(
        db, user, business_id, allowed_roles=MANAGEMENT_ROLES
    )
    member = db.execute(
        select(BusinessMember).where(
            BusinessMember.id == member_id,
            BusinessMember.business_id == business_id,
        )
    ).scalar_one_or_none()
    if member is None:
        raise HTTPException(status_code=404, detail="Associação não encontrada")
    if actor.role != BusinessRole.OWNER and (
        member.role == BusinessRole.OWNER or payload.role == BusinessRole.OWNER
    ):
        raise HTTPException(
            status_code=403,
            detail="Somente um proprietário pode alterar o papel de proprietário",
        )
    if member.role == BusinessRole.OWNER and (
        payload.role not in (None, BusinessRole.OWNER)
        or payload.status == MembershipStatus.SUSPENDED
    ):
        active_owners = (
            db.execute(
                select(BusinessMember.id).where(
                    BusinessMember.business_id == business_id,
                    BusinessMember.role == BusinessRole.OWNER,
                    BusinessMember.status == MembershipStatus.ACTIVE,
                )
            )
            .scalars()
            .all()
        )
        if len(active_owners) <= 1:
            raise HTTPException(
                status_code=409,
                detail="O negócio precisa manter pelo menos um proprietário ativo",
            )
    if payload.role is not None:
        member.role = payload.role
    if payload.status is not None:
        member.status = payload.status
        if payload.status == MembershipStatus.ACTIVE and member.accepted_at is None:
            member.accepted_at = datetime.now(UTC)
    db.commit()
    db.refresh(member)
    account = db.get(User, member.user_id)
    return BusinessMemberOut(
        id=member.id,
        business_id=business_id,
        user_id=member.user_id,
        email=account.email,
        name=account.name,
        role=member.role,
        status=member.status,
        accepted_at=member.accepted_at,
    )
