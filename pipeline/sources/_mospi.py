"""HTTP settings for the MoSPI API."""

import os
import ssl
import time

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


PAUSE = 0.3  # seconds between requests, to stay under the limit of the API


class _LegacyTLSAdapter(HTTPAdapter):
    def init_poolmanager(self, *args, **kwargs):
        context = ssl.create_default_context()
        # The MoSPI endpoint requires legacy renegotiation on some OpenSSL builds.
        # Python 3.11 does not expose the named flag on every platform.
        context.options |= getattr(ssl, "OP_LEGACY_SERVER_CONNECT", 0x4)
        kwargs["ssl_context"] = context
        return super().init_poolmanager(*args, **kwargs)

    def send(self, *args, **kwargs):
        time.sleep(PAUSE)
        return super().send(*args, **kwargs)


def refreshing() -> bool:
    """Whether to download again instead of reusing saved files."""
    return os.getenv("PIPELINE_REFRESH") == "1"


def open_session(token_variable: str = "MOSPI_API_TOKEN") -> requests.Session:
    retry = Retry(
        total=5, backoff_factor=2, status_forcelist=[429, 500, 502, 503, 504]
    )
    session = requests.Session()
    session.mount("https://", _LegacyTLSAdapter(max_retries=retry))
    session.headers["User-Agent"] = "India-Since-2005 evidence pipeline"
    token = os.getenv(token_variable)
    if token:
        session.headers["Authorization"] = token
    return session
