import sqlite3

from psycopg2.errors import UniqueViolation
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.usuario import Usuario


class EmailJaCadastradoError(Exception):
    pass


def _violou_unicidade_email(orig: BaseException) -> bool:
    if isinstance(orig, UniqueViolation):
        return (
            orig.diag.table_name == "usuarios"
            and orig.diag.constraint_name == "usuarios_email_key"
        )
    return (
        isinstance(orig, sqlite3.IntegrityError)
        and str(orig) == "UNIQUE constraint failed: usuarios.email"
    )


class UsuarioRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_email(self, email: str) -> Usuario | None:
        return self.db.query(Usuario).filter(Usuario.email == email).first()

    def email_exists(self, email: str) -> bool:
        return self.get_by_email(email) is not None

    def create(
        self,
        nome: str,
        email: str,
        senha_hash: str,
        is_admin: bool = False,
    ) -> Usuario:
        usuario = Usuario(
            nome=nome,
            email=email,
            senha_hash=senha_hash,
            is_admin=is_admin,
        )

        self.db.add(usuario)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            if _violou_unicidade_email(exc.orig):
                raise EmailJaCadastradoError from exc
            raise
        self.db.refresh(usuario)

        return usuario
