"""Mapeamento da tabela de pedidos (SQLAlchemy Core).

O esquema real é criado pelas migrações Alembic em ``migrations/``; esta
definição serve às consultas e precisa acompanhar as migrações.
"""

import sqlalchemy as sa

metadata = sa.MetaData()

orders_table = sa.Table(
    "orders",
    metadata,
    sa.Column("id", sa.Uuid(), primary_key=True),
    sa.Column("customer_name", sa.String(120), nullable=False),
    sa.Column("price", sa.Numeric(12, 2), nullable=False),
    sa.Column("tax", sa.Numeric(12, 2), nullable=False),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
)
