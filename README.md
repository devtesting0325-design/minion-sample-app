# stockroom

A small inventory library and command-line tool for a stock room: products, stock levels,
receiving and shipping, low-stock reports, and JSON storage.

This is the **sample pilot application for minion-pipeline M0**. It stands in for a real team
repository.

## Development

```bash
uv sync
uv run pytest
uv run python -m stockroom --file inventory.json low-stock
```

## Layout

| Path | Contents |
|---|---|
| `src/stockroom/models.py` | `Product` (pydantic model) |
| `src/stockroom/inventory.py` | `Inventory`: products and on-hand quantities |
| `src/stockroom/reports.py` | Low-stock report |
| `src/stockroom/storage.py` | JSON save/load (format version 1) |
| `src/stockroom/__main__.py` | CLI (`python -m stockroom`) |
| `tests/` | pytest suite |
