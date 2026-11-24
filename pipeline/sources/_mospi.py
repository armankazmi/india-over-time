"""Shared HTTP configuration for MoSPI's eSankhyiki API."""

import os
import ssl

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


class _LegacyTLSAdapter(HTTPAdapter):
    def init_poolmanager(self, *args, **kwargs):
        context = ssl.create_default_context()
        # The MoSPI endpoint requires legacy renegotiation on some OpenSSL builds.
        # Python 3.11 does not expose the named flag on every platform.
        context.options |= getattr(ssl, "OP_LEGACY_SERVER_CONNECT", 0x4)
        kwargs["ssl_context"] = context
        return super().init_poolmanager(*args, **kwargs)


def open_session(token_variable: str = "MOSPI_API_TOKEN") -> requests.Session:
    retry = Retry(
        total=3, backoff_factor=0.6, status_forcelist=[429, 500, 502, 503, 504]
    )
    session = requests.Session()
    session.mount("https://", _LegacyTLSAdapter(max_retries=retry))
    session.headers["User-Agent"] = "India-Since-2005 evidence pipeline"
    token = os.getenv(token_variable)
    if token:
        session.headers["Authorization"] = token
    return session
