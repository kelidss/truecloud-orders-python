# TrueCloud Orders — listagem de pedidos em REST, gRPC e GraphQL

Aplicação Python que expõe pedidos por **três interfaces ao mesmo tempo**. Um pedido criado por
REST aparece imediatamente no gRPC e no GraphQL, porque as três chegam ao **mesmo
`ListOrdersUseCase`**, que lê do mesmo banco PostgreSQL.

| Interface | Operação | Endereço |
|-----------|----------|----------|
| REST | `POST /order`, `GET /order` | `http://localhost:8000/order` |
| GraphQL | `Query.listOrders` (operação de exemplo `ListOrders`) | `http://localhost:8000/graphql` (GraphiQL no navegador) |
| gRPC | `orders.v1.OrderService/ListOrders` | `localhost:50051` (sem TLS, com reflection) |

Documentação OpenAPI interativa da parte REST: `http://localhost:8000/docs`.

---

## Como rodar

Pré-requisito: Docker com Compose v2. Não é preciso instalar Python nem configurar variáveis.

```bash
docker compose up
```

O que acontece, em ordem:

1. **`db`** — PostgreSQL 17 sobe com um volume nomeado (`pgdata`). O healthcheck usa
   `pg_isready` via TCP, então só fica saudável quando o servidor definitivo aceita conexões.
2. **`migrate`** — espera o `db` ficar saudável e roda `alembic upgrade head`. Se uma migração
   falhar, o erro é registrado com traceback e o processo sai com código 1; como o `app` depende
   de `service_completed_successfully`, a aplicação **não inicia**.
3. **`app`** — sobe o servidor HTTP (REST + GraphQL, porta 8000) e o gRPC (porta 50051) no mesmo
   processo, compartilhando as mesmas instâncias dos casos de uso.

Rodar de novo com o banco já migrado é seguro: o Alembic não reaplica migrações e o volume mantém
os pedidos. Para zerar os dados de propósito: `docker compose down -v`.

Variáveis aceitas (todas com padrão): `DATABASE_URL`, `HTTP_PORT` (8000), `GRPC_PORT` (50051),
`LOG_LEVEL` (INFO).

Se a porta 8000 ou 50051 já estiver ocupada na sua máquina, troque só a porta publicada no host:
`HTTP_HOST_PORT=8080 GRPC_HOST_PORT=50052 docker compose up` (no PowerShell:
`$env:HTTP_HOST_PORT=8080; docker compose up`).

---

## Campos do pedido

| Campo (REST/GraphQL) | Campo no `.proto` | Tipo | Regras |
|---|---|---|---|
| `id` | `id` | UUID v4 em texto (GraphQL: `ID!`) | Gerado na criação; é o mesmo nas três interfaces |
| `customerName` | `customer_name` | texto | Obrigatório, 1 a 120 caracteres (espaços nas pontas são removidos) |
| `price` | `price` | decimal em texto, 2 casas (ex.: `"100.50"`) | Maior que zero, até 9999999999.99, no máximo 2 casas decimais |
| `tax` | `tax` | decimal em texto, 2 casas | Maior ou igual a zero, até 9999999999.99, no máximo 2 casas decimais |
| `finalPrice` | `final_price` | decimal em texto, 2 casas | Calculado: `price + tax` (não é armazenado) |
| `createdAt` | `created_at` | data/hora UTC — REST/GraphQL: ISO 8601; gRPC: `google.protobuf.Timestamp` | Definido na criação |

Por que valores monetários como texto? Para não perder precisão com ponto flutuante: `Decimal` no
Python, `NUMERIC(12,2)` no Postgres e string nos três protocolos. Na entrada, o REST aceita
`price`/`tax` como número ou texto.

No GraphQL os valores decimais usam o escalar `Decimal` e a data o escalar `DateTime` do Strawberry.
No JSON do gRPC (ex.: `grpcurl`), o protobuf converte `customer_name` para `customerName`, então os
nomes coincidem nas três interfaces.

---

## Exemplos executáveis

### REST

O arquivo [`api.http`](api.http) tem as requisições prontas para criar dois pedidos distintos e
listar (extensão REST Client do VS Code, HTTP Client do JetBrains ou `httpyac`). Com curl:

```bash
curl -i -X POST http://localhost:8000/order -H "Content-Type: application/json" \
  -d '{"customerName": "Ana Souza", "price": "100.50", "tax": "10.05"}'

curl -i http://localhost:8000/order
```

Resposta do `POST` (HTTP 201):

```json
{
  "id": "6f1c3c8e-5b7a-4f0e-9a51-2a8d6b0c9e11",
  "customerName": "Ana Souza",
  "price": "100.50",
  "tax": "10.05",
  "finalPrice": "110.55",
  "createdAt": "2026-12-15T13:45:10.123456Z"
}
```

### GraphQL

Abra `http://localhost:8000/graphql` no navegador (GraphiQL) e execute:

```graphql
query ListOrders {
  listOrders {
    id
    customerName
    price
    tax
    finalPrice
    createdAt
  }
}
```

Ou por linha de comando:

```bash
curl -s http://localhost:8000/graphql -H "Content-Type: application/json" \
  -d '{"operationName":"ListOrders","query":"query ListOrders { listOrders { id customerName price tax finalPrice createdAt } }"}'
```

Também funciona em Postman/Insomnia (requisição GraphQL para a mesma URL). Exemplo no fim do
`api.http`.

### gRPC

Contrato: [`src/orders/adapters/grpc/proto/orders.proto`](src/orders/adapters/grpc/proto/orders.proto).
O servidor tem **reflection** ligada, então os clientes descobrem o serviço sem o arquivo `.proto`.

Sem instalar nada (cliente Python que já está na imagem):

```bash
docker compose exec app python -m orders.adapters.grpc.client
```

Com [grpcurl](https://github.com/fullstorydev/grpcurl) instalado:

```bash
grpcurl -plaintext localhost:50051 list
grpcurl -plaintext localhost:50051 orders.v1.OrderService/ListOrders
```

Com grpcurl via Docker (na rede do Compose):

```bash
docker run --rm --network truecloud-orders_default fullstorydev/grpcurl \
  -plaintext app:50051 orders.v1.OrderService/ListOrders
```

Também funciona no Postman (New → gRPC → `localhost:50051` → "Use server reflection").

Resposta (com os dois pedidos do `api.http`):

```json
{
  "orders": [
    {
      "id": "6f1c3c8e-5b7a-4f0e-9a51-2a8d6b0c9e11",
      "customerName": "Ana Souza",
      "price": "100.50",
      "tax": "10.05",
      "finalPrice": "110.55",
      "createdAt": "2026-12-15T13:45:10.123456Z"
    }
  ]
}
```

Com o banco vazio as três interfaces devolvem lista vazia: `[]` no REST,
`{"data": {"listOrders": []}}` no GraphQL e `{"orders": []}` no gRPC.

---

## Arquitetura

**Python 3.14** · FastAPI (REST) · Strawberry (GraphQL) · grpcio (gRPC) · SQLAlchemy 2 Core +
psycopg 3 · Alembic (migrações) · PostgreSQL 17 · pytest.

Clean Architecture com dependências apontando sempre para dentro:

```
src/orders/
├── domain/                 # Entidade Order e erros. Sem dependências externas.
│   ├── order.py
│   └── errors.py           # InvalidOrderError, OrderReadError, OrderWriteError
├── application/            # Casos de uso e portas (contratos)
│   ├── ports.py            # OrderReader / OrderWriter (typing.Protocol)
│   ├── list_orders.py      # ListOrdersUseCase — o único lugar da regra de listagem
│   └── create_order.py     # CreateOrderUseCase
├── adapters/               # Entrada: traduzem protocolo <-> caso de uso
│   ├── rest/               # FastAPI: rotas, schemas (Pydantic), mapeamento de erros
│   ├── graphql/            # Strawberry: Query.listOrders
│   ├── grpc/               # .proto, servicer, servidor e cliente de exemplo
│   └── http_app.py         # Monta REST + GraphQL no mesmo app HTTP
├── infrastructure/         # Saída: detalhes técnicos
│   ├── db/                 # Engine, tabela e SqlOrderRepository (implementa as portas)
│   ├── config.py           # Settings a partir de variáveis de ambiente
│   └── migrate.py          # Executor de migrações usado pelo Compose
└── main.py                 # Raiz de composição: injeta o repositório nos casos de uso
migrations/                 # Alembic (versions/0001_create_orders_table.py)
tests/                      # unit/, adapters/, infrastructure/ sem servidor nem Postgres; e2e/ contra a stack no ar
```

### Decisões

- **Um único `ListOrdersUseCase`.** `main.py` cria **uma** instância e entrega a mesma para REST,
  GraphQL e gRPC. Mudar a regra de listagem (filtro, ordenação, campo novo) é mudar um arquivo.
- **Contrato pequeno via `Protocol`.** O caso de uso depende de `OrderReader`, que tem um único
  método `list_orders()`. Ele não importa SQLAlchemy, FastAPI, Strawberry nem gRPC; nos testes
  basta um objeto com esse método.
- **Falha de leitura ≠ lista vazia.** O repositório converte `SQLAlchemyError` em
  `OrderReadError` com `raise ... from exc`, preservando a causa em `__cause__`. O caso de uso não
  engole o erro, e cada adaptador traduz para o seu protocolo: REST `503`, gRPC `UNAVAILABLE`,
  GraphQL erro com `extensions.code = "ORDERS_UNAVAILABLE"`. O log inclui a cadeia de causas.
- **Regras do pedido no domínio.** `Order.create` valida nome e valores e calcula `finalPrice`; o
  REST só converte JSON em tipos e devolve `422` quando o domínio recusa (`InvalidOrderError`).
- **Um processo, duas portas.** O servidor gRPC roda em threads ao lado do Uvicorn, os dois
  compartilham o mesmo pool de conexões e os mesmos casos de uso. Mais simples de subir e
  demonstrar; separar em dois serviços do Compose seria trivial porque a composição é uma função.
- **Migrações como serviço separado do Compose.** Ordem garantida por `depends_on`
  (`service_healthy` → `service_completed_successfully`), sem scripts de espera.
- **Stubs gRPC gerados, não versionados.** `tools/generate_grpc.py` roda no build da imagem e,
  localmente, automaticamente antes dos testes (`tests/conftest.py`).

### Caminho de uma consulta até o banco

Exemplo: `GET /order` (gRPC e GraphQL mudam só o primeiro passo).

1. **Adaptador** — `adapters/rest/routes.py::list_orders` recebe a requisição HTTP e obtém o
   `ListOrdersUseCase` injetado (gRPC: `OrderServiceServicer.ListOrders`;
   GraphQL: `Query.list_orders`).
2. **Caso de uso** — `ListOrdersUseCase.execute()` chama `reader.list_orders()` da porta
   `OrderReader`, sem saber o que existe por trás.
3. **Infraestrutura** — `SqlOrderRepository.list_orders()` executa
   `SELECT ... FROM orders ORDER BY created_at, id` no PostgreSQL e converte cada linha em `Order`.
4. **Volta** — o adaptador transforma as entidades `Order` no formato do protocolo
   (JSON/Pydantic, tipo Strawberry ou mensagem protobuf).

---

## Testes

```bash
docker compose run --rm tests
```

Constrói a imagem de teste (estágio `test` do Dockerfile) e roda `pytest -v`. Não sobe banco nem
servidores. Para rodar fora do Docker (Python 3.14):

```bash
python -m venv .venv
.venv/bin/pip install -e ".[dev]"      # Windows: .venv\Scripts\pip install -e ".[dev]"
.venv/bin/pytest                        # gera os stubs gRPC automaticamente na primeira vez
```

Qualidade estática: `ruff check .`, `ruff format --check .` e `mypy` (modo strict).

### Teste de ponta a ponta (opcional)

```bash
docker compose run --rm e2e
```

Sobe `db`, `migrate` e `app` (se ainda não estiverem no ar) e, pela rede, faz o mesmo que a
avaliação: cria dois pedidos por REST e confere, pelos ids devolvidos, que cada um aparece uma
única vez e com os mesmos valores no REST, no GraphQL e no gRPC, com Postgres real. Fica fora do
`pytest` padrão (marcador `e2e`), por isso o run normal mostra `1 deselected`.

### O que cada grupo cobre

| Arquivo | O que prova |
|---|---|
| `tests/unit/test_list_orders_use_case.py` | **Caso de uso com dublês, sem servidor e sem banco**: lista vazia; dois pedidos distintos, cada um uma única vez; falha de leitura sobe como `OrderReadError` com a causa original em `__cause__`; e que erro de acesso aos dados é diferente de uma consulta sem resultados |
| `tests/unit/test_create_order_use_case.py` | Pedido criado aparece na listagem; pedido inválido não é salvo |
| `tests/unit/test_order.py` | Invariantes do domínio (ids únicos, 2 casas decimais, valores negativos, NaN etc.) |
| `tests/adapters/test_interfaces.py` | REST, GraphQL e gRPC sobre o mesmo caso de uso (FastAPI `TestClient`, `schema.execute_sync` e chamada direta ao servicer): lista vazia nas três, pedidos criados por REST aparecem com mesmo id e valores equivalentes nas três, e cada interface traduz a falha de leitura (`503`, `ORDERS_UNAVAILABLE`, `UNAVAILABLE`) |
| `tests/infrastructure/test_sql_repository.py` | Repositório SQL contra SQLite em memória: grava/lê e converte erro do driver em `OrderReadError` preservando a causa |
| `tests/infrastructure/test_migrate.py` | Migrações idempotentes; falha registra o erro e devolve código 1 (o que impede a aplicação de subir) |
| `tests/e2e/test_three_interfaces.py` | Ponta a ponta com a stack no ar (só com `docker compose run --rm e2e`) |

### Como interpretar o resultado

- Cada linha `PASSED` é um comportamento garantido; o nome do teste descreve o comportamento.
- Ao final, `N passed` sem `failed`/`error` significa que tudo está ok (o comando sai com código 0).
- Uma falha mostra `FAILED caminho::teste`, a asserção que quebrou e os valores esperado/obtido.
  O comando sai com código diferente de 0, o que serve para CI.

---

## Limitações conhecidas e próximos passos

- Sem autenticação, paginação ou interface gráfica (fora do escopo do desafio). Com muitos
  pedidos, a listagem completa precisaria de paginação — a mudança ficaria no caso de uso e na
  porta `OrderReader`.
- gRPC sem TLS (uso local). Em produção: TLS/mTLS e health checking do gRPC.
- Criação de pedidos só por REST, como pedido; o caso de uso `CreateOrderUseCase` já permitiria
  expor a mutation GraphQL ou um `CreateOrder` gRPC sem duplicar regra.
- O repositório é síncrono (SQLAlchemy Core). FastAPI executa as rotas síncronas em thread pool e
  o gRPC usa um `ThreadPoolExecutor`; para alta concorrência, migraria para drivers assíncronos.
