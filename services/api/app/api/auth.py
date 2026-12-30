from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, get_current_user, get_db
from app.core.businesses import ensure_legacy_business
from app.core.google_auth import (
    GoogleTokenError,
    GoogleVerificationUnavailable,
    verify_google_id_token,
)
from app.core.security import hash_password, issue_access_token, verify_password
from app.models.admin_profile import AdminProfile
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.admin_profile import AdminProfileIn
from app.schemas.auth import (
    AdminBootstrapIn,
    AuthTokenOut,
    GoogleTokenIn,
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


@router.post("/google", response_model=AuthTokenOut)
def google_login(
    payload: GoogleTokenIn,
    request: Request,
    db: Session = Depends(get_db),
) -> AuthTokenOut:
    audiences = getattr(request.app.state, "google_oauth_client_ids", set())
    if isinstance(audiences, str):
        audiences = {item.strip() for item in audiences.split(",") if item.strip()}
    if not audiences:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Login com Google ainda não foi configurado",
        )
    try:
        identity = verify_google_id_token(
            payload.id_token.get_secret_value(), set(audiences)
        )
    except GoogleVerificationUnavailable as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Não foi possível validar a identidade com o Google",
        ) from exc
    except GoogleTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Não foi possível validar esta conta Google",
        ) from exc

    user = db.execute(
        select(User).where(User.google_sub == identity["sub"])
    ).scalar_one_or_none()
    if user is None:
        email_owner = db.execute(
            select(User).where(User.email == identity["email"])
        ).scalar_one_or_none()
        if email_owner is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Este e-mail já tem uma conta. Entre com sua senha e vincule "
                    "o Google na tela Configurações."
                ),
            )
        user = User(
            google_sub=identity["sub"],
            email=identity["email"],
            name=identity["name"],
            role=UserRole.USER,
        )
        db.add(user)
        try:
            db.commit()
        except IntegrityError as exc:
            db.rollback()
            user = db.execute(
                select(User).where(User.google_sub == identity["sub"])
            ).scalar_one_or_none()
            if user is None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Não foi possível criar a conta Google; tente novamente",
                ) from exc
    return _token_response(user, request)


@router.post("/google/link")
def link_google_account(
    payload: GoogleTokenIn,
    request: Request,
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    audiences = getattr(request.app.state, "google_oauth_client_ids", set())
    if isinstance(audiences, str):
        audiences = {item.strip() for item in audiences.split(",") if item.strip()}
    if not audiences:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Login com Google ainda não foi configurado",
        )
    try:
        identity = verify_google_id_token(
            payload.id_token.get_secret_value(), set(audiences)
        )
    except GoogleVerificationUnavailable as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Não foi possível validar a identidade com o Google",
        ) from exc
    except GoogleTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Não foi possível validar esta conta Google",
        ) from exc

    user = db.get(User, current.id)
    if user is None:
        raise HTTPException(status_code=404, detail="Conta não encontrada")
    owner = db.execute(
        select(User).where(User.google_sub == identity["sub"])
    ).scalar_one_or_none()
    if owner is not None and owner.id != user.id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Esta conta Google já está vinculada a outro usuário",
        )
    if owner is None and not user.google_sub.startswith(
        ("local:", "bootstrap:", "seed:")
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Já existe outra conta Google vinculada a este usuário",
        )

    if user.google_sub != identity["sub"]:
        user.google_sub = identity["sub"]
        try:
            db.commit()
        except IntegrityError as exc:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Esta conta Google já foi vinculada; atualize a tela",
            ) from exc
    return {"status": "linked", "google_email": identity["email"]}


@router.get("/google/status")
def google_account_status(
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, bool]:
    user = db.get(User, current.id)
    if user is None:
        raise HTTPException(status_code=404, detail="Conta não encontrada")
    linked = not user.google_sub.startswith(("local:", "bootstrap:", "seed:"))
    return {"linked": linked}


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
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    if current.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "A conta de negócio é configurada em Negócios e equipe; "
                "somente um administrador da plataforma pode editar "
                "este cadastro legado"
            ),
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
