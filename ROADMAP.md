# ROADMAP — python-dataestur

Estado vivo del proyecto. Reglas en `CLAUDE.md`:
- Seguir por el **primer ítem sin marcar**.
- Marcar `- [x]` solo cuando pasan los **sanity checks** de la fase.
- Añadir una línea al **Log de sesiones** al cerrar cada fase/sesión.
- Nuevas necesidades → ítems nuevos (no reescribir fases cerradas).

---

## Fase 0 · Contexto del proyecto
- [x] `CLAUDE.md` con objetivo, hechos de la API, decisiones y reglas de trabajo
- [x] `ROADMAP.md` con fases, sanity checks y log

**Sanity checks**
- [x] Ambos ficheros existen en la raíz y están commiteados

## Fase 1 · Scaffolding
- [x] `pyproject.toml` (hatchling, deps, grupo dev: pytest, respx, ruff)
- [x] Paquete `src/dataestur/__init__.py` con `__version__`
- [x] Config de ruff y pytest (marker `live` excluido por defecto)
- [x] `.gitignore`, `LICENSE` (MIT)
- [x] CI `.github/workflows/ci.yml` (ruff + pytest, Python 3.10–3.13)

**Sanity checks**
- [x] `uv sync` sin errores
- [x] `uv run ruff check . && uv run ruff format --check .` OK
- [x] `uv run pytest` OK (test de humo: `import dataestur`)
- [x] CI verde en GitHub

## Fase 2 · Cliente HTTP
- [x] `exceptions.py`: `DataesturError`, `APIError`, `InvalidParameterError`
- [x] `client.py`: `DataesturClient` (httpx, base_url configurable, User-Agent, `api_key` opcional / `DATAESTUR_API_KEY`, context manager)
- [x] Reintentos con backoff en 5xx/504/timeout; 500 "Invalid parameters" → `InvalidParameterError` sin reintentar

**Sanity checks**
- [x] Test respx: 504, 504, 200 → devuelve contenido
- [x] Test respx: 500 "Invalid parameters" → `InvalidParameterError` y 1 sola llamada
- [x] Test: la query codifica `desde (año)` correctamente

## Fase 3 · Catálogo
- [x] Snapshot `src/dataestur/data/openapi.json` + `scripts/update_catalog.py`
- [x] `catalog.py`: modelo `DatasetSpec` / `ParamSpec` (id, título, descripción, categoría, formato, frecuencia, params, enums, defaults)
- [x] `client.catalog.refresh()` (descarga la spec viva en memoria)

**Sanity checks**
- [x] Carga 124 datasets desde el snapshot
- [x] Frecuencia detectada: mensual / anual / sin fechas (103 mensuales)
- [x] Formato detectado: 89 xlsx / 35 csv
- [x] Enums de `FRONTUR_DL` presentes y con `Todos` por defecto

## Fase 4 · Datasets y descarga
- [x] `DatasetsManager`: `list()`, `search()`, `get()` (con o sin `_DL`, case-insensitive)
- [x] `Dataset`: `params`, `options()`, `download(start, end, filters=..., **kwargs, tidy, raw)`
- [x] Mapeo de fechas (`YYYY-MM`, `YYYY`, `date`) y kwargs snake_case → nombre real
- [x] Validación de filtros con sugerencias (difflib)

**Sanity checks**
- [x] Tests: `start="2024-03"` → `desde (año)=2024`, `desde (mes)=3`; dataset anual ignora mes
- [x] Tests: kwarg desconocido o valor fuera de enum → `InvalidParameterError` con sugerencia
- [x] Live: `get("FRONTUR").download("2025-01", "2025-01")` → 342 filas (`pytest -m live`)

## Fase 5 · Parsing
- [x] `parsing.py`: xlsx/csv por content-type/filename; CSV `;` + latin-1
- [x] `tidy()`: columnas snake_case sin acentos + columna `date` desde año/mes

**Sanity checks**
- [x] Fixture xlsx pequeño → dtypes numéricos correctos
- [x] Fixture csv latin-1 `;` → `año` bien decodificado
- [x] Live: `DIRCE_EMPRESAS_TURISMO_DL` (csv) devuelve DataFrame no vacío

## Fase 6 · Documentación bilingüe
- [x] `README.md` (EN): instalación, quickstart, explorar catálogo, descargar, filtros, errores
- [x] `README.es.md` (ES): misma estructura; enlaces cruzados
- [x] Ejemplos: FRONTUR, EGATUR, EOH_PROV_DL
- [x] Docstrings en las clases/métodos públicos

**Sanity checks**
- [x] Todos los snippets de ambos README ejecutados sin error contra la API real (`scripts/check_readme.py`: 10+10 snippets OK)
- [x] Ambos README con las mismas secciones (18 encabezados, 10 bloques python)

## Fase 7 · Release 0.1.0
- [x] Versión 0.1.0, `CHANGELOG.md`
- [x] `uv build` genera wheel y sdist con `data/openapi.json` dentro
- [ ] Tag `v0.1.0` y publicación en PyPI (requiere cuenta/token del autor; pendiente de decisión)

**Sanity checks**
- [x] Instalación del wheel en venv limpio + quickstart OK (Python 3.10 y 3.13)
- [x] `uv run pytest -m live` OK

## Backlog v2 (solo si hace falta)
- [ ] Caché en disco por URL
- [ ] CLI (`dataestur search/info/download`)
- [ ] Descarga por trozos para rangos largos

---

## Log de sesiones
- 2026-10-07 · Exploración de la API (spec OpenAPI, descargas reales xlsx/csv) y de python-esios; plan aprobado; Fase 0 completada · Siguiente: Fase 1 (scaffolding)
- 2026-10-07 · Fase 1: scaffolding (pyproject, ruff, pytest, CI, MIT); checks locales OK en 3.13 y 3.10; ruff excluye *.md · Siguiente: confirmar CI verde y Fase 2 (cliente HTTP)
- 2026-10-07 · Sondeo de frescura de los 124 datasets (ver CLAUDE.md: fechas, filtros obligatorios, endpoints rotos) · Siguiente: Fase 2 (cliente HTTP)
- 2026-10-07 · Fases 2–5: client (reintentos tenacity, errores 500 de parámetros), catalog (spec empaquetada, refresh), datasets (list/search/get/params/options/download con validación y sugerencias), parsing (xlsx/csv latin-1 `;` `,`, tidy+fecha). 43 tests offline (3.10 y 3.13) + 5 live OK · Siguiente: Fase 6 (docs bilingües)
- 2026-10-07 · Fase 6: README.md (EN) + README.es.md (ES) con la misma estructura; `scripts/check_readme.py` ejecuta todos los snippets en vivo (OK) y compara la estructura; ejemplos FRONTUR/EGATUR/EOH_PROV devuelven datos; docstrings completos (ruff D1 OK) · Siguiente: Fase 7 (release 0.1.0)
- 2026-10-07 · Fase 7: versión 0.1.0, CHANGELOG, `uv build` (wheel+sdist con openapi.json); wheel en venv limpio 3.10/3.13 OK; checks finales: ruff OK, 43 offline (3.10/3.13), 5 live, 21/21 README OK · Siguiente: decidir tag/PyPI o backlog v2
