import sqlite3
import uuid
from collections.abc import Iterator
from contextlib import contextmanager

from psycopg2.errors import ForeignKeyViolation, UniqueViolation
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.hotel import Quarto
from app.repositories.hotel_repository import HotelRepository
from app.repositories.quarto_repository import QuartoRepository
from app.schemas.quarto import (
    QuartoCreateSchema,
    QuartoResponseSchema,
    QuartoUpdateSchema,
)
from app.services.excecoes import (
    HotelNaoEncontradoError,
    NumeroQuartoJaExisteError,
    QuartoNaoEncontradoError,
)

NUMERO_DUPLICADO = "Já existe um quarto com esse número no hotel."


def _violou_unicidade_do_numero(orig: BaseException) -> bool:
    if isinstance(orig, UniqueViolation):
        return (
            orig.diag.table_name == "quartos"
            and orig.diag.constraint_name == "uq_quartos_hotel_id_numero"
        )
    return (
        isinstance(orig, sqlite3.IntegrityError)
        and str(orig) == "UNIQUE constraint failed: quartos.hotel_id, quartos.numero"
    )


class QuartoService:
    def __init__(self, db: Session):
        self.db = db
        self.repository = QuartoRepository(db)
        self.hotel_repository = HotelRepository(db)

    @contextmanager
    def _escrita(self) -> Iterator[None]:
        try:
            yield
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            if _violou_unicidade_do_numero(exc.orig):
                raise NumeroQuartoJaExisteError(NUMERO_DUPLICADO) from exc
            if (
                isinstance(exc.orig, ForeignKeyViolation)
                and exc.orig.diag.table_name == "quartos"
                and exc.orig.diag.constraint_name == "quartos_hotel_id_fkey"
            ):
                raise HotelNaoEncontradoError(
                    "Hotel vinculado não encontrado."
                ) from exc
            raise
        except Exception:
            self.db.rollback()
            raise

    def _validar_hotel(self, hotel_id: uuid.UUID) -> None:
        if self.hotel_repository.get_by_id(hotel_id) is None:
            raise HotelNaoEncontradoError(f"Hotel com id '{hotel_id}' não encontrado.")

    def _validar_numero(
        self, hotel_id: uuid.UUID, numero: str, quarto_id: uuid.UUID | None = None
    ) -> None:
        existente = self.repository.get_by_hotel_and_numero(hotel_id, numero)
        if existente is not None and existente.id != quarto_id:
            raise NumeroQuartoJaExisteError(NUMERO_DUPLICADO)

    def criar(self, payload: QuartoCreateSchema) -> QuartoResponseSchema:
        with self._escrita():
            self._validar_hotel(payload.hotel_id)
            self._validar_numero(payload.hotel_id, payload.numero)
            quarto = self.repository.create(Quarto(**payload.model_dump()))
            resposta = QuartoResponseSchema.model_validate(quarto)
        return resposta

    def listar(self, hotel_id: uuid.UUID | None = None) -> list[Quarto]:
        if hotel_id is not None:
            self._validar_hotel(hotel_id)
        return self.repository.list(hotel_id=hotel_id)

    def buscar_por_id(
        self, quarto_id: uuid.UUID, *, for_update: bool = False
    ) -> Quarto:
        quarto = self.repository.get_by_id(quarto_id, for_update=for_update)
        if quarto is None:
            raise QuartoNaoEncontradoError(
                f"Quarto com id '{quarto_id}' não encontrado."
            )
        return quarto

    def atualizar(
        self, quarto_id: uuid.UUID, payload: QuartoUpdateSchema
    ) -> QuartoResponseSchema:
        alteracoes = payload.model_dump(exclude_unset=True)
        with self._escrita():
            quarto = self.buscar_por_id(quarto_id, for_update=True)
            hotel_id = alteracoes.get("hotel_id", quarto.hotel_id)
            numero = alteracoes.get("numero", quarto.numero)
            self._validar_hotel(hotel_id)
            self._validar_numero(hotel_id, numero, quarto.id)
            for campo, valor in alteracoes.items():
                setattr(quarto, campo, valor)
            self.repository.update(quarto)
            resposta = QuartoResponseSchema.model_validate(quarto)
        return resposta

    def excluir(self, quarto_id: uuid.UUID) -> None:
        with self._escrita():
            quarto = self.buscar_por_id(quarto_id, for_update=True)
            self.repository.delete(quarto)
