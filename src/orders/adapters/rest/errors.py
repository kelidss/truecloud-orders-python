"""Tradução dos erros do núcleo para respostas HTTP."""

import logging

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from orders.domain import InvalidOrderError, OrderReadError, OrderWriteError

logger = logging.getLogger(__name__)


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(InvalidOrderError)
    async def invalid_order(_: Request, exc: InvalidOrderError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, content={"detail": str(exc)}
        )

    @app.exception_handler(OrderReadError)
    async def read_failure(request: Request, exc: OrderReadError) -> JSONResponse:
        # logger.exception inclui a cadeia de causas (__cause__) no log.
        logger.error("%s %s failed", request.method, request.url.path, exc_info=exc)
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"detail": "orders are temporarily unavailable"},
        )

    @app.exception_handler(OrderWriteError)
    async def write_failure(request: Request, exc: OrderWriteError) -> JSONResponse:
        logger.error("%s %s failed", request.method, request.url.path, exc_info=exc)
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"detail": "the order could not be saved, try again later"},
        )
