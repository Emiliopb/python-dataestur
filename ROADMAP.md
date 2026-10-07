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
- [ ] CI verde en GitHub

## Fase 2 · Cliente HTTP
- [ ] `exceptions.py`: `DataesturError`, `APIError`, `InvalidParameterError`
- [ ] `client.py`: `DataesturClient` (httpx, base_url configurable, User-Agent, `api_key` opcional / `DATAESTUR_API_KEY`, context manager)
- [ ] Reintentos con backoff en 5xx/504/timeout; 500 "Invalid parameters" → `InvalidParameterError` sin reintentar

**Sanity checks**
- [ ] Test respx: 504, 504, 200 → devuelve contenido
- [ ] Test respx: 500 "Invalid parameters" → `InvalidParameterError` y 1 sola llamada
- [ ] Test: la query codifica `desde (año)` correctamente

## Fase 3 · Catálogo
- [ ] Snapshot `src/dataestur/data/openapi.json` + `scripts/update_catalog.py`
- [ ] `catalog.py`: modelo `DatasetSpec` / `ParamSpec` (id, título, descripción, categoría, formato, frecuencia, params, enums, defaults)
- [ ] `client.catalog.refresh()` (descarga la spec viva en memoria)

**Sanity checks**
- [ ] Carga 124 datasets desde el snapshot
- [ ] Frecuencia detectada: mensual / anual / sin fechas (103 mensuales)
- [ ] Formato detectado: 89 xlsx / 35 csv
- [ ] Enums de `FRONTUR_DL` presentes y con `Todos` por defecto

## Fase 4 · Datasets y descarga
- [ ] `DatasetsManager`: `list()`, `search()`, `get()` (con o sin `_DL`, case-insensitive)
- [ ] `Dataset`: `params`, `options()`, `download(start, end, filters=..., **kwargs, tidy, raw)`
- [ ] Mapeo de fechas (`YYYY-MM`, `YYYY`, `date`) y kwargs snake_case → nombre real
- [ ] Validación de filtros con sugerencias (difflib)

**Sanity checks**
- [ ] Tests: `start="2024-03"` → `desde (año)=2024`, `desde (mes)=3`; dataset anual ignora mes
- [ ] Tests: kwarg desconocido o valor fuera de enum → `InvalidParameterError` con sugerencia
- [ ] Live: `get("FRONTUR").download("2025-01", "2025-01")` → 342 filas

## Fase 5 · Parsing
- [ ] `parsing.py`: xlsx/csv por content-type/filename; CSV `;` + latin-1
- [ ] `tidy()`: columnas snake_case sin acentos + columna `date` desde año/mes

**Sanity checks**
- [ ] Fixture xlsx pequeño → dtypes numéricos correctos
- [ ] Fixture csv latin-1 `;` → `año` bien decodificado
- [ ] Live: `DIRCE_EMPRESAS_TURISMO_DL` (csv) devuelve DataFrame no vacío

## Fase 6 · Documentación bilingüe
- [ ] `README.md` (EN): instalación, quickstart, explorar catálogo, descargar, filtros, errores
- [ ] `README.es.md` (ES): misma estructura; enlaces cruzados
- [ ] Ejemplos: FRONTUR, EGATUR, EOH_PROV_DL
- [ ] Docstrings en las clases/métodos públicos

**Sanity checks**
- [ ] Todos los snippets de ambos README ejecutados sin error contra la API real
- [ ] Ambos README con las mismas secciones

## Fase 7 · Release 0.1.0
- [ ] Versión 0.1.0, `CHANGELOG.md`
- [ ] `uv build` genera wheel y sdist con `data/openapi.json` dentro

**Sanity checks**
- [ ] Instalación del wheel en venv limpio + quickstart OK
- [ ] `uv run pytest -m live` OK

## Backlog v2 (solo si hace falta)
- [ ] Caché en disco por URL
- [ ] CLI (`dataestur search/info/download`)
- [ ] Descarga por trozos para rangos largos

---

## Log de sesiones
- 2026-10-07 · Exploración de la API (spec OpenAPI, descargas reales xlsx/csv) y de python-esios; plan aprobado; Fase 0 completada · Siguiente: Fase 1 (scaffolding)
- 2026-10-07 · Fase 1: scaffolding (pyproject, ruff, pytest, CI, MIT); checks locales OK en 3.13 y 3.10; ruff excluye *.md · Siguiente: confirmar CI verde y Fase 2 (cliente HTTP)
- 2026-10-07 · Sondeo de frescura de los 124 datasets (ver CLAUDE.md: fechas, filtros obligatorios, endpoints rotos) · Siguiente: Fase 2 (cliente HTTP)
