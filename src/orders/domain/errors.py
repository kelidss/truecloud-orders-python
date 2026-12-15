"""Erros do domínio e da aplicação.

Ficam no núcleo para que adaptadores e infraestrutura dependam deles,
nunca o contrário.
"""


class OrdersError(Exception):
    """Base para os erros desta aplicação."""


class InvalidOrderError(OrdersError):
    """Os dados recebidos violam uma regra do pedido."""


class OrderReadError(OrdersError):
    """Falha ao acessar os dados para ler pedidos.

    É diferente de "nenhum pedido encontrado": uma consulta sem resultados
    devolve lista vazia; esta exceção indica que a leitura não aconteceu.
    A causa original fica em ``__cause__`` (``raise ... from exc``).
    """


class OrderWriteError(OrdersError):
    """Falha ao persistir um pedido. A causa original fica em ``__cause__``."""
