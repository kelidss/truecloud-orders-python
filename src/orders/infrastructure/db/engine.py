from sqlalchemy import create_engine
from sqlalchemy.engine import Engine


def build_engine(database_url: str) -> Engine:
    # pool_pre_ping descarta conexões mortas (ex.: banco reiniciado) antes de usá-las.
    return create_engine(database_url, pool_pre_ping=True)
