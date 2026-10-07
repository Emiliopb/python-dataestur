# python-dataestur

[🇬🇧 Read in English](README.md)

Cliente Python para la [API de DataEstur](https://www.dataestur.es/apidata/), la plataforma de datos abiertos de turismo de España (SEGITTUR). Permite explorar los 124 datasets del catálogo y descargarlos como `pandas.DataFrame`, con fechas y filtros sencillos.

```python
from dataestur import DataesturClient

client = DataesturClient()
df = client.datasets.get("FRONTUR").download("2025-01", "2025-12", ccaa_de_destino="Canarias")
```

## Instalación

Necesita Python ≥ 3.10.

```bash
pip install git+https://github.com/emiliopb/python-dataestur
# o bien
uv add git+https://github.com/emiliopb/python-dataestur
```

No hace falta clave de API. Si tienes una clave de suscripción de DataEstur, pásala con `DataesturClient(api_key=...)` o en la variable de entorno `DATAESTUR_API_KEY`.

## Inicio rápido

```python
from dataestur import DataesturClient

client = DataesturClient()

# 1. Buscar un dataset
client.datasets.search("turistas internacionales")

# 2. Ver qué contiene
frontur = client.datasets.get("FRONTUR")
print(frontur)          # <Dataset FRONTUR: Llegadas de turistas internacionales (monthly, from 2015-10)>
frontur.params          # filtros y valores admitidos

# 3. Descargarlo
df = frontur.download("2025-01", "2025-03")
df.head()
```

El cliente también se puede usar como gestor de contexto (`with DataesturClient() as client: ...`), que cierra la conexión HTTP al terminar.

## Explorar el catálogo

El catálogo viene incluido en el paquete (una copia de la especificación OpenAPI oficial), así que se puede explorar sin conexión.

```python
client.datasets.list()                           # todos los datasets: id, título, categoría, frecuencia...
client.datasets.categories()                     # 9 categorías
client.datasets.list(category="alojamientos")    # filtrar por categoría (sin importar tildes ni mayúsculas)
client.datasets.search("hotel provincia")        # cada palabra debe aparecer en el id, el título o la descripción

eoh = client.datasets.get("EOH_PROV")            # también vale "EOH_PROV_DL" o "eoh_prov"
eoh.title, eoh.frequency, eoh.available_from
eoh.params                                       # name, kwarg, required, default, options
eoh.options("provincia")                         # valores admitidos de un filtro
```

`client.catalog.refresh()` vuelve a cargar el catálogo desde la especificación publicada.

## Descargar datos

```python
ds = client.datasets.get("FRONTUR")

ds.download()                                    # todo el histórico (puede ser grande)
ds.download("2024")                              # desde enero de 2024 hasta el último dato
ds.download("2024-03", "2024-12")                # de marzo a diciembre de 2024
ds.download(start="2024-01", end="2024-06", ccaa_de_destino="Canarias")
```

**Fechas.** `start` y `end` aceptan `"YYYY-MM"`, `"YYYY"`, un año como `int` o un `date`/`datetime`. Para usar `end` hace falta `start`. En los datasets anuales se ignora el mes. Unos pocos datasets no tienen fechas (`frequency == "none"`).

**Filtros.** Pásalos como argumentos con los nombres de la columna `kwarg` de `ds.params`, o con el nombre exacto de la API mediante `filters=`:

```python
ds.download("2025-01", "2025-01", tipo_de_visitante="Turista")
ds.download("2025-01", "2025-01", filters={"Tipo de visitante": "Turista"})
```

Los valores se comprueban contra las opciones admitidas antes de llamar a la API. No importan las mayúsculas ni las tildes (`"cataluna"` → `"Cataluña"`), y si hay una errata el error sugiere los valores más parecidos. La API acepta un único valor por filtro. Si no pasas un filtro, se devuelven todos los valores.

Los valores admitidos cambian entre datasets (por ejemplo `"Comunidad de Madrid"` frente a `"Madrid, Comunidad de"`), así que consulta `ds.options(...)` en cada uno.

## Formato de salida

Por defecto (`tidy=True`) se obtiene un DataFrame en formato largo, con:

- nombres de columna en snake_case y sin tildes, salvo la ñ: `AÑO` → `año`, `CCAA_DESTINO` → `ccaa_destino`, `%` → `pct`;
- una columna `fecha` (primer día del mes) en los datos mensuales;
- números bien leídos en los dos tipos de fichero que sirve la API (xlsx, y csv con separador `;`, decimales con `,` y codificación latin-1).

```python
ds.download("2025-01", "2025-01", tidy=False)    # nombres de columna originales
raw = ds.download("2025-01", "2025-01", raw=True)  # bytes del fichero (xlsx o csv)
```

## Gestión de errores

```python
from dataestur import DatasetNotFoundError, InvalidParameterError, APIError

try:
    client.datasets.get("IPC_CCAA").download("2025", ccaa="Madird")
except InvalidParameterError as exc:
    print(exc)  # Invalid value 'Madird' for 'CCAA'. Did you mean: ..., 'Comunidad de Madrid', ...?
```

| Excepción | Cuándo |
|---|---|
| `DatasetNotFoundError` | Id de dataset desconocido (sugiere los más parecidos) |
| `InvalidParameterError` | Fecha, filtro o valor no válido, o parámetros rechazados por la API (p. ej. *"You must select a value for province!"*) |
| `APIError` | Cualquier otro error HTTP o de red, después de reintentar |

La API responde a veces con un 504 (timeout de la pasarela), así que los errores 5xx y de red se reintentan hasta 5 veces, con una espera que crece en cada intento. Se puede cambiar con `DataesturClient(max_retries=..., backoff=..., timeout=...)`. Todas las excepciones heredan de `DataesturError`.

## Ejemplos

### FRONTUR — llegadas de turistas internacionales

```python
frontur = client.datasets.get("FRONTUR")
df = frontur.download("2025-01", "2025-12", tipo_de_visitante="Turista")
by_region = df.groupby("ccaa_destino")["visitantes"].sum().sort_values(ascending=False)
by_region.head()
```

### EGATUR — gasto de los turistas internacionales

```python
egatur = client.datasets.get("EGATUR")
df = egatur.download("2025-01", "2025-12", pais_de_residencia="Reino Unido")
monthly = df.groupby("fecha")["gasto_total"].sum()
monthly.head()
```

### EOH_PROV — ocupación hotelera por provincia

```python
eoh = client.datasets.get("EOH_PROV")
df = eoh.download("2025-01", "2025-12", provincia="Málaga", lugar_de_residencia="Total")
df[["fecha", "viajeros", "pernoctaciones", "grado_ocupa_plazas"]].head()
```

## Disponibilidad de datos y problemas conocidos

Comprobado el 2026-10-07:

- La mayoría de datasets mensuales tienen datos hasta **junio–agosto de 2026**. Los anuales (Cuenta Satélite del Turismo, DIRCE, cobertura…) llegan a 2024–2025. Algunos ya no se actualizan: `MUSEO` (2022-01) e `INTENSIDAD_TRAFICO_*` (2022-12).
- Algunos datasets necesitan un filtro que la especificación no marca como obligatorio: `IND_RENTABILIDAD_PROVINCIA` (`provincia`) e `IPC_CCAA*` (`ccaa`). La librería muestra el mensaje que devuelve la API.
- En la fecha de la comprobación, `IPC_NACIONAL_MEDIA_ANUAL` y `TURISMO_INTERNO_MUN_MUN` devolvían error, y `BALANZA_DE_PAGOS_SALDO` no devolvía filas.
- Algunos datasets tienen cientos de miles de filas (`GASTO_TPV_*`, `TURISMO_*_MUN_PAIS`), así que conviene filtrar por fechas.

## Desarrollo

```bash
uv sync
uv run ruff check . && uv run ruff format --check .
uv run pytest                  # tests sin conexión (HTTP simulado)
uv run pytest -m live          # tests contra la API real
uv run python scripts/check_readme.py   # ejecuta todos los ejemplos de ambos README
uv run python scripts/update_catalog.py # actualiza la copia incluida de la especificación OpenAPI
```

Inspirado en [python-esios](https://github.com/datons/python-esios). Los datos son © SEGITTUR / DataEstur y de las fuentes originales; cítalas si los reutilizas.

## Licencia

MIT
