#!/usr/bin/env python3
"""CLI that downloads missing Garmin activities as FIT files."""

from __future__ import annotations

import argparse
import getpass
import io
import logging
import os
import re
import sys
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Iterable

from garminconnect import (
    Garmin,
    GarminConnectAuthenticationError,
    GarminConnectConnectionError,
    GarminConnectTooManyRequestsError,
)


LOG = logging.getLogger("garminsync")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Download missing Garmin activities and store them as YEAR/MONTH/NAME.fit"
        )
    )
    parser.add_argument(
        "--username",
        default=os.environ.get("GARMIN_USERNAME"),
        help="Garmin/Connect username (or set GARMIN_USERNAME env var)",
    )
    parser.add_argument(
        "--password",
        default=os.environ.get("GARMIN_PASSWORD"),
        help="Garmin/Connect password (or set GARMIN_PASSWORD env var)",
    )
    parser.add_argument(
        "--dest",
        default=Path("activities"),
        type=Path,
        help="Directory to store downloaded FIT files",
    )
    parser.add_argument(
        "--page-size",
        type=int,
        default=100,
        help="Number of activities to fetch per request (max 100)",
    )
    parser.add_argument(
        "--max-activities",
        type=int,
        default=None,
        help="Maximum number of activities to inspect (newest first)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Do not download, just print what would happen",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable debug logging",
    )
    return parser.parse_args()


def slugify(name: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9._-]+", "_", name.strip())
    slug = slug.strip("_")
    return slug or "activity"


def parse_start(activity: dict) -> datetime:
    for key in ("startTimeLocal", "startTimeGMT", "startTimeUTC"):
        value = activity.get(key)
        if not value:
            continue
        value = value.replace("T", " ").replace("Z", "")
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M:%S.%f"):
            try:
                return datetime.strptime(value, fmt)
            except ValueError:
                continue
    # Fall back to UTC now if Garmin does not return any timestamp
    LOG.warning("Activity %s is missing a start time, defaulting to now", activity.get("activityId"))
    return datetime.utcnow()


def compute_path(base: Path, activity: dict) -> Path:
    start = parse_start(activity)
    activity_id = activity.get("activityId")
    filename = f"{start.strftime('%d-%H%M')}-{activity_id}.fit"
    return base / f"{start.year:04d}" / f"{start.month:02d}" / filename


def iter_activities(client: Garmin, page_size: int, max_activities: int | None) -> Iterable[dict]:
    fetched = 0
    start = 0
    while True:
        LOG.debug("Fetching activities %s-%s", start, start + page_size)
        activities = client.get_activities(start, page_size)
        if not activities:
            break
        for activity in activities:
            yield activity
            fetched += 1
            if max_activities is not None and fetched >= max_activities:
                return
        if len(activities) < page_size:
            break
        start += page_size


def extract_fit(content: bytes) -> bytes:
    fileobj = io.BytesIO(content)
    if zipfile.is_zipfile(fileobj):
        fileobj.seek(0)
        with zipfile.ZipFile(fileobj) as archive:
            for member in archive.namelist():
                if member.lower().endswith(".fit"):
                    return archive.read(member)
        raise RuntimeError("Archive did not contain a FIT file")
    return content


def download_missing(
    client: Garmin, destination: Path, page_size: int, max_activities: int | None, dry_run: bool
) -> tuple[int, int]:
    downloaded = 0
    skipped = 0
    for activity in iter_activities(client, page_size, max_activities):
        target = compute_path(destination, activity)
        if target.exists():
            LOG.info("Skipping %s (%s) because %s already exists", activity.get("activityId"), activity.get("activityName"), target)
            skipped += 1
            continue
        LOG.info("Downloading activity %s (%s) -> %s", activity.get("activityId"), activity.get("activityName"), target)
        if dry_run:
            LOG.info("Dry-run enabled: skipping download")
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        data = client.download_activity(activity["activityId"], Garmin.ActivityDownloadFormat.ORIGINAL)
        fit_bytes = extract_fit(data)
        with target.open("wb") as handle:
            handle.write(fit_bytes)
        downloaded += 1
    return downloaded, skipped


def main() -> int:
    args = parse_args()
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO, format="%(message)s")

    username = args.username
    if not username:
        print("Username is required (--username or GARMIN_USERNAME)", file=sys.stderr)
        return 2
    password = args.password or getpass.getpass("Garmin password: ")
    if not password:
        print("Password is required (--password or GARMIN_PASSWORD)", file=sys.stderr)
        return 2
    if args.page_size <= 0 or args.page_size > 100:
        print("--page-size must be between 1 and 100", file=sys.stderr)
        return 2

    destination: Path = args.dest.expanduser().resolve()
    destination.mkdir(parents=True, exist_ok=True)

    client = Garmin(username, password)
    try:
        client.login()
    except GarminConnectAuthenticationError:
        LOG.error("Garmin authentication failed")
        return 1
    except (GarminConnectConnectionError, GarminConnectTooManyRequestsError) as exc:
        LOG.error("Garmin API error: %s", exc)
        return 1

    downloaded, skipped = download_missing(client, destination, args.page_size, args.max_activities, args.dry_run)
    LOG.info("Finished: downloaded %s new activities (%s already present)", downloaded, skipped)
    return 0


if __name__ == "__main__":
    sys.exit(main())
