"""Cliente gRPC mínimo para conferir a listagem sem instalar nada.

Uso (com a aplicação no ar): ``docker compose exec app python -m orders.adapters.grpc.client``
Imprime a resposta de ``ListOrders`` em JSON (mapeamento JSON padrão do protobuf).
"""

import argparse

import grpc
from google.protobuf.json_format import MessageToJson

from orders.adapters.grpc.proto import orders_pb2, orders_pb2_grpc


def main() -> None:
    parser = argparse.ArgumentParser(description="Chama orders.v1.OrderService/ListOrders")
    parser.add_argument("--target", default="localhost:50051", help="host:porta do servidor gRPC")
    args = parser.parse_args()

    with grpc.insecure_channel(args.target) as channel:
        stub = orders_pb2_grpc.OrderServiceStub(channel)
        response = stub.ListOrders(orders_pb2.ListOrdersRequest(), timeout=5)
    print(MessageToJson(response, always_print_fields_with_no_presence=True))


if __name__ == "__main__":
    main()
