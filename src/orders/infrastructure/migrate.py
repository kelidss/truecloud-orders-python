"""Aplica as migrações pendentes; sai com código 1 se alguma falhar.

Uso: ``python -m orders.infrastructure.migrate``

``alembic upgrade head`` é idempotente: com o banco já migrado nada é
executado e nenhum dado é apagado.
"""

import logging
import os
import sys

from alembic import command
from alembic.config import Config

logger = logging.getLogger("orders.migrate")


def run_migrations(config_path: str) -> None:
    config = Config(config_path)
    # Mantém o logging configurado aqui: o fileConfig do alembic.ini desativaria
    # os loggers existentes e o erro de migração sumiria do log.
    config.attributes["configure_logger"] = False
    command.upgrade(config, "head")


def main() -> int:
    config_path = os.getenv("ALEMBIC_CONFIG", "alembic.ini")
    logger.info("applying pending migrations (config=%s)", config_path)
    try:
        run_migrations(config_path)
    except Exception:
        # Registra o erro com traceback completo e interrompe a inicialização:
        # o Compose só sobe a aplicação se este processo terminar com código 0.
        logger.exception("migration failed; the application will not start")
        return 1
    logger.info("database is up to date")
    return 0


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s [%(name)s] %(message)s"
    )
    sys.exit(main())
