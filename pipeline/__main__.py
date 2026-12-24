"""Run the source adapters and check the catalog.

    python -m pipeline [module ...]

Runs every adapter if no module is given.
"""
from __future__ import annotations

import importlib
import sys

from . import catalog
from .sources import MODULES


def run(names: list[str]) -> None:
    for name in names:
        mod = importlib.import_module(f"pipeline.sources.{name}")
        print(f"[{name}] fetch")
        mod.fetch()
        print(f"[{name}] tidy")
        mod.tidy()
        print(f"[{name}] register")
        mod.register()
    n = catalog.validate_all()
    print(f"catalog OK: {n} series registered")


if __name__ == "__main__":
    args = sys.argv[1:]
    run(args if args else MODULES)
