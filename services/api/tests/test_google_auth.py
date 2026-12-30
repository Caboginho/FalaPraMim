from __future__ import annotations

from copy import deepcopy
from typing import Any

import pytest
from google.auth import exceptions as google_exceptions

from app.core import google_auth
from app.core.google_auth import (
    GoogleTokenError,
    GoogleVerificationUnavailable,
    verify_google_id_token,
)

VALID_CLAIMS: dict[str, Any] = {
    "iss": "https://accounts.google.com",
    "aud": "falapramim-web-client",
    "email_verified": True,
    "sub": "google-subject-123",
    "email": "Cliente@Example.com",
    "name": "Cliente de Teste",
}


def _mock_claims(monkeypatch: pytest.MonkeyPatch, claims: dict[str, Any]) -> None:
    monkeypatch.setattr(
        google_auth.id_token,
        "verify_oauth2_token",
        lambda token, request, audience=None: claims,
    )


def test_verify_google_id_token_returns_normalized_verified_identity(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    claims = deepcopy(VALID_CLAIMS)
    _mock_claims(monkeypatch, claims)

    identity = verify_google_id_token("signed-id-token", {"falapramim-web-client"})

    assert identity == {
        "sub": "google-subject-123",
        "email": "cliente@example.com",
        "name": "Cliente de Teste",
    }


@pytest.mark.parametrize(
    ("claim", "value"),
    [
        ("iss", "https://attacker.example"),
        ("aud", "different-client"),
        ("email_verified", False),
        ("sub", ""),
        ("email", "not-an-email"),
    ],
)
def test_verify_google_id_token_rejects_untrusted_claims(
    monkeypatch: pytest.MonkeyPatch,
    claim: str,
    value: Any,
) -> None:
    claims = deepcopy(VALID_CLAIMS)
    claims[claim] = value
    _mock_claims(monkeypatch, claims)

    with pytest.raises(GoogleTokenError):
        verify_google_id_token("signed-id-token", {"falapramim-web-client"})


def test_verify_google_id_token_requires_configured_audience() -> None:
    with pytest.raises(GoogleVerificationUnavailable):
        verify_google_id_token("signed-id-token", set())


def test_verify_google_id_token_maps_google_transport_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail_verification(token: str, request: Any, audience: str | None = None):
        raise google_exceptions.TransportError("offline")

    monkeypatch.setattr(google_auth.id_token, "verify_oauth2_token", fail_verification)

    with pytest.raises(GoogleVerificationUnavailable):
        verify_google_id_token("signed-id-token", {"falapramim-web-client"})
