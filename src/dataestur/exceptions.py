"""Exceptions raised by python-dataestur."""

from __future__ import annotations


class DataesturError(Exception):
    """Base class for all python-dataestur errors."""


class APIError(DataesturError):
    """The DataEstur API answered with an unexpected HTTP error."""

    def __init__(self, status_code: int | None, message: str):
        self.status_code = status_code
        super().__init__(f"[{status_code}] {message}" if status_code else message)


class InvalidParameterError(DataesturError, ValueError):
    """Invalid query parameters, detected locally or reported by the API."""


class DatasetNotFoundError(DataesturError, KeyError):
    """The requested dataset id is not in the catalog."""

    def __str__(self) -> str:  # KeyError would repr() the message
        return str(self.args[0]) if self.args else ""
