"""Dataset catalog built from the DataEstur OpenAPI specification.

A snapshot of the spec ships with the package (``dataestur/data/openapi.json``),
so the catalog works offline. ``Catalog.refresh()`` reloads it from the web.
"""

from __future__ import annotations

import difflib
import importlib.resources
import json
import re
from collections.abc import Iterator
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

import pandas as pd

from dataestur.exceptions import DatasetNotFoundError
from dataestur.parsing import normalize_text, slugify

if TYPE_CHECKING:
    from dataestur.client import DataesturClient

SPEC_URL = "https://www.dataestur.es/app/themes/mini-mandrake/apidata/openapi.json"

FROM_YEAR = "desde (año)"
FROM_MONTH = "desde (mes)"
TO_YEAR = "hasta (año)"
TO_MONTH = "hasta (mes)"
DATE_PARAMS = (FROM_YEAR, FROM_MONTH, TO_YEAR, TO_MONTH)

MONTHLY, ANNUAL, NO_DATES = "monthly", "annual", "none"

_AVAILABLE_FROM = re.compile(r"desde\s+(\d{4}(?:-\d{2})?)")


@dataclass(frozen=True)
class ParamSpec:
    """A query parameter of a dataset."""

    name: str
    """Exact name expected by the API, e.g. ``"CCAA de destino"``."""
    kwarg: str
    """Python-friendly alias, e.g. ``"ccaa_de_destino"``."""
    description: str
    options: tuple[str, ...] | None
    """Allowed values (``None`` if free)."""
    default: str | None
    required: bool

    @property
    def is_date(self) -> bool:
        """Whether this is one of the ``desde/hasta`` date parameters."""
        return self.name in DATE_PARAMS


@dataclass(frozen=True)
class DatasetSpec:
    """Static description of a dataset, taken from the OpenAPI spec."""

    id: str
    """Dataset id without the ``_DL`` suffix, e.g. ``"FRONTUR"``."""
    path: str
    """API path, e.g. ``"FRONTUR_DL"``."""
    title: str
    description: str
    category: str
    format: str
    """``"xlsx"`` or ``"csv"`` as declared by the spec."""
    frequency: str
    """``"monthly"``, ``"annual"`` or ``"none"`` (no date filters)."""
    available_from: str | None
    params: tuple[ParamSpec, ...]

    @property
    def filters(self) -> tuple[ParamSpec, ...]:
        """Non-date parameters."""
        return tuple(p for p in self.params if not p.is_date)

    def param(self, name: str) -> ParamSpec:
        """Find a parameter by API name or kwarg alias (case/accent-insensitive)."""
        key = slugify(name)
        for p in self.params:
            if p.kwarg == key:
                return p
        raise KeyError(name)


def _parse_param(raw: dict[str, Any]) -> ParamSpec:
    schema = raw.get("schema", {})
    options = schema.get("enum")
    return ParamSpec(
        name=raw["name"],
        kwarg=slugify(raw["name"]),
        description=raw.get("description", ""),
        options=tuple(str(o) for o in options) if options else None,
        default=schema.get("default"),
        required=bool(raw.get("required", False)),
    )


def _parse_dataset(path: str, op: dict[str, Any]) -> DatasetSpec:
    params = tuple(_parse_param(p) for p in op.get("parameters", []))
    names = {p.name for p in params}
    if FROM_MONTH in names:
        frequency = MONTHLY
    elif FROM_YEAR in names:
        frequency = ANNUAL
    else:
        frequency = NO_DATES

    available_from = None
    for p in params:
        if p.name == FROM_YEAR and (m := _AVAILABLE_FROM.search(p.description)):
            available_from = m.group(1)

    content = op.get("responses", {}).get("200", {}).get("content", {})
    fmt = "xlsx" if "application/vnd.ms-excel" in content else "csv"

    api_path = path.strip("/")
    tags = op.get("tags") or [""]
    return DatasetSpec(
        id=api_path.removesuffix("_DL"),
        path=api_path,
        title=op.get("summary", ""),
        description=op.get("description", ""),
        category=tags[0],
        format=fmt,
        frequency=frequency,
        available_from=available_from,
        params=params,
    )


class Catalog:
    """Collection of :class:`DatasetSpec`, indexed by id."""

    def __init__(self, spec: dict[str, Any], client: DataesturClient | None = None):
        self._client = client
        self._load(spec)

    @classmethod
    def from_package(cls, client: DataesturClient | None = None) -> Catalog:
        """Load the spec snapshot bundled with the package."""
        ref = importlib.resources.files("dataestur.data").joinpath("openapi.json")
        return cls(json.loads(ref.read_text(encoding="utf-8")), client=client)

    def _load(self, spec: dict[str, Any]) -> None:
        self.version = spec.get("info", {}).get("version")
        self._datasets: dict[str, DatasetSpec] = {}
        for path, ops in spec.get("paths", {}).items():
            if "get" in ops:
                ds = _parse_dataset(path, ops["get"])
                self._datasets[ds.id] = ds

    def refresh(self) -> Catalog:
        """Reload the catalog from the live OpenAPI spec."""
        if self._client is None:
            raise RuntimeError("Catalog.refresh() needs a client")
        self._load(self._client.request(SPEC_URL).json())
        return self

    def get(self, dataset_id: str) -> DatasetSpec:
        """Return a dataset by id (with or without ``_DL``, case-insensitive)."""
        key = dataset_id.strip().upper().removesuffix("_DL")
        try:
            return self._datasets[key]
        except KeyError:
            close = difflib.get_close_matches(key, self._datasets, n=3, cutoff=0.5)
            hint = f" Did you mean: {', '.join(close)}?" if close else ""
            raise DatasetNotFoundError(f"Unknown dataset {dataset_id!r}.{hint}") from None

    def search(self, query: str) -> list[DatasetSpec]:
        """Datasets whose id, title, description or category contain every word of ``query``."""
        words = normalize_text(query).split()
        out = []
        for ds in self:
            haystack = normalize_text(f"{ds.id} {ds.title} {ds.category} {ds.description}")
            haystack = haystack.replace("_", " ") + " " + haystack
            if all(w in haystack for w in words):
                out.append(ds)
        return out

    def to_frame(self, datasets: list[DatasetSpec] | None = None) -> pd.DataFrame:
        """Summary table of datasets."""
        rows = [
            {
                "id": ds.id,
                "title": ds.title,
                "category": ds.category,
                "frequency": ds.frequency,
                "available_from": ds.available_from,
                "format": ds.format,
                "filters": [p.name for p in ds.filters],
            }
            for ds in (self if datasets is None else datasets)
        ]
        columns = ["id", "title", "category", "frequency", "available_from", "format", "filters"]
        return pd.DataFrame(rows, columns=columns)

    def __iter__(self) -> Iterator[DatasetSpec]:
        return iter(self._datasets.values())

    def __len__(self) -> int:
        return len(self._datasets)

    def __contains__(self, dataset_id: object) -> bool:
        return isinstance(dataset_id, str) and dataset_id.upper().removesuffix("_DL") in (
            self._datasets
        )

    def __repr__(self) -> str:
        return f"<Catalog: {len(self)} datasets (spec v{self.version})>"
