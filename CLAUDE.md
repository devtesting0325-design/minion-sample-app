# stockroom: guidance for contributors

- Python 3.12, src layout (`src/stockroom/`). Dependencies are managed with uv; `uv.lock` is
  committed.
- Run the tests with `uv run pytest`. The pytest config adds `src` to the import path, so the
  package doesn't need to be installed.
- Keep the public API in `stockroom/__init__.py` small and stable.
- Errors: raise a subclass of `StockroomError` (in `errors.py`) for domain errors, and
  `ValueError` for invalid arguments. The CLI turns both into `error: ...` on stderr with exit code 1.
- Money is `Decimal` with two decimal places. Never use floats for prices.
- Every behaviour change needs tests in `tests/`. Use the shared `inventory` fixture from
  `tests/conftest.py` where it fits.
- The JSON storage format is versioned (`FORMAT_VERSION` in `storage.py`). Files written by
  earlier releases must keep loading.
