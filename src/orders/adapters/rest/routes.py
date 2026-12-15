"""Adaptador REST: traduz HTTP para os casos de uso e de volta para JSON."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, status

from orders.adapters.rest.schemas import CreateOrderRequest, ErrorResponse, OrderResponse
from orders.application import CreateOrderInput, CreateOrderUseCase, ListOrdersUseCase

router = APIRouter(tags=["orders"])


def get_list_orders(request: Request) -> ListOrdersUseCase:
    use_case: ListOrdersUseCase = request.app.state.list_orders
    return use_case


def get_create_order(request: Request) -> CreateOrderUseCase:
    use_case: CreateOrderUseCase = request.app.state.create_order
    return use_case


@router.post(
    "/order",
    status_code=status.HTTP_201_CREATED,
    response_model=OrderResponse,
    responses={422: {"model": ErrorResponse}, 503: {"model": ErrorResponse}},
)
def create_order(
    body: CreateOrderRequest,
    use_case: Annotated[CreateOrderUseCase, Depends(get_create_order)],
) -> OrderResponse:
    order = use_case.execute(
        CreateOrderInput(customer_name=body.customer_name, price=body.price, tax=body.tax)
    )
    return OrderResponse.from_domain(order)


@router.get(
    "/order",
    response_model=list[OrderResponse],
    responses={503: {"model": ErrorResponse}},
)
def list_orders(
    use_case: Annotated[ListOrdersUseCase, Depends(get_list_orders)],
) -> list[OrderResponse]:
    return [OrderResponse.from_domain(order) for order in use_case.execute()]
