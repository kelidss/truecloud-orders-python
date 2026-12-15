"""Adaptador gRPC: traduz ListOrders para o caso de uso e de volta para protobuf."""

import logging

import grpc
from google.protobuf.timestamp_pb2 import Timestamp

from orders.adapters.grpc.proto import orders_pb2, orders_pb2_grpc
from orders.application import ListOrdersUseCase
from orders.domain import Order, OrderReadError

logger = logging.getLogger(__name__)


class OrderServiceServicer(orders_pb2_grpc.OrderServiceServicer):
    def __init__(self, list_orders: ListOrdersUseCase) -> None:
        self._list_orders = list_orders

    def ListOrders(
        self,
        request: orders_pb2.ListOrdersRequest,
        context: grpc.ServicerContext,
    ) -> orders_pb2.ListOrdersResponse:
        try:
            orders = self._list_orders.execute()
        except OrderReadError:
            logger.exception("gRPC ListOrders failed")
            context.abort(grpc.StatusCode.UNAVAILABLE, "orders are temporarily unavailable")
        return orders_pb2.ListOrdersResponse(orders=[to_message(order) for order in orders])


def to_message(order: Order) -> orders_pb2.Order:
    created_at = Timestamp()
    created_at.FromDatetime(order.created_at)
    return orders_pb2.Order(
        id=str(order.id),
        customer_name=order.customer_name,
        price=str(order.price),
        tax=str(order.tax),
        final_price=str(order.final_price),
        created_at=created_at,
    )
