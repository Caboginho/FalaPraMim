from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time

PASSWORD_ITERATIONS = 310_000
TOKEN_TTL_SECONDS = 12 * 60 * 60


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PASSWORD_ITERATIONS
    )
    return f"pbkdf2_sha256${PASSWORD_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, encoded: str | None) -> bool:
    if not encoded:
        return False
    try:
        algorithm, iterations, salt_hex, digest_hex = encoded.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt_hex),
            int(iterations),
        )
        return hmac.compare_digest(digest.hex(), digest_hex)
    except (ValueError, TypeError):
        return False


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def issue_access_token(user_id: str, token_version: int, secret: str) -> str:
    now = int(time.time())
    payload = _b64url(
        json.dumps(
            {
                "sub": user_id,
                "ver": token_version,
                "iat": now,
                "exp": now + TOKEN_TTL_SECONDS,
            },
            separators=(",", ":"),
        ).encode("utf-8")
    )
    signature = _b64url(
        hmac.new(
            secret.encode("utf-8"), payload.encode("ascii"), hashlib.sha256
        ).digest()
    )
    return f"{payload}.{signature}"


def decode_access_token(token: str, secret: str) -> dict[str, object] | None:
    try:
        payload, signature = token.split(".", 1)
        expected = _b64url(
            hmac.new(
                secret.encode("utf-8"), payload.encode("ascii"), hashlib.sha256
            ).digest()
        )
        if not hmac.compare_digest(signature, expected):
            return None
        encoded_payload = payload + "=" * (-len(payload) % 4)
        data = json.loads(base64.urlsafe_b64decode(encoded_payload).decode("utf-8"))
        if not isinstance(data, dict) or int(data.get("exp", 0)) <= int(time.time()):
            return None
        if not isinstance(data.get("sub"), str) or not isinstance(data.get("ver"), int):
            return None
        return data
    except (ValueError, TypeError, json.JSONDecodeError, UnicodeDecodeError):
        return None
