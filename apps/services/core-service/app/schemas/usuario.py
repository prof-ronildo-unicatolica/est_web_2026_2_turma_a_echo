import re
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

_EMAIL_ATOM = r"[a-z0-9!#$%&'*+/=?^_`{|}~-]+"
_EMAIL_LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
_EMAIL_PATTERN = re.compile(
    rf"{_EMAIL_ATOM}(?:\.{_EMAIL_ATOM})*@(?:{_EMAIL_LABEL}\.)+{_EMAIL_LABEL}",
    re.ASCII | re.IGNORECASE,
)


class RegisterRequest(BaseModel):
    nome: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True, min_length=1, max_length=100, pattern=r"^[^\x00]+$"
        ),
    ]
    email: str = Field(max_length=150)
    senha: str

    @field_validator("email")
    @classmethod
    def validar_email(cls, email: str) -> str:
        if not _EMAIL_PATTERN.fullmatch(email) or len(email.partition("@")[0]) > 64:
            raise ValueError("Informe um e-mail válido.")
        return email


class LoginRequest(BaseModel):
    email: str
    senha: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UsuarioPublic(BaseModel):
    """Perfil publico do usuario (nunca expoe senha)."""

    model_config = ConfigDict(from_attributes=True)

    email: str
    nome: str
    is_admin: bool
