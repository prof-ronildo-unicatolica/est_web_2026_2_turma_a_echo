import uuid
from decimal import Decimal
from typing import List

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.tutorial import Base  # reutiliza Base definida em tutorial.py


class Cidade(Base):
    __tablename__ = "cidades"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    nome: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)

    hoteis: Mapped[List["Hotel"]] = relationship(
        "Hotel", back_populates="cidade", cascade="all, delete-orphan"
    )


class Hotel(Base):
    __tablename__ = "hoteis"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    nome: Mapped[str] = mapped_column(String(100), nullable=False)

    cidade_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("cidades.id", ondelete="CASCADE"), nullable=False
    )

    estrelas: Mapped[int] = mapped_column(Integer, nullable=False)

    cidade: Mapped["Cidade"] = relationship("Cidade", back_populates="hoteis")
    quartos: Mapped[List["Quarto"]] = relationship(
        back_populates="hotel", cascade="all, delete-orphan", passive_deletes=True
    )


class Quarto(Base):
    __tablename__ = "quartos"
    __table_args__ = (
        UniqueConstraint("hotel_id", "numero", name="uq_quartos_hotel_id_numero"),
        CheckConstraint(
            "numero ~ '[^[:space:]]'", name="ck_quartos_numero_preenchido"
        ).ddl_if(dialect="postgresql"),
        CheckConstraint(
            "tipo ~ '[^[:space:]]'", name="ck_quartos_tipo_preenchido"
        ).ddl_if(dialect="postgresql"),
        CheckConstraint(
            "trim(numero, char(9, 10, 11, 12, 13, 32)) <> ''",
            name="ck_quartos_numero_preenchido",
        ).ddl_if(dialect="sqlite"),
        CheckConstraint(
            "trim(tipo, char(9, 10, 11, 12, 13, 32)) <> ''",
            name="ck_quartos_tipo_preenchido",
        ).ddl_if(dialect="sqlite"),
        CheckConstraint(
            "preco_diaria BETWEEN 0 AND 99999999.99", name="ck_quartos_preco_diaria"
        ),
        CheckConstraint("max_adultos >= 1", name="ck_quartos_max_adultos"),
        CheckConstraint("max_criancas >= 0", name="ck_quartos_max_criancas"),
    )

    # UUIDv4 segue os demais models e funciona no Python 3.10, cuja biblioteca
    # padrão ainda não oferece o UUIDv7 previsto na modelagem oficial.
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    hotel_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("hoteis.id", ondelete="CASCADE"), nullable=False
    )
    numero: Mapped[str] = mapped_column(String(10), nullable=False)
    tipo: Mapped[str] = mapped_column(String(50), nullable=False)
    preco_diaria: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    max_adultos: Mapped[int] = mapped_column(Integer, nullable=False)
    max_criancas: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )

    hotel: Mapped["Hotel"] = relationship(back_populates="quartos")
