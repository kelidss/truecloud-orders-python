from concurrent import futures

import grpc
from grpc_reflection.v1alpha import reflection

from orders.adapters.grpc.proto import orders_pb2, orders_pb2_grpc
from orders.adapters.grpc.servicer import OrderServiceServicer
from orders.application import ListOrdersUseCase


def create_grpc_server(list_orders: ListOrdersUseCase, port: int) -> grpc.Server:
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    orders_pb2_grpc.add_OrderServiceServicer_to_server(OrderServiceServicer(list_orders), server)
    # Reflection permite usar grpcurl/Postman sem ter o .proto em mãos.
    service_names = (
        orders_pb2.DESCRIPTOR.services_by_name["OrderService"].full_name,
        reflection.SERVICE_NAME,
    )
    reflection.enable_server_reflection(service_names, server)
    server.add_insecure_port(f"[::]:{port}")
    return server
