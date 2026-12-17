# Team Engine (`worker/engine.py`)

A background worker for the Trader's Workbook Team Portal. On working days (Monday to Friday), it drafts work for tasks marked `auto=yes` in `data/tasks.csv`, saves each draft to the portal for CEO review, and revises drafts when the CEO sets `Changes requested` with a review note.

## Configuration

Set `ANTHROPIC_API_KEY` in `.env` (for local use) or in your hosting provider's secret environment variables (or `/etc/tw-portal/engine.env` on a VPS). Never commit API keys to source control.

Key environment variables:
- `ANTHROPIC_API_KEY`: Required when running live cycles.
- `TW_MODEL`: Anthropic model identifier (default: `claude-sonnet-4-20250514`).
- `TW_MAX_TASKS_PER_DAY`: Max drafts per day (default: `6`).
- `TW_DAILY_TOKEN_CAP`: Daily input + output token cap (default: `150000`).
- `TW_MAX_OUTPUT_TOKENS`: Max tokens per response (default: `3500`).
- `TW_MAX_PER_CYCLE`: Drafts per cycle (default: `2`).
- `TW_ENGINE_INTERVAL_MIN`: Poll interval in minutes (default: `30`).
- `TW_WORK_START`, `TW_WORK_END`: Working hours (default: `9` to `18`).

## Running Locally

Dry run (no API calls):

```bash
python engine.py --dry-run
```

Single cycle:

```bash
python engine.py --once
```

Continuous mode:

- Windows: double-click `start-engine.bat`
- CLI: `python -m worker.engine` (or `python engine.py`)

Pause or resume anytime from the portal's **Today** page (Admin/CEO account) or by creating/removing `data/STOP`.
