"""Friendly access to DataEstur datasets: browse, inspect and download."""

from __future__ import annotations

import difflib
import re
from datetime import date
from typing import TYPE_CHECKING, Any

import pandas as pd

from dataestur import parsing
from dataestur.catalog import (
    FROM_MONTH,
    FROM_YEAR,
    MONTHLY,
    NO_DATES,
    TO_MONTH,
    TO_YEAR,
    DatasetSpec,
    ParamSpec,
)
from dataestur.exceptions import InvalidParameterError
from dataestur.parsing import normalize_text

if TYPE_CHECKING:
    from dataestur.client import DataesturClient

Period = str | int | date

_PERIOD = re.compile(r"(\d{4})(?:[-/](\d{1,2}))?")


def parse_period(value: Period) -> tuple[int, int | None]:
    """``"2024-03"`` -> ``(2024, 3)``; ``"2024"`` or ``2024`` -> ``(2024, None)``.

    Also accepts ``date``/``datetime``/``pandas.Timestamp`` (year and month are used).
    """
    if isinstance(value, date):
        return value.year, value.month
    if isinstance(value, int) and not isinstance(value, bool):
        return value, None
    match = _PERIOD.fullmatch(str(value).strip())
    if not match:
        raise InvalidParameterError(f"Invalid period {value!r}; use 'YYYY-MM' or 'YYYY'.")
    year, month = int(match.group(1)), match.group(2)
    if month is not None and not 1 <= int(month) <= 12:
        raise InvalidParameterError(f"Invalid month in {value!r}.")
    return year, int(month) if month else None


def _suggest(value: str, candidates: list[str]) -> str:
    norm = {normalize_text(c): c for c in candidates}
    close = difflib.get_close_matches(normalize_text(value), list(norm), n=5, cutoff=0.4)
    return f" Did you mean: {', '.join(repr(norm[c]) for c in close)}?" if close else ""


class Dataset:
    """Handle to a single dataset. Get one with ``client.datasets.get("FRONTUR")``."""

    def __init__(self, client: DataesturClient, spec: DatasetSpec):
        self._client = client
        self.spec = spec

    # -- Metadata --------------------------------------------------------------

    @property
    def id(self) -> str:
        """Dataset id without the ``_DL`` suffix, e.g. ``"FRONTUR"``."""
        return self.spec.id

    @property
    def title(self) -> str:
        """Human-readable title (in Spanish, as published)."""
        return self.spec.title

    @property
    def description(self) -> str:
        """Long description from the API spec (date filtering rules, etc.)."""
        return self.spec.description

    @property
    def category(self) -> str:
        """Catalog category, e.g. ``"VIAJES Y OCIO - VIAJES"``."""
        return self.spec.category

    @property
    def frequency(self) -> str:
        """``"monthly"``, ``"annual"`` or ``"none"`` (no date filters)."""
        return self.spec.frequency

    @property
    def available_from(self) -> str | None:
        """First period with data according to the spec (``"YYYY-MM"`` or ``"YYYY"``)."""
        return self.spec.available_from

    @property
    def params(self) -> pd.DataFrame:
        """Filters accepted by ``download()`` (dates are set with ``start``/``end``)."""
        rows = [
            {
                "name": p.name,
                "kwarg": p.kwarg,
                "required": p.required,
                "default": p.default,
                "n_options": len(p.options) if p.options else None,
                "options": list(p.options) if p.options else None,
            }
            for p in self.spec.filters
        ]
        columns = ["name", "kwarg", "required", "default", "n_options", "options"]
        return pd.DataFrame(rows, columns=columns)

    def options(self, param: str) -> list[str]:
        """Allowed values of a filter, by API name or kwarg (e.g. ``"ccaa_de_destino"``)."""
        return list(self._param(param).options or [])

    # -- Download --------------------------------------------------------------

    def build_params(
        self,
        start: Period | None = None,
        end: Period | None = None,
        filters: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Translate friendly arguments into the API query parameters (validated)."""
        params: dict[str, Any] = {}
        if start is not None or end is not None:
            params.update(self._date_params(start, end))

        for key, value in {**(filters or {}), **kwargs}.items():
            p = self._param(key)
            if p.is_date:
                raise InvalidParameterError(f"Use start/end instead of {p.name!r}.")
            params[p.name] = self._check_value(p, value)

        missing = [p.name for p in self.spec.filters if p.required and p.name not in params]
        if missing:
            raise InvalidParameterError(f"{self.id} requires a value for: {', '.join(missing)}.")
        return params

    def download(
        self,
        start: Period | None = None,
        end: Period | None = None,
        *,
        filters: dict[str, Any] | None = None,
        tidy: bool = True,
        raw: bool = False,
        **kwargs: Any,
    ) -> pd.DataFrame | bytes:
        """Download the dataset as a DataFrame.

        Args:
            start: First period, ``"YYYY-MM"``, ``"YYYY"`` or a date. Without it the
                API returns the whole history.
            end: Last period (requires ``start``). Without it, data runs to the latest.
            filters: Filters keyed by API name, e.g. ``{"CCAA de destino": "Canarias"}``.
            tidy: Snake-case column names and add a ``fecha`` column (monthly data).
            raw: Return the downloaded file bytes instead of a DataFrame.
            **kwargs: Filters by kwarg alias, e.g. ``ccaa_de_destino="Canarias"``.
        """
        params = self.build_params(start, end, filters, **kwargs)
        content = self._client.request(self.spec.path, params=params).content
        if raw:
            return content
        df = parsing.read_table(content)
        return parsing.tidy(df) if tidy else df

    # -- Helpers ---------------------------------------------------------------

    def _param(self, key: str) -> ParamSpec:
        try:
            return self.spec.param(key)
        except KeyError:
            names = [p.name for p in self.spec.filters] + [p.kwarg for p in self.spec.filters]
            hint = _suggest(key, names) or f" Available: {', '.join(names[: len(names) // 2])}."
            raise InvalidParameterError(f"{self.id} has no filter {key!r}.{hint}") from None

    def _date_params(self, start: Period | None, end: Period | None) -> dict[str, int]:
        if self.frequency == NO_DATES:
            raise InvalidParameterError(f"{self.id} has no date filters; drop start/end.")
        if start is None:
            raise InvalidParameterError("`end` requires `start` (API rule).")
        monthly = self.frequency == MONTHLY
        params: dict[str, int] = {}
        y0, m0 = parse_period(start)
        params[FROM_YEAR] = y0
        if monthly and m0:
            params[FROM_MONTH] = m0
        if end is not None:
            y1, m1 = parse_period(end)
            if (y1, m1 or 12) < (y0, m0 or 1):
                raise InvalidParameterError(f"end {end!r} is before start {start!r}.")
            params[TO_YEAR] = y1
            if monthly and m1:
                params[TO_MONTH] = m1
        return params

    @staticmethod
    def _check_value(p: ParamSpec, value: Any) -> str:
        text = str(value)
        if not p.options or text in p.options:
            return text
        for option in p.options:  # tolerate case/accents: "cataluna" -> "Cataluña"
            if normalize_text(option) == normalize_text(text):
                return option
        hint = _suggest(text, list(p.options)) or " See dataset.options(...)."
        raise InvalidParameterError(f"Invalid value {text!r} for {p.name!r}.{hint}")

    def __repr__(self) -> str:
        return f"<Dataset {self.id}: {self.title} ({self.frequency}, from {self.available_from})>"


class DatasetsManager:
    """Browse the catalog and get :class:`Dataset` handles (``client.datasets``)."""

    def __init__(self, client: DataesturClient):
        self._client = client

    def list(self, category: str | None = None) -> pd.DataFrame:
        """All datasets as a DataFrame, optionally filtered by category substring."""
        datasets = list(self._client.catalog)
        if category:
            key = normalize_text(category)
            datasets = [d for d in datasets if key in normalize_text(d.category)]
        return self._client.catalog.to_frame(datasets)

    def categories(self) -> list[str]:
        """Distinct dataset categories."""
        return sorted({d.category for d in self._client.catalog})

    def search(self, query: str) -> pd.DataFrame:
        """Datasets matching every word of ``query`` (accent/case-insensitive)."""
        return self._client.catalog.to_frame(self._client.catalog.search(query))

    def get(self, dataset_id: str) -> Dataset:
        """Dataset handle by id, with or without the ``_DL`` suffix."""
        return Dataset(self._client, self._client.catalog.get(dataset_id))
