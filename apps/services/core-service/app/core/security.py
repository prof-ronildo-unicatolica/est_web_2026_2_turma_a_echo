from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt
import jwt

from app.core.config import settings


class SenhaInvalidaError(ValueError):
    pass


def _senha_bcrypt_bytes(password: str) -> bytes:
    try:
        password_bytes = password.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise SenhaInvalidaError("A senha deve ser texto UTF-8 válido.") from exc

    if not 1 <= len(password_bytes) <= 72:
        raise SenhaInvalidaError("A senha deve ter entre 1 e 72 bytes em UTF-8.")
    return password_bytes


def hash_password(password: str) -> str:
    """Gera o hash bcrypt de uma senha."""
    return bcrypt.hashpw(
        _senha_bcrypt_bytes(password),
        bcrypt.gensalt(),
    ).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifica se a senha informada corresponde ao hash salvo."""
    try:
        return bcrypt.checkpw(
            _senha_bcrypt_bytes(plain_password),
            hashed_password.encode("utf-8"),
        )
    except ValueError:
        return False


def create_access_token(
    subject: str,
    expires_delta: timedelta | None = None,
) -> str:
    """Cria um token JWT com identificação do usuário e expiração."""
    if expires_delta is None:
        expires_delta = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    expire = datetime.now(timezone.utc) + expires_delta

    payload = {
        "sub": subject,
        "exp": expire,
    }

    return jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )


def decode_access_token(token: str) -> dict[str, Any]:
    """Decodifica e valida assinatura e expiração de um token JWT."""
    return jwt.decode(
        token,
        settings.SECRET_KEY,
        algorithms=[settings.JWT_ALGORITHM],
    )
