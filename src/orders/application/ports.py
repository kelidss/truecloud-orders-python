"""Contratos que a aplicação espera da infraestrutura.

São ``Protocol``: qualquer objeto com os métodos certos serve (tipagem
estrutural), então os casos de uso não importam nada de banco de dados.
"""

from collections.abc import Sequence
from typing import Protocol

from orders.domain import Order


class OrderReader(Protocol):
    """Consulta pedidos.

    Deve devolver uma sequência vazia quando não houver pedidos e lançar
    ``OrderReadError`` (encadeando a causa) quando a leitura falhar.
    """

    def list_orders(self) -> Sequence[Order]: ...


class OrderWriter(Protocol):
    """Persiste pedidos. Lança ``OrderWriteError`` (encadeando a causa) em falhas."""

    def add(self, order: Order) -> None: ...
