"""Repositório SQL contra SQLite em memória (sem servidor de banco).

Confere o mapeamento linha <-> entidade e, principalmente, que uma falha do
driver vira ``OrderReadError`` preservando a exceção original em ``__cause__``.
"""

import warnings
from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.pool import StaticPool

from orders.domain import OrderReadError
from orders.infrastructure.db import SqlOrderRepository, metadata
from tests.fakes import make_order


@pytest.fixture
def engine() -> Iterator[Engine]:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    yield engine
    engine.dispose()


@pytest.fixture(autouse=True)
def _ignore_sqlite_decimal_warning() -> Iterator[None]:
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message=".*Decimal objects natively.*")
        yield


def test_saves_and_reads_orders(engine: Engine) -> None:
    metadata.create_all(engine)
    repository = SqlOrderRepository(engine)
    first = make_order("Ana Souza", "100.50", "10.05")
    second = make_order("Bruno Lima", "250.00", "0.00")

    assert repository.list_orders() == []
    repository.add(first)
    repository.add(second)

    assert sorted(repository.list_orders(), key=lambda o: o.customer_name) == [first, second]


def test_driver_failure_becomes_read_error_with_original_cause(engine: Engine) -> None:
    repository = SqlOrderRepository(engine)  # tabela inexistente: o driver falha

    with pytest.raises(OrderReadError) as exc_info:
        repository.list_orders()

    assert isinstance(exc_info.value.__cause__, OperationalError)
    assert "no such table" in str(exc_info.value.__cause__)
