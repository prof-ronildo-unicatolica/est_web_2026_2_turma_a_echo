"""Cria a tabela de quartos.

Revision ID: cae9f513d2a4
Revises: b1170b2033c8
"""

import sqlalchemy as sa

from alembic import op

revision: str = "cae9f513d2a4"
down_revision: str = "b1170b2033c8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "quartos",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("hotel_id", sa.Uuid(), nullable=False),
        sa.Column("numero", sa.String(10), nullable=False),
        sa.Column("tipo", sa.String(50), nullable=False),
        sa.Column("preco_diaria", sa.Numeric(10, 2), nullable=False),
        sa.Column("max_adultos", sa.Integer(), nullable=False),
        sa.Column(
            "max_criancas", sa.Integer(), server_default=sa.text("0"), nullable=False
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["hotel_id"], ["hoteis.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("hotel_id", "numero", name="uq_quartos_hotel_id_numero"),
        sa.CheckConstraint(
            "numero ~ '[^[:space:]]'", name="ck_quartos_numero_preenchido"
        ),
        sa.CheckConstraint("tipo ~ '[^[:space:]]'", name="ck_quartos_tipo_preenchido"),
        sa.CheckConstraint(
            "preco_diaria BETWEEN 0 AND 99999999.99", name="ck_quartos_preco_diaria"
        ),
        sa.CheckConstraint("max_adultos >= 1", name="ck_quartos_max_adultos"),
        sa.CheckConstraint("max_criancas >= 0", name="ck_quartos_max_criancas"),
    )


def downgrade() -> None:
    op.drop_table("quartos")
