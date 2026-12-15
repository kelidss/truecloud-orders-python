"""Os três adaptadores sobre o mesmo caso de uso, sem banco e sem subir servidores.

REST usa o TestClient do FastAPI (em memória), GraphQL executa o schema direto
e gRPC chama o servicer com um contexto falso.
"""

from datetime import UTC, datetime
from typing import Any, NoReturn

import grpc
import pytest
from fastapi.testclient import TestClient

from orders.adapters.graphql.schema import schema
from orders.adapters.grpc.proto import orders_pb2
from orders.adapters.grpc.servicer import OrderServiceServicer
from orders.adapters.http_app import create_http_app
from orders.application import CreateOrderUseCase, ListOrdersUseCase
from tests.fakes import FailingOrderReader, InMemoryOrderRepository

LIST_ORDERS_QUERY = """
query ListOrders {
  listOrders { id customerName price tax finalPrice createdAt }
}
"""


class _AbortedError(Exception):
    def __init__(self, code: grpc.StatusCode, details: str) -> None:
        super().__init__(details)
        self.code = code


class FakeServicerContext:
    def abort(self, code: grpc.StatusCode, details: str) -> NoReturn:
        raise _AbortedError(code, details)


@pytest.fixture
def repository() -> InMemoryOrderRepository:
    return InMemoryOrderRepository()


@pytest.fixture
def list_orders(repository: InMemoryOrderRepository) -> ListOrdersUseCase:
    """Uma única instância, compartilhada pelos três adaptadores (como em main.py)."""
    return ListOrdersUseCase(reader=repository)


@pytest.fixture
def client(repository: InMemoryOrderRepository, list_orders: ListOrdersUseCase) -> TestClient:
    return TestClient(create_http_app(list_orders, CreateOrderUseCase(writer=repository)))


def _graphql(list_orders: ListOrdersUseCase) -> Any:
    return schema.execute_sync(LIST_ORDERS_QUERY, context_value={"list_orders": list_orders})


def _grpc(list_orders: ListOrdersUseCase) -> orders_pb2.ListOrdersResponse:
    servicer = OrderServiceServicer(list_orders)
    return servicer.ListOrders(orders_pb2.ListOrdersRequest(), FakeServicerContext())  # type: ignore[arg-type]


def test_all_interfaces_return_empty_list_without_orders(
    client: TestClient, list_orders: ListOrdersUseCase
) -> None:
    rest = client.get("/order")
    graphql = _graphql(list_orders)

    assert rest.status_code == 200
    assert rest.json() == []
    assert graphql.errors is None
    assert graphql.data == {"listOrders": []}
    assert list(_grpc(list_orders).orders) == []


def test_order_created_by_rest_is_visible_and_equivalent_in_all_interfaces(
    client: TestClient, list_orders: ListOrdersUseCase
) -> None:
    created = [
        client.post("/order", json={"customerName": "Ana Souza", "price": "100.50", "tax": 10.05}),
        client.post("/order", json={"customerName": "Bruno Lima", "price": 250, "tax": "0"}),
    ]
    assert [response.status_code for response in created] == [201, 201]
    expected = {order["id"]: order for order in (response.json() for response in created)}
    assert len(expected) == 2

    rest = {order["id"]: order for order in client.get("/order").json()}
    graphql = {order["id"]: order for order in _graphql(list_orders).data["listOrders"]}
    grpc_orders = {order.id: order for order in _grpc(list_orders).orders}

    assert rest.keys() == graphql.keys() == grpc_orders.keys() == expected.keys()
    for order_id, order in expected.items():
        assert rest[order_id] == order
        assert graphql[order_id] == order
        message = grpc_orders[order_id]
        assert message.customer_name == order["customerName"]
        assert message.price == order["price"]
        assert message.tax == order["tax"]
        assert message.final_price == order["finalPrice"]
        # Mesmo instante; o JSON do protobuf pode encurtar a fração (".120Z" = ".120000Z").
        assert message.created_at.ToDatetime(tzinfo=UTC) == datetime.fromisoformat(
            order["createdAt"]
        )

    ana = next(o for o in expected.values() if o["customerName"] == "Ana Souza")
    assert (ana["price"], ana["tax"], ana["finalPrice"]) == ("100.50", "10.05", "110.55")


@pytest.mark.parametrize("price", ["-1", "99999999999.00", "1e30"])
def test_rest_rejects_invalid_order_with_422(client: TestClient, price: str) -> None:
    response = client.post("/order", json={"customerName": "Ana", "price": price, "tax": "0"})

    assert response.status_code == 422
    assert client.get("/order").json() == []


def test_read_failure_is_translated_by_each_interface() -> None:
    failing = ListOrdersUseCase(reader=FailingOrderReader())
    client = TestClient(
        create_http_app(failing, CreateOrderUseCase(writer=InMemoryOrderRepository()))
    )

    assert client.get("/order").status_code == 503

    graphql = _graphql(failing)
    assert graphql.data is None
    assert graphql.errors is not None
    assert graphql.errors[0].extensions == {"code": "ORDERS_UNAVAILABLE"}

    with pytest.raises(_AbortedError) as aborted:
        _grpc(failing)
    assert aborted.value.code == grpc.StatusCode.UNAVAILABLE
