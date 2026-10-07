"""Turn DataEstur downloads (xlsx or csv bytes) into DataFrames."""

from __future__ import annotations

import io
import re
import unicodedata

import pandas as pd

_ENYE = "\x00"  # placeholder protecting "ñ" from accent stripping


def normalize_text(text: str) -> str:
    """Lowercase and strip accents (``"Año"`` -> ``"ano"``)."""
    decomposed = unicodedata.normalize("NFKD", str(text))
    return "".join(c for c in decomposed if not unicodedata.combining(c)).lower()


def slugify(text: str, *, keep_enye: bool = False) -> str:
    """Snake-case identifier: ``"CCAA de destino"`` -> ``"ccaa_de_destino"``.

    With ``keep_enye=True`` the letter ñ survives (``"AÑO"`` -> ``"año"``).
    """
    text = str(text).lower().replace("%", " pct ")
    if keep_enye:
        text = text.replace("ñ", _ENYE)
    text = normalize_text(text).replace(_ENYE, "ñ")
    return re.sub(r"[^0-9a-zñ]+", "_", text).strip("_")


def read_table(content: bytes) -> pd.DataFrame:
    """Parse a DataEstur download.

    The format is sniffed from the bytes because the spec is not always right
    (some "csv" routes return xlsx). CSV files use ``;`` as separator, ``,`` as
    decimal mark and latin-1 encoding.
    """
    if not content.strip():
        return pd.DataFrame()
    if content[:2] == b"PK":  # zip container -> xlsx
        return pd.read_excel(io.BytesIO(content), engine="openpyxl")
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = content.decode("latin-1")
    return pd.read_csv(io.StringIO(text), sep=";", decimal=",", low_memory=False)


def tidy(df: pd.DataFrame) -> pd.DataFrame:
    """Snake-case column names and add a ``fecha`` column for monthly data.

    ``fecha`` is the first day of the month built from ``año`` and ``mes``.
    """
    columns: list[str] = []
    for col in df.columns:
        name = slugify(col, keep_enye=True) or "col"
        while name in columns:
            name += "_"
        columns.append(name)
    df = df.set_axis(columns, axis=1)

    if {"año", "mes"} <= set(df.columns) and "fecha" not in df.columns:
        year = pd.to_numeric(df["año"], errors="coerce")
        month = pd.to_numeric(df["mes"], errors="coerce")
        if len(df) == 0 or (year.notna().any() and month.between(1, 12).any()):
            fecha = pd.to_datetime(
                pd.DataFrame({"year": year, "month": month, "day": 1}), errors="coerce"
            )
            df.insert(0, "fecha", fecha)
    return df
