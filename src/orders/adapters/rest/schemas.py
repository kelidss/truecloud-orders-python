"""Formato JSON da API REST (camelCase, igual ao GraphQL e ao JSON do gRPC)."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

from orders.domain import Order


class _CamelModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, validate_by_name=True)


class CreateOrderRequest(_CamelModel):
    customer_name: str = Field(examples=["Ana Souza"])
    price: Decimal = Field(examples=["100.50"])
    tax: Decimal = Field(examples=["10.05"])


class OrderResponse(_CamelModel):
    id: UUID
    customer_name: str
    price: Decimal = Field(description="Decimal com 2 casas, serializado como texto.")
    tax: Decimal = Field(description="Decimal com 2 casas, serializado como texto.")
    final_price: Decimal = Field(description="price + tax.")
    created_at: datetime = Field(description="Instante de criação (ISO 8601, UTC).")

    @classmethod
    def from_domain(cls, order: Order) -> OrderResponse:
        return cls(
            id=order.id,
            customer_name=order.customer_name,
            price=order.price,
            tax=order.tax,
            final_price=order.final_price,
            created_at=order.created_at,
        )


class ErrorResponse(BaseModel):
    detail: str
