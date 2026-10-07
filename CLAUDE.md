# CLAUDE.md — python-dataestur

## Cómo trabajar en este repo (leer primero)
1. Al empezar una sesión, lee `ROADMAP.md` y continúa por el **primer ítem sin marcar**. No crees un roadmap nuevo ni reordenes fases.
2. Un ítem solo se marca `- [x]` cuando pasan sus **sanity checks** (comandos en `ROADMAP.md`).
3. Al terminar cada fase (o al cerrar sesión): marca ítems, añade una línea al **Log de sesiones** de `ROADMAP.md`, commit y push.
4. Cambios de alcance: añádelos como ítems nuevos en `ROADMAP.md` (y aquí si cambian una decisión). No reescribas fases cerradas.
5. Este fichero es el contexto estable; `ROADMAP.md` es el estado vivo.

## Objetivo
Librería Python para la API de **DataEstur** (datos turísticos de España, SEGITTUR) que permita:
- **Navegar el catálogo** de datasets (listar, buscar, ver parámetros y valores admitidos).
- **Descargar datos como `pandas.DataFrame`** con parámetros amigables (fechas `"YYYY-MM"`, filtros como kwargs).
- Estar **bien documentada en inglés y español**.

Inspirada en [python-esios](https://github.com/datons/python-esios) (cliente + managers + handle + catálogo offline), **sin sobreingeniería**.

## Hechos verificados de la API (2026-10-07)
- Docs: https://www.dataestur.es/apidata/
- Spec OpenAPI 3.0.1: `https://www.dataestur.es/app/themes/mini-mandrake/apidata/openapi.json` (~800 KB).
- Base URL: `https://www.dataestur.es/API-SEGITTUR-v2`. Rutas: `GET /{DATASET}_DL` (124 rutas).
- Tags (categorías, 9): p. ej. `VIAJES Y OCIO - VIAJES`, `ALOJAMIENTOS - ALOJAMIENTOS Y OCUPACIÓN`, `ECONOMÍA - GASTO E INGRESOS`, `SOSTENIBILIDAD`, `TRANSPORTE`.
- Parámetros de query con espacios/ñ/paréntesis: `desde (año)`, `desde (mes)`, `hasta (año)`, `hasta (mes)` + filtros con `enum` (default `"Todos"`).
  - 103 rutas mensuales (año+mes), el resto anuales (solo año) o sin fechas (solo filtros).
  - Reglas de la spec: si hay `hasta` debe haber `desde`; mes requiere su año; solo `desde` → hasta el último dato.
  - Los valores de los enums cambian entre datasets (p. ej. nombres de CCAA): validar siempre contra el enum de cada ruta.
- Respuesta 200: adjunto (`content-disposition: attachment; filename=x.xlsx|csv`).
  - 89 rutas xlsx (`application/vnd.ms-excel`), 35 csv (`application/octet-stream`).
  - CSV: separador `;`, decimal `,`, encoding **latin-1**. El formato se detecta por los bytes (`PK` = xlsx) porque la spec falla: NATURALEZA_* se declaran csv y devuelven xlsx.
  - Formato largo, p. ej. FRONTUR: `AÑO, MES, PAIS_RESIDENCIA, TIPO_VISITANTE, CCAA_DESTINO, VISITANTES` (342 filas/mes).
- Errores: 500 con texto `Invalid parameters in the query string or body.`; 504 intermitentes (timeout 30 s Azure Front Door) → reintentar.
- Frescura (sondeo 2026-10-07, `desde (año)=2024`): la mayoría llega a **2026-06/2026-08** (FRONTUR, EGATUR, EOH, EOAC/EOAP/EOTR, AENA, afiliación, SEPE). Más recientes: calidad del aire, conectividad aérea y vivienda turística privada hasta 2026-09. Las de conectividad aérea "por inicio de viaje" llegan hasta 2026-12 porque recogen viajes futuros. Anuales (CST, naturaleza, DIRCE, cobertura): 2024–2025. Desactualizados: IPC nacional y turismo receptor (2025-12), MUSEO (2022-01), INTENSIDAD_TRAFICO_* (2022-12).
- Filtros obligatorios no marcados en la spec: el servidor responde 500 con mensaje propio (`You must select a value for province!`, `...for ccaa!`, `You must select a year.`) → propagar ese mensaje en la excepción. Casos: IND_RENTABILIDAD_PROVINCIA (Provincia), IPC_CCAA* (CCAA), TURISMO_INTERNO_MUN_MUN (año).
- Rotos a 2026-10-07: IPC_NACIONAL_MEDIA_ANUAL y TURISMO_INTERNO_MUN_MUN (500 incluso con parámetros); BALANZA_DE_PAGOS_SALDO devuelve 0 filas.
- Volumen: hay datasets de ~800k filas desde 2024 (GASTO_TPV_*, TURISMO_*_MUN_PAIS) e INTENSIDAD_TRAFICO_SEMANA completo pesa ~19 MB → aconsejar filtrar por fechas.
- Auth: la spec declara `Ocp-Apim-Subscription-Key` (header) / `subscription-key` (query), pero no hace falta. Soportarla como opcional.

## API pública objetivo
```python
from dataestur import DataesturClient

client = DataesturClient()                    # api_key opcional / env DATAESTUR_API_KEY
client.datasets.list()                        # DataFrame: id, title, category, format, frequency
client.datasets.search("frontur")             # busca en id/título/descripción/categoría
ds = client.datasets.get("FRONTUR")           # con o sin sufijo "_DL"
ds.params                                     # DataFrame: name, kwarg, default, options
ds.options("CCAA de destino")                 # valores admitidos (acepta nombre real o kwarg)
df = ds.download(start="2024-01", end="2024-12", ccaa_de_destino="Canarias")
```
- `start`/`end`: `"YYYY-MM"`, `"YYYY"`, `date`/`datetime`. Datasets anuales ignoran el mes.
- Filtros: kwargs snake_case sin acentos → nombre real; o `filters={"CCAA de destino": ...}`. Validación con sugerencias.
- `tidy=True` (default): columnas snake_case sin acentos **conservando la ñ** (`AÑO`→`año`, `%`→`pct`) y columna `fecha` (1er día del mes) si hay `año`+`mes`. `raw=True` devuelve los bytes.
- Errores: `DatasetNotFoundError` (id desconocido, con sugerencias), `InvalidParameterError` (validación local o 500 de parámetros del servidor, sin reintentar), `APIError` (resto, tras reintentar 5xx/red).

## Decisiones
- Stack: Python ≥3.10, `httpx`, `tenacity`, `pandas`, `openpyxl`. Build: `hatchling`, gestión con `uv`.
- Layout `src/dataestur/`: `client.py`, `catalog.py`, `datasets.py`, `parsing.py`, `exceptions.py`, `data/openapi.json`.
- Catálogo offline: spec empaquetada en `src/dataestur/data/openapi.json`; `scripts/update_catalog.py` la actualiza.
- Tests: `pytest` + `respx` (mocks). Tests contra la API real marcados `@pytest.mark.live`, excluidos por defecto.
- Calidad: `ruff` (lint + format). CI en GitHub Actions (3.10–3.13).
- Docs: `README.md` (EN) y `README.es.md` (ES), enlazados. Docstrings y código en inglés.

## Fuera de alcance (v1)
Cliente async, caché en disco, CLI, pydantic, notebooks. Candidatos a v2 si se necesitan (ver `ROADMAP.md`).

## Comandos
```bash
uv sync                      # instala deps + dev
uv run ruff check . && uv run ruff format --check .
uv run pytest                # tests offline
uv run pytest -m live        # tests contra la API real
uv build
```
