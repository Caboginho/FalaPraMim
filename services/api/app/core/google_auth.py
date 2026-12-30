from __future__ import annotations

from typing import Any

from google.auth import exceptions as google_exceptions
from google.auth.transport.requests import Request as GoogleRequest
from google.oauth2 import id_token


class GoogleTokenError(ValueError):
    """The supplied Google ID token is invalid for this application."""


class GoogleVerificationUnavailable(RuntimeError):
    """Google's signing keys could not be reached to verify the token."""


def verify_google_id_token(
    token: str, allowed_audiences: set[str]
) -> dict[str, Any]:
    if not allowed_audiences:
        raise GoogleVerificationUnavailable("Login com Google não configurado")
    if not token or len(token) > 8192:
        raise GoogleTokenError("Token Google inválido")

    try:
        claims = id_token.verify_oauth2_token(
            token, GoogleRequest(), audience=None
        )
    except google_exceptions.TransportError as exc:
        raise GoogleVerificationUnavailable(
            "Não foi possível validar a identidade com o Google"
        ) from exc
    except (ValueError, google_exceptions.GoogleAuthError) as exc:
        raise GoogleTokenError("Token Google inválido ou expirado") from exc

    if claims.get("iss") not in {
        "accounts.google.com",
        "https://accounts.google.com",
    }:
        raise GoogleTokenError("Emissor do token Google inválido")
    if claims.get("aud") not in allowed_audiences:
        raise GoogleTokenError("Este token não foi emitido para o FalaPraMim!")
    if claims.get("email_verified") not in {True, "true"}:
        raise GoogleTokenError("O Google não confirmou este endereço de e-mail")

    subject = claims.get("sub")
    email = claims.get("email")
    if not isinstance(subject, str) or not subject or len(subject) > 255:
        raise GoogleTokenError("Identificador da conta Google ausente")
    if not isinstance(email, str) or "@" not in email or len(email) > 254:
        raise GoogleTokenError("E-mail Google inválido")

    name = claims.get("name")
    return {
        "sub": subject,
        "email": email.strip().lower(),
        "name": name.strip()[:255] if isinstance(name, str) else None,
    }
