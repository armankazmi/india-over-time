"""Run the full ingestion pipeline: fetch → tidy → register for every source
module listed in pipeline.sources.MODULES, then validate the catalog.

Usage:  python -m pipeline [module ...]
        (with no arguments, runs all modules)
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
