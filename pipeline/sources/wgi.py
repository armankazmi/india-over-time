"""World Bank governance indicators, kept in the same table as the development ones.

They are a separate release, so an update to one does not wait for the other.
"""
from __future__ import annotations

from . import wdi

CODES = tuple(code for code in wdi.INDICATORS if code.startswith("GOV_WGI_"))


def fetch() -> None:
    wdi.fetch(CODES)


def tidy() -> None:
    wdi.tidy(CODES)


def register() -> None:
    wdi.register(CODES)
