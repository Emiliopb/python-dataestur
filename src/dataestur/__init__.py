"""Python client for the DataEstur API (Spanish tourism open data)."""

__version__ = "0.0.1"

from dataestur.catalog import Catalog, DatasetSpec, ParamSpec  # noqa: E402
from dataestur.client import DataesturClient  # noqa: E402
from dataestur.datasets import Dataset, DatasetsManager  # noqa: E402
from dataestur.exceptions import (  # noqa: E402
    APIError,
    DataesturError,
    DatasetNotFoundError,
    InvalidParameterError,
)

__all__ = [
    "APIError",
    "Catalog",
    "DataesturClient",
    "DataesturError",
    "Dataset",
    "DatasetNotFoundError",
    "DatasetSpec",
    "DatasetsManager",
    "InvalidParameterError",
    "ParamSpec",
    "__version__",
]
