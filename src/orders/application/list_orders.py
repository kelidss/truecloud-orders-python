"""Caso de uso único de listagem, compartilhado por REST, gRPC e GraphQL."""

from orders.application.ports import OrderReader
from orders.domain import Order


class ListOrdersUseCase:
    """Lista os pedidos.

    É o único lugar onde mora a regra de listagem: se ela mudar (filtro,
    ordenação, campo calculado), muda aqui e as três interfaces acompanham.

    Erros de leitura (``OrderReadError``) não são engolidos: sobem com a causa
    original para que cada adaptador os traduza para o seu protocolo.
    """

    def __init__(self, reader: OrderReader) -> None:
        self._reader = reader

    def execute(self) -> list[Order]:
        return list(self._reader.list_orders())
