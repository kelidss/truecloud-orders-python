"""Gera os stubs gRPC antes da coleta caso ainda não existam (ex.: checkout limpo)."""

import runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STUB = ROOT / "src" / "orders" / "adapters" / "grpc" / "proto" / "orders_pb2.py"

if not STUB.exists():
    runpy.run_path(str(ROOT / "tools" / "generate_grpc.py"))["generate"]()
