"""Aplicação HTTP: REST em ``/order`` e GraphQL em ``/graphql`` no mesmo servidor."""

from typing import Any

from fastapi import FastAPI, Request
from strawberry.fastapi import GraphQLRouter

from orders.adapters.graphql.schema import schema
from orders.adapters.rest.errors import register_error_handlers
from orders.adapters.rest.routes import router as rest_router
from orders.application import CreateOrderUseCase, ListOrdersUseCase


async def _graphql_context(request: Request) -> dict[str, Any]:
    return {"list_orders": request.app.state.list_orders}


def create_http_app(list_orders: ListOrdersUseCase, create_order: CreateOrderUseCase) -> FastAPI:
    app = FastAPI(
        title="TrueCloud Orders",
        version="1.0.0",
        description="REST de pedidos. GraphQL em /graphql e gRPC na porta 50051.",
    )
    app.state.list_orders = list_orders
    app.state.create_order = create_order

    register_error_handlers(app)
    app.include_router(rest_router)
    app.include_router(GraphQLRouter(schema, context_getter=_graphql_context), prefix="/graphql")

    @app.get("/health", include_in_schema=False)
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app
