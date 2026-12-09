import uuid
from typing import List

from sqlalchemy.orm import Session, joinedload

from app.models.hotel import Cidade, Hotel


class CidadeRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, nome: str) -> Cidade:
        cidade = Cidade(nome=nome.strip())

        self.db.add(cidade)
        self.db.commit()
        self.db.refresh(cidade)

        return cidade

    def list(self) -> list[Cidade]:
        return self.db.query(Cidade).order_by(Cidade.nome).all()

    def list_with_hoteis(self) -> List[Cidade]:
        return (
            self.db.query(Cidade)
            .options(joinedload(Cidade.hoteis).joinedload(Hotel.cidade))
            .order_by(Cidade.nome)
            .all()
        )

    def get_by_id(self, cidade_id: uuid.UUID) -> Cidade | None:
        return self.db.query(Cidade).filter(Cidade.id == cidade_id).first()

    def get_with_hoteis(self, cidade_id: uuid.UUID) -> Cidade | None:
        return (
            self.db.query(Cidade)
            .options(joinedload(Cidade.hoteis).joinedload(Hotel.cidade))
            .filter(Cidade.id == cidade_id)
            .first()
        )

    def get_by_nome(self, nome: str) -> Cidade | None:
        return self.db.query(Cidade).filter(Cidade.nome == nome).first()
