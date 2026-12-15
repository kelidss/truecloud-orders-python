"""Adaptador GraphQL: expõe ``Query.listOrders`` sobre o mesmo caso de uso."""

import logging
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

import strawberry
from graphql import GraphQLError
from strawberry.schema.config import StrawberryConfig

from orders.application import ListOrdersUseCase
from orders.domain import Order, OrderReadError

logger = logging.getLogger(__name__)


@strawberry.type(name="Order", description="Pedido. Valores monetários são decimais em texto.")
class OrderType:
    id: strawberry.ID
    customer_name: str
    price: Decimal
    tax: Decimal
    final_price: Decimal
    created_at: datetime

    @classmethod
    def from_domain(cls, order: Order) -> OrderType:
        return cls(
            id=strawberry.ID(str(order.id)),
            customer_name=order.customer_name,
            price=order.price,
            tax=order.tax,
            final_price=order.final_price,
            created_at=order.created_at,
        )


@strawberry.type
class Query:
    @strawberry.field(description="Lista todos os pedidos (lista vazia se não houver nenhum).")
    def list_orders(self, info: strawberry.Info[dict[str, Any], None]) -> list[OrderType]:
        use_case: ListOrdersUseCase = info.context["list_orders"]
        try:
            orders = use_case.execute()
        except OrderReadError as exc:
            logger.error("GraphQL listOrders failed", exc_info=exc)
            raise GraphQLError(
                "orders are temporarily unavailable",
                extensions={"code": "ORDERS_UNAVAILABLE"},
            ) from exc
        return [OrderType.from_domain(order) for order in orders]


def _serialize_datetime(value: datetime) -> str:
    # Mesmo formato do REST e do JSON do gRPC: ISO 8601 em UTC com sufixo "Z".
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


schema = strawberry.Schema(
    query=Query,
    config=StrawberryConfig(
        scalar_map={
            datetime: strawberry.scalar(
                name="DateTime",
                description="Data e hora ISO 8601 em UTC (ex.: 2026-12-15T13:45:10.123456Z).",
                serialize=_serialize_datetime,
                parse_value=datetime.fromisoformat,
            )
        }
    ),
)
