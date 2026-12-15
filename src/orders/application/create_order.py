"""Caso de uso de criação de pedidos (exposto apenas por REST)."""

from dataclasses import dataclass
from decimal import Decimal

from orders.application.ports import OrderWriter
from orders.domain import Order


@dataclass(frozen=True, slots=True)
class CreateOrderInput:
    customer_name: str
    price: Decimal
    tax: Decimal


class CreateOrderUseCase:
    def __init__(self, writer: OrderWriter) -> None:
        self._writer = writer

    def execute(self, data: CreateOrderInput) -> Order:
        order = Order.create(customer_name=data.customer_name, price=data.price, tax=data.tax)
        self._writer.add(order)
        return order
