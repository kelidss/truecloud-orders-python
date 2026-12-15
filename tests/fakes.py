"""Dublês das portas: substituem o banco sem servidor nem conexão real."""

from datetime import UTC, datetime
from decimal import Decimal

from orders.domain import Order, OrderReadError


class InMemoryOrderRepository:
    """Implementa ``OrderReader`` e ``OrderWriter`` guardando pedidos em memória."""

    def __init__(self, orders: list[Order] | None = None) -> None:
        self._orders: dict[str, Order] = {str(order.id): order for order in orders or []}

    def list_orders(self) -> list[Order]:
        return list(self._orders.values())

    def add(self, order: Order) -> None:
        self._orders[str(order.id)] = order


class FailingOrderReader:
    """Simula o banco fora do ar: a leitura falha com a causa encadeada."""

    def __init__(self, cause: Exception | None = None) -> None:
        self.cause = cause or ConnectionRefusedError("database refused the connection")

    def list_orders(self) -> list[Order]:
        raise OrderReadError("could not read orders from the database") from self.cause


def make_order(customer_name: str, price: str, tax: str) -> Order:
    return Order.create(
        customer_name=customer_name,
        price=Decimal(price),
        tax=Decimal(tax),
        now=datetime(2026, 12, 15, 12, 0, tzinfo=UTC),
    )
