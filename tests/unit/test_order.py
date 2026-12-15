from decimal import Decimal

import pytest

from orders.domain import InvalidOrderError, Order


def test_create_generates_unique_ids_and_normalizes_values() -> None:
    first = Order.create("  Ana Souza ", "100.5", "10")
    second = Order.create("Ana Souza", "100.5", "10")

    assert first.id != second.id
    assert first.customer_name == "Ana Souza"
    assert first.price == Decimal("100.50")
    assert str(first.price) == "100.50"
    assert str(first.final_price) == "110.50"
    assert first.created_at.tzinfo is not None


@pytest.mark.parametrize(
    ("customer_name", "price", "tax"),
    [
        ("", "10", "1"),
        ("   ", "10", "1"),
        ("x" * 121, "10", "1"),
        ("Ana", "0", "1"),
        ("Ana", "-1", "1"),
        ("Ana", "10", "-0.01"),
        ("Ana", "10.001", "1"),
        ("Ana", "abc", "1"),
        ("Ana", "NaN", "1"),
        ("Ana", "Infinity", "1"),
        ("Ana", "10000000000.00", "1"),
        ("Ana", "10", "10000000000.00"),
        ("Ana", "1e30", "1"),
    ],
)
def test_create_rejects_invalid_data(customer_name: str, price: str, tax: str) -> None:
    with pytest.raises(InvalidOrderError):
        Order.create(customer_name, price, tax)


def test_accepts_the_largest_amount_the_database_stores() -> None:
    order = Order.create("Ana", "9999999999.99", "9999999999.99")

    assert str(order.price) == "9999999999.99"
