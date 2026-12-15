"""Testes do ListOrdersUseCase: sem servidor e sem banco real."""

import pytest

from orders.application import ListOrdersUseCase
from orders.domain import OrderReadError
from tests.fakes import FailingOrderReader, InMemoryOrderRepository, make_order


def test_returns_empty_list_when_there_are_no_orders() -> None:
    use_case = ListOrdersUseCase(reader=InMemoryOrderRepository())

    result = use_case.execute()

    assert result == []


def test_returns_two_distinct_orders_once_each() -> None:
    first = make_order("Ana Souza", "100.50", "10.05")
    second = make_order("Bruno Lima", "250.00", "25.00")
    use_case = ListOrdersUseCase(reader=InMemoryOrderRepository([first, second]))

    result = use_case.execute()

    assert len(result) == 2
    assert {order.id for order in result} == {first.id, second.id}
    assert sorted(result, key=lambda o: o.customer_name) == [first, second]


def test_read_failure_is_raised_with_its_original_cause() -> None:
    cause = ConnectionRefusedError("database refused the connection")
    use_case = ListOrdersUseCase(reader=FailingOrderReader(cause))

    with pytest.raises(OrderReadError) as exc_info:
        use_case.execute()

    assert exc_info.value.__cause__ is cause


def test_read_failure_is_not_confused_with_an_empty_result() -> None:
    """Banco vazio devolve []; banco inacessível lança erro. Nunca o contrário."""
    empty = ListOrdersUseCase(reader=InMemoryOrderRepository())
    failing = ListOrdersUseCase(reader=FailingOrderReader())

    assert empty.execute() == []
    with pytest.raises(OrderReadError):
        failing.execute()
