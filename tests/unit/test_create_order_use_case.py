from decimal import Decimal

import pytest

from orders.application import CreateOrderInput, CreateOrderUseCase, ListOrdersUseCase
from orders.domain import InvalidOrderError
from tests.fakes import InMemoryOrderRepository


def test_created_order_is_immediately_listed() -> None:
    repository = InMemoryOrderRepository()
    create = CreateOrderUseCase(writer=repository)
    list_orders = ListOrdersUseCase(reader=repository)

    order = create.execute(CreateOrderInput("Ana Souza", Decimal("100.50"), Decimal("10.05")))

    assert list_orders.execute() == [order]
    assert order.final_price == Decimal("110.55")


def test_invalid_order_is_not_saved() -> None:
    repository = InMemoryOrderRepository()
    create = CreateOrderUseCase(writer=repository)

    with pytest.raises(InvalidOrderError):
        create.execute(CreateOrderInput("Ana", Decimal("0"), Decimal("1")))

    assert repository.list_orders() == []
