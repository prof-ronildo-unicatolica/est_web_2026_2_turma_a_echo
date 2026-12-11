import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.hotel import Quarto


class QuartoRepository:
    """Persiste quartos na transação gerenciada pelo service."""

    def __init__(self, db: Session):
        self.db = db

    def create(self, quarto: Quarto) -> Quarto:
        self.db.add(quarto)
        self.db.flush()
        return quarto

    def list(self, hotel_id: uuid.UUID | None = None) -> list[Quarto]:
        consulta = select(Quarto).order_by(Quarto.numero, Quarto.hotel_id)
        if hotel_id is not None:
            consulta = consulta.where(Quarto.hotel_id == hotel_id)
        return list(self.db.scalars(consulta))

    def get_by_id(
        self, quarto_id: uuid.UUID, *, for_update: bool = False
    ) -> Quarto | None:
        consulta = select(Quarto).where(Quarto.id == quarto_id)
        if for_update:
            consulta = consulta.with_for_update().execution_options(
                populate_existing=True
            )
        return self.db.scalar(consulta)

    def get_by_hotel_and_numero(
        self, hotel_id: uuid.UUID, numero: str
    ) -> Quarto | None:
        return self.db.scalar(
            select(Quarto).where(Quarto.hotel_id == hotel_id, Quarto.numero == numero)
        )

    def update(self, quarto: Quarto) -> Quarto:
        self.db.flush()
        return quarto

    def delete(self, quarto: Quarto) -> None:
        self.db.delete(quarto)
        self.db.flush()
