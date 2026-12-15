"""Gera os stubs Python do contrato gRPC.

Uso: ``python tools/generate_grpc.py`` (requer ``grpcio-tools``).

O .proto fica dentro do pacote para que o código gerado importe
``orders.adapters.grpc.proto.orders_pb2`` sem ajustes manuais.
"""

import sys
from importlib.resources import files
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
PROTO = SRC / "orders" / "adapters" / "grpc" / "proto" / "orders.proto"


def generate() -> None:
    from grpc_tools import protoc

    well_known = str(files("grpc_tools") / "_proto")
    args = [
        "grpc_tools.protoc",
        f"-I{SRC}",
        f"-I{well_known}",
        f"--python_out={SRC}",
        f"--pyi_out={SRC}",
        f"--grpc_python_out={SRC}",
        str(PROTO),
    ]
    if protoc.main(args) != 0:
        raise RuntimeError(f"protoc failed for {PROTO}")


if __name__ == "__main__":
    try:
        generate()
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(1)
    print(f"generated stubs for {PROTO.relative_to(ROOT)}")
