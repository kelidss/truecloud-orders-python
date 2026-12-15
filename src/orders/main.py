"""Raiz de composição: monta as dependências e sobe HTTP (REST + GraphQL) e gRPC.

Este é o único módulo que conhece todas as camadas. Os três adaptadores
recebem a *mesma* instância de ``ListOrdersUseCase``.
"""

import logging
from dataclasses import dataclass

import uvicorn

from orders.adapters.grpc.server import create_grpc_server
from orders.adapters.http_app import create_http_app
from orders.application import CreateOrderUseCase, ListOrdersUseCase
from orders.infrastructure.config import Settings
from orders.infrastructure.db import SqlOrderRepository, build_engine

logger = logging.getLogger("orders")


@dataclass(frozen=True, slots=True)
class Container:
    list_orders: ListOrdersUseCase
    create_order: CreateOrderUseCase


def build_container(settings: Settings) -> Container:
    repository = SqlOrderRepository(build_engine(settings.database_url))
    return Container(
        list_orders=ListOrdersUseCase(reader=repository),
        create_order=CreateOrderUseCase(writer=repository),
    )


def main() -> None:
    settings = Settings.from_env()
    logging.basicConfig(
        level=settings.log_level,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )
    container = build_container(settings)

    grpc_server = create_grpc_server(container.list_orders, settings.grpc_port)
    grpc_server.start()
    logger.info("gRPC listening on 0.0.0.0:%d", settings.grpc_port)

    http_app = create_http_app(container.list_orders, container.create_order)
    try:
        # Bloqueia até receber SIGINT/SIGTERM (ex.: docker compose down).
        uvicorn.run(http_app, host=settings.http_host, port=settings.http_port)
    finally:
        logger.info("stopping gRPC server")
        grpc_server.stop(grace=5).wait()


if __name__ == "__main__":
    main()
