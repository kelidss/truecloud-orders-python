"""Repositório SQL: implementa as portas ``OrderReader`` e ``OrderWriter``."""

from datetime import UTC
from typing import Any

import sqlalchemy as sa
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from orders.domain import Order, OrderReadError, OrderWriteError
from orders.infrastructure.db.tables import orders_table


class SqlOrderRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def list_orders(self) -> list[Order]:
        query = sa.select(orders_table).order_by(orders_table.c.created_at, orders_table.c.id)
        try:
            with self._engine.connect() as conn:
                rows = conn.execute(query).mappings().all()
        except SQLAlchemyError as exc:
            # Encadeia a causa: quem tratar o erro ainda vê o motivo real.
            raise OrderReadError("could not read orders from the database") from exc
        return [_to_order(row) for row in rows]

    def add(self, order: Order) -> None:
        statement = sa.insert(orders_table).values(
            id=order.id,
            customer_name=order.customer_name,
            price=order.price,
            tax=order.tax,
            created_at=order.created_at,
        )
        try:
            with self._engine.begin() as conn:
                conn.execute(statement)
        except SQLAlchemyError as exc:
            raise OrderWriteError("could not save the order") from exc


def _to_order(row: Any) -> Order:
    created_at = row["created_at"]
    if created_at.tzinfo is None:  # alguns bancos (ex.: SQLite) não guardam fuso
        created_at = created_at.replace(tzinfo=UTC)
    return Order(
        id=row["id"],
        customer_name=row["customer_name"],
        price=row["price"],
        tax=row["tax"],
        created_at=created_at.astimezone(UTC),
    )
