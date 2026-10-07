# python-dataestur

[🇪🇸 Leer en español](README.es.md)

Python client for the [DataEstur API](https://www.dataestur.es/apidata/), the open tourism data platform of Spain (SEGITTUR). Browse the 124 datasets in the catalog and download them as `pandas.DataFrame`s, using friendly dates and filters.

```python
from dataestur import DataesturClient

client = DataesturClient()
df = client.datasets.get("FRONTUR").download("2025-01", "2025-12", ccaa_de_destino="Canarias")
```

## Installation

Requires Python ≥ 3.10.

```bash
pip install git+https://github.com/emiliopb/python-dataestur
# or
uv add git+https://github.com/emiliopb/python-dataestur
```

No API key is needed. If you have a DataEstur subscription key, pass `DataesturClient(api_key=...)` or set the `DATAESTUR_API_KEY` environment variable.

## Quickstart

```python
from dataestur import DataesturClient

client = DataesturClient()

# 1. Find a dataset
client.datasets.search("turistas internacionales")

# 2. Inspect it
frontur = client.datasets.get("FRONTUR")
print(frontur)          # <Dataset FRONTUR: Llegadas de turistas internacionales (monthly, from 2015-10)>
frontur.params          # filters and their allowed values

# 3. Download it
df = frontur.download("2025-01", "2025-03")
df.head()
```

The client can also be used as a context manager (`with DataesturClient() as client: ...`) to close the HTTP connection when done.

## Exploring the catalog

The catalog ships with the package (a snapshot of the official OpenAPI spec), so browsing works offline.

```python
client.datasets.list()                           # every dataset: id, title, category, frequency, ...
client.datasets.categories()                     # 9 categories
client.datasets.list(category="alojamientos")    # filter by category (accent/case-insensitive)
client.datasets.search("hotel provincia")        # every word must match id, title or description

eoh = client.datasets.get("EOH_PROV")            # "EOH_PROV_DL" or "eoh_prov" also work
eoh.title, eoh.frequency, eoh.available_from
eoh.params                                       # name, kwarg, required, default, options
eoh.options("provincia")                         # allowed values of a filter
```

`client.catalog.refresh()` reloads the catalog from the live spec.

## Downloading data

```python
ds = client.datasets.get("FRONTUR")

ds.download()                                    # whole history (can be large)
ds.download("2024")                              # from January 2024 to the latest data
ds.download("2024-03", "2024-12")                # March to December 2024
ds.download(start="2024-01", end="2024-06", ccaa_de_destino="Canarias")
```

**Dates.** `start` and `end` accept `"YYYY-MM"`, `"YYYY"`, an `int` year or a `date`/`datetime`. `end` needs a `start`. Annual datasets ignore the month. A few datasets have no dates at all (`frequency == "none"`).

**Filters.** Pass them as keyword arguments using the `kwarg` names shown in `ds.params`, or with the exact API names through `filters=`:

```python
ds.download("2025-01", "2025-01", tipo_de_visitante="Turista")
ds.download("2025-01", "2025-01", filters={"Tipo de visitante": "Turista"})
```

Values are checked against the allowed options before calling the API. Case and accents don't matter (`"cataluna"` → `"Cataluña"`), and a typo raises an error that suggests close matches. The API accepts a single value per filter. Leaving a filter out means "all values".

Allowed values differ between datasets (for example `"Comunidad de Madrid"` vs `"Madrid, Comunidad de"`), so check `ds.options(...)` for each one.

## Output format

By default (`tidy=True`) you get a DataFrame in long format with:

- column names in snake_case, with no accents except ñ: `AÑO` → `año`, `CCAA_DESTINO` → `ccaa_destino`, `%` → `pct`;
- a `fecha` column (first day of the month) for monthly data;
- numbers parsed correctly from both file types the API serves (xlsx, and csv with `;` separators, `,` decimal marks and latin-1 encoding).

```python
ds.download("2025-01", "2025-01", tidy=False)    # original column names
raw = ds.download("2025-01", "2025-01", raw=True)  # file bytes (xlsx or csv)
```

## Error handling

```python
from dataestur import DatasetNotFoundError, InvalidParameterError, APIError

try:
    client.datasets.get("IPC_CCAA").download("2025", ccaa="Madird")
except InvalidParameterError as exc:
    print(exc)  # Invalid value 'Madird' for 'CCAA'. Did you mean: ..., 'Comunidad de Madrid', ...?
```

| Exception | When |
|---|---|
| `DatasetNotFoundError` | Unknown dataset id (close matches are suggested) |
| `InvalidParameterError` | Invalid date, filter or value, or the API rejected the parameters (e.g. *"You must select a value for province!"*) |
| `APIError` | Any other HTTP or network error, after retrying |

The API sometimes answers with a 504 (gateway timeout), so 5xx and network errors are retried up to 5 times with exponential backoff. You can change this with `DataesturClient(max_retries=..., backoff=..., timeout=...)`. All exceptions inherit from `DataesturError`.

## Examples

### FRONTUR — international tourist arrivals

```python
frontur = client.datasets.get("FRONTUR")
df = frontur.download("2025-01", "2025-12", tipo_de_visitante="Turista")
by_region = df.groupby("ccaa_destino")["visitantes"].sum().sort_values(ascending=False)
by_region.head()
```

### EGATUR — international tourist spending

```python
egatur = client.datasets.get("EGATUR")
df = egatur.download("2025-01", "2025-12", pais_de_residencia="Reino Unido")
monthly = df.groupby("fecha")["gasto_total"].sum()
monthly.head()
```

### EOH_PROV — hotel occupancy by province

```python
eoh = client.datasets.get("EOH_PROV")
df = eoh.download("2025-01", "2025-12", provincia="Málaga", lugar_de_residencia="Total")
df[["fecha", "viajeros", "pernoctaciones", "grado_ocupa_plazas"]].head()
```

## Data availability and known issues

Checked on 2026-10-07:

- Most monthly datasets have data up to **June–August 2026**. Annual ones (Tourism Satellite Account, DIRCE, coverage…) reach 2024–2025. Some are no longer updated: `MUSEO` (2022-01) and `INTENSIDAD_TRAFICO_*` (2022-12).
- Some datasets need a filter that the spec does not mark as required: `IND_RENTABILIDAD_PROVINCIA` (`provincia`) and `IPC_CCAA*` (`ccaa`). The library passes on the API's message.
- At the time of checking, `IPC_NACIONAL_MEDIA_ANUAL` and `TURISMO_INTERNO_MUN_MUN` returned errors, and `BALANZA_DE_PAGOS_SALDO` returned no rows.
- Some datasets hold hundreds of thousands of rows (`GASTO_TPV_*`, `TURISMO_*_MUN_PAIS`), so filter by dates.

## Development

```bash
uv sync
uv run ruff check . && uv run ruff format --check .
uv run pytest                  # offline tests (mocked HTTP)
uv run pytest -m live          # tests against the real API
uv run python scripts/check_readme.py   # run every snippet in both READMEs
uv run python scripts/update_catalog.py # refresh the bundled OpenAPI snapshot
```

Inspired by [python-esios](https://github.com/datons/python-esios). Data © SEGITTUR / DataEstur and the original sources. Please cite them when you reuse the data.

## License

MIT
