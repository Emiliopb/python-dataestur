"""HTTP client for the DataEstur API."""

from __future__ import annotations

import logging
import os
from typing import Any

import httpx
from tenacity import (
    Retrying,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from dataestur import __version__
from dataestur.catalog import Catalog
from dataestur.datasets import DatasetsManager
from dataestur.exceptions import APIError, InvalidParameterError

logger = logging.getLogger("dataestur")

DEFAULT_BASE_URL = "https://www.dataestur.es/API-SEGITTUR-v2"
DEFAULT_TIMEOUT = 120.0

# The API answers HTTP 500 with a short plain-text message when parameters are wrong.
_PARAM_ERROR_HINTS = ("invalid parameters", "you must select")


class _RetryableError(APIError):
    """Transient server error (5xx, gateway timeout); retried."""


class DataesturClient:
    """Client for the DataEstur API (https://www.dataestur.es/apidata/).

    Example::

        from dataestur import DataesturClient

        with DataesturClient() as client:
            client.datasets.search("frontur")
            df = client.datasets.get("FRONTUR").download("2025-01", "2025-03")

    Args:
        api_key: Optional subscription key. The API currently works without one.
            Falls back to the ``DATAESTUR_API_KEY`` environment variable.
        base_url: API base URL.
        timeout: Request timeout in seconds. Large datasets can take a while.
        max_retries: Attempts for transient errors (5xx, 504, network errors).
        backoff: Multiplier (seconds) of the exponential wait between retries.
    """

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = 5,
        backoff: float = 2.0,
    ):
        self.api_key = api_key or os.getenv("DATAESTUR_API_KEY")
        self.base_url = base_url.rstrip("/")
        self.max_retries = max_retries
        self.backoff = backoff

        headers = {"User-Agent": f"python-dataestur/{__version__}"}
        if self.api_key:
            headers["Ocp-Apim-Subscription-Key"] = self.api_key
        self._http = httpx.Client(headers=headers, timeout=timeout, follow_redirects=True)

        self.catalog = Catalog.from_package(client=self)
        self.datasets = DatasetsManager(self)

    def request(self, url: str, params: dict[str, Any] | None = None) -> httpx.Response:
        """GET ``url`` (absolute, or a path relative to ``base_url``) with retries.

        Raises:
            InvalidParameterError: The API rejected the parameters (not retried).
            APIError: Any other HTTP error, after exhausting retries for transient ones.
        """
        if not url.startswith(("http://", "https://")):
            url = f"{self.base_url}/{url.lstrip('/')}"

        retrying = Retrying(
            retry=retry_if_exception_type((_RetryableError, httpx.TransportError)),
            stop=stop_after_attempt(self.max_retries),
            wait=wait_exponential(multiplier=self.backoff, max=60),
            reraise=True,
        )
        try:
            for attempt in retrying:
                with attempt:
                    return self._send(url, params)
        except httpx.TransportError as exc:
            raise APIError(None, f"Network error: {exc}") from exc
        except _RetryableError as exc:
            raise APIError(exc.status_code, str(exc.args[0])) from exc
        raise AssertionError("unreachable")  # pragma: no cover

    def _send(self, url: str, params: dict[str, Any] | None) -> httpx.Response:
        logger.debug("GET %s params=%s", url, params)
        response = self._http.get(url, params=params)
        status = response.status_code
        if status < 400:
            return response

        text = response.text.strip()[:300]
        if status == 500 and text.lower().startswith(_PARAM_ERROR_HINTS):
            raise InvalidParameterError(f"DataEstur rejected the request: {text}")
        if status >= 500:
            logger.debug("Transient error %s: %s", status, text)
            raise _RetryableError(status, text or response.reason_phrase)
        raise APIError(status, text or response.reason_phrase)

    # -- Lifecycle -------------------------------------------------------------

    def close(self) -> None:
        """Close the underlying HTTP connection pool."""
        self._http.close()

    def __enter__(self) -> DataesturClient:
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()
