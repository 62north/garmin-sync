# Repository Guidelines

## Project Structure & Purpose
- `garminsync.py`: Main Python CLI for downloading Garmin Connect activities as FIT files and storing them under `DEST/YEAR/MONTH/NAME.fit`.
- `requirements.txt`: Locked dependency list (currently `garminconnect==0.2.36`). Keep this file in sync with the virtual environment when adding/removing Python packages.
- `README.md`: Usage instructions, setup steps, and option reference. Update whenever CLI flags or behavior change.
- `.venv/` (ignored): Local virtual environment for all Python work; always install dependencies here so global Python stays untouched.
- `node_modules/` and `package*.json`: Provided by Codex CLI harness; no need to modify for Garmin sync tasks.

## Development Workflow & Commands
- Create / refresh venv: `python3 -m venv .venv && . .venv/bin/activate`.
- Install deps: `pip install -r requirements.txt`.
- Update deps after editing `requirements.txt`: `pip install -r requirements.txt` (or `pip install --upgrade <pkg>` followed by locking the file).
- Run tool: `.venv/bin/python garminsync.py --username USER --dest ./activities`.
- Common validation: `garminsync.py --help`, dry-run sync (`... --dry-run --verbose`) before real downloads.
- Credentials should be supplied via `GARMIN_USERNAME/GARMIN_PASSWORD` environment variables or CLI flags—never hardcode them.

## Coding Style & Practices
- Language: Python 3.11+. Use standard library + pinned packages only. Prefer `pathlib`, `argparse`, `logging`, and type hints (PEP 484) throughout.
- Keep modules single-purpose—`garminsync.py` hosts CLI + helpers; if logic grows, factor into dedicated modules under a `garminsync/` package but maintain clear imports.
- Logging: use module-level logger (`LOG`). Info-level for user-facing progress, debug-level for verbose diagnostics. Avoid bare prints except for fatal argument errors.
- File layout constraints: generated FIT paths follow `YYYY/MM/<dd-HHmm>-<sanitized-name>-<activityId>.fit`. Preserve this structure when adjusting naming logic.

## Testing & Verification
- No automated test suite yet. When changing download logic, perform manual runs:
  - `garminsync.py --dry-run` to ensure existing files aren’t touched.
  - `garminsync.py --max-activities N` against a small subset to validate downloads.
- If adding complex helpers, prefer lightweight unit tests using `pytest` (add it to `requirements-dev.txt`) but keep runtime dependencies minimal.

## Security & API Usage
- Authenticate through `garminconnect.Garmin`. Never log raw credentials or tokens.
- Respect Garmin rate limits; paging defaults (100) should remain configurable via `--page-size`.
- Download format must stay `ActivityDownloadFormat.ORIGINAL` so FIT files are retrieved. Continue extracting FIT blobs from Garmin’s ZIP responses.
- Destination directories are user-controlled—always create folders with `mkdir(parents=True, exist_ok=True)` and avoid deleting user data.

## Agent-Specific Notes
- Keep docstrings / README aligned with CLI flags. Whenever you add or rename flags, update `README.md` and this file.
- Do not remove the virtual environment instructions; assume users rely on `.venv`.
- Avoid introducing new top-level tools/frameworks without consulting the user.
- Preserve ASCII-only files unless UTF-8 is already required (current repo is ASCII).
- When unsure how to extend the CLI, ask the user before restructuring; this project is intentionally small and focused.
