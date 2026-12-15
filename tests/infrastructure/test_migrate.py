"""Executor de migrações: falha registra o erro e devolve código 1; sucesso devolve 0."""

import logging
from pathlib import Path

import pytest
from sqlalchemy import create_engine, inspect

from orders.infrastructure import migrate

ALEMBIC_INI = str(Path(__file__).resolve().parents[2] / "alembic.ini")


def test_applies_migrations_and_is_idempotent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    database_url = f"sqlite+pysqlite:///{tmp_path / 'orders.db'}"
    monkeypatch.setenv("DATABASE_URL", database_url)
    monkeypatch.setenv("ALEMBIC_CONFIG", ALEMBIC_INI)

    assert migrate.main() == 0
    assert migrate.main() == 0  # banco já migrado: nada a fazer, sem erro

    assert "orders" in inspect(create_engine(database_url)).get_table_names()


def test_failure_is_logged_and_returns_exit_code_1(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    def broken(_: str) -> None:
        raise RuntimeError("boom")

    monkeypatch.setattr(migrate, "run_migrations", broken)

    with caplog.at_level(logging.ERROR, logger="orders.migrate"):
        assert migrate.main() == 1

    assert "migration failed" in caplog.text
    assert "boom" in caplog.text
