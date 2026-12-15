"""Entidade Order: o coração do domínio, sem dependência de banco ou transporte."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from uuid import UUID, uuid4

from orders.domain.errors import InvalidOrderError

CENTS = Decimal("0.01")
MAX_CUSTOMER_NAME_LENGTH = 120
# Maior valor que cabe em NUMERIC(12,2): 10 dígitos inteiros e 2 decimais.
MAX_AMOUNT = Decimal("9999999999.99")


@dataclass(frozen=True, slots=True)
class Order:
    """Pedido.

    Campos:
        id: identificador único (UUID v4), gerado na criação.
        customer_name: nome do cliente (1 a 120 caracteres).
        price: valor do pedido, decimal com 2 casas, maior que zero.
        tax: imposto, decimal com 2 casas, maior ou igual a zero.
        (price e tax vão até 9.999.999.999,99.)
        created_at: instante de criação em UTC.
        final_price: derivado, price + tax (não é armazenado).
    """

    id: UUID
    customer_name: str
    price: Decimal
    tax: Decimal
    created_at: datetime

    @property
    def final_price(self) -> Decimal:
        return self.price + self.tax

    @classmethod
    def create(
        cls,
        customer_name: str,
        price: Decimal | int | str,
        tax: Decimal | int | str,
        *,
        now: datetime | None = None,
    ) -> Order:
        """Cria um pedido novo aplicando as invariantes do domínio."""
        name = customer_name.strip()
        if not name:
            raise InvalidOrderError("customer_name must not be empty")
        if len(name) > MAX_CUSTOMER_NAME_LENGTH:
            raise InvalidOrderError(
                f"customer_name must have at most {MAX_CUSTOMER_NAME_LENGTH} characters"
            )

        price_value = _to_money("price", price)
        tax_value = _to_money("tax", tax)
        if price_value <= 0:
            raise InvalidOrderError("price must be greater than zero")
        if tax_value < 0:
            raise InvalidOrderError("tax must be greater than or equal to zero")

        return cls(
            id=uuid4(),
            customer_name=name,
            price=price_value,
            tax=tax_value,
            created_at=now or datetime.now(UTC),
        )


def _to_money(field: str, value: Decimal | int | str) -> Decimal:
    try:
        amount = Decimal(value)
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise InvalidOrderError(f"{field} must be a decimal number") from exc
    if not amount.is_finite():
        raise InvalidOrderError(f"{field} must be a finite number")
    # Antes do quantize: um valor enorme (ex.: 1e30) estouraria a precisão do Decimal.
    if abs(amount) > MAX_AMOUNT:
        raise InvalidOrderError(f"{field} must be at most {MAX_AMOUNT}")
    if amount != amount.quantize(CENTS):
        raise InvalidOrderError(f"{field} must have at most 2 decimal places")
    return amount.quantize(CENTS)
