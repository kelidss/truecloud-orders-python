"""Ponta a ponta: aplicação no ar, Postgres real e as três interfaces pela rede.

Faz o mesmo que o avaliador: cria dois pedidos por REST e confere, pelos ids
devolvidos, que cada um aparece uma única vez e com os mesmos valores no REST,
no GraphQL e no gRPC.

Fica fora do ``pytest`` normal (marcador ``e2e``). Para rodar com a stack no ar:
``docker compose run --rm e2e``.
"""

import json
import os
import urllib.request
from datetime import datetime
from typing import Any
from uuid import uuid4

import grpc
import pytest
from google.protobuf.json_format import MessageToDict

from orders.adapters.grpc.proto import orders_pb2, orders_pb2_grpc

pytestmark = pytest.mark.e2e

HTTP_URL = os.getenv("E2E_HTTP_URL", "http://localhost:8000")
GRPC_TARGET = os.getenv("E2E_GRPC_TARGET", "localhost:50051")
FIELDS = ("id", "customerName", "price", "tax", "finalPrice", "createdAt")


def _http(method: str, path: str, body: dict[str, Any] | None = None) -> tuple[int, Any]:
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(
        f"{HTTP_URL}{path}",
        data=data,
        method=method,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=10) as response:
        return response.status, json.loads(response.read())


def _rest_orders() -> list[dict[str, Any]]:
    status, body = _http("GET", "/order")
    assert status == 200
    return list(body)


def _graphql_orders() -> list[dict[str, Any]]:
    query = "query ListOrders { listOrders { " + " ".join(FIELDS) + " } }"
    status, body = _http("POST", "/graphql", {"operationName": "ListOrders", "query": query})
    assert status == 200
    assert "errors" not in body, body
    return list(body["data"]["listOrders"])


def _grpc_orders() -> list[dict[str, Any]]:
    with grpc.insecure_channel(GRPC_TARGET) as channel:
        response = orders_pb2_grpc.OrderServiceStub(channel).ListOrders(
            orders_pb2.ListOrdersRequest(), timeout=10
        )
    # Mesmo mapeamento JSON que o grpcurl usa (customer_name -> customerName).
    return [MessageToDict(order) for order in response.orders]


def test_orders_created_by_rest_match_in_all_three_interfaces() -> None:
    run = uuid4().hex[:8]  # nomes únicos: o banco pode ter pedidos de outras execuções
    payloads = [
        {"customerName": f"E2E Ana {run}", "price": "100.50", "tax": "10.05"},
        {"customerName": f"E2E Bruno {run}", "price": "250.00", "tax": "25.00"},
    ]

    created = []
    for payload in payloads:
        status, order = _http("POST", "/order", payload)
        assert status == 201
        created.append(order)
    assert created[0]["id"] != created[1]["id"]

    listings = {
        "REST": _rest_orders(),
        "GraphQL": _graphql_orders(),
        "gRPC": _grpc_orders(),
    }

    for interface, orders in listings.items():
        for expected in created:
            matches = [order for order in orders if order["id"] == expected["id"]]
            assert len(matches) == 1, f"{interface}: {expected['id']} aparece {len(matches)} vezes"
            got = matches[0]
            for field in ("id", "customerName", "price", "tax", "finalPrice"):
                assert got[field] == expected[field], f"{interface}.{field}"
            # Mesmo instante; o JSON do protobuf pode encurtar a fração (".120Z" = ".120000Z").
            assert datetime.fromisoformat(got["createdAt"]) == datetime.fromisoformat(
                expected["createdAt"]
            ), f"{interface}.createdAt"
