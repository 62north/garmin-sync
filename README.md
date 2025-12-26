# Garmin Activity Sync

This repo contains a small Python CLI that downloads missing Garmin activities as FIT files. Each download is stored as `DESTINATION/YEAR/MONTH/NAME.fit`, where `NAME` combines the local start date, activity name, and Garmin activity ID to keep files unique.

## Setup

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
```

## Usage

```bash
python garminsync.py --username you@example.com --dest /path/to/activities
```

If you omit `--password`, you will be prompted securely. You can also set `GARMIN_USERNAME` and `GARMIN_PASSWORD` environment variables to skip passing credentials each time.

Key options:

- `--dest`: root directory for synced activities (default: `./activities`)
- `--page-size`: number of activities to fetch per API call (default: 100)
- `--max-activities`: limit how many of your newest activities to inspect
- `--dry-run`: show which files are missing without downloading them
- `--verbose`: display additional debug logging

## Behavior

1. Authenticates with Garmin Connect using the `garminconnect` library.
2. Pulls activities in reverse chronological order and computes the target path (`YEAR/MONTH/NAME.fit`) for each entry.
3. Skips any activity whose FIT file already exists at the computed path.
4. Downloads the original activity, extracts the `.fit` file from Garmin's ZIP payload, and writes it under the proper directory hierarchy.

Re-running the CLI is safe—existing files remain untouched, so only new activities are downloaded.
