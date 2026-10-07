# Changelog

All notable changes to this project are documented here. Format based on
[Keep a Changelog](https://keepachangelog.com/), versions follow [SemVer](https://semver.org/).

## [0.1.0] - 2026-10-07

First release.

### Added
- `DataesturClient` for the DataEstur API (`API-SEGITTUR-v2`): optional API key
  (`DATAESTUR_API_KEY`), retries with exponential backoff on 5xx/network errors,
  context manager.
- Offline catalog of the 124 datasets from a bundled OpenAPI snapshot, with
  `client.catalog.refresh()` and `scripts/update_catalog.py`.
- `client.datasets.list()`, `.categories()`, `.search()`, `.get()`.
- `Dataset.params`, `.options()`, `.build_params()` and `.download()` with friendly
  periods (`"YYYY-MM"`, `"YYYY"`, dates), kwarg filters, value validation and
  suggestions for typos.
- Parsing of xlsx and csv (latin-1, `;`, decimal `,`) into DataFrames; `tidy`
  output with snake_case columns and a `fecha` column for monthly data.
- Exceptions: `DataesturError`, `APIError`, `InvalidParameterError`,
  `DatasetNotFoundError`.
- Bilingual docs (`README.md`, `README.es.md`) and `scripts/check_readme.py`.
