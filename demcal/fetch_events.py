#!/usr/bin/env python3
"""Fetch an iCalendar (.ics) feed and atomically write events.json for DemCal."""

import json
import os
import signal
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, time as dt_time, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from icalendar import Calendar
from recurring_ical_events import of


def get_config() -> dict:
    ics_url = os.environ.get("ICS_URL", "").strip()
    if not ics_url:
        raise RuntimeError("ICS_URL environment variable is required.")

    parsed = urllib.parse.urlparse(ics_url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise RuntimeError("ICS_URL must be a valid http:// or https:// URL.")

    tz_name = os.environ.get("TZ", "Europe/London").strip() or "Europe/London"
    try:
        tz = ZoneInfo(tz_name)
    except ZoneInfoNotFoundError as exc:
        raise RuntimeError(f"Unknown timezone in TZ: {tz_name!r}") from exc

    try:
        days = int(os.environ.get("DAYS", "7").strip())
    except ValueError as exc:
        raise RuntimeError("DAYS must be an integer.") from exc
    if days < 1 or days > 60:
        raise RuntimeError("DAYS must be between 1 and 60.")

    out_file = os.environ.get("OUT_FILE", "/app/events.json").strip() or "/app/events.json"

    try:
        interval = int(os.environ.get("INTERVAL", "0").strip() or "0")
    except ValueError as exc:
        raise RuntimeError("INTERVAL must be an integer (seconds, 0 for single run).") from exc
    if interval < 0:
        raise RuntimeError("INTERVAL cannot be negative.")

    return {
        "ics_url": ics_url,
        "tz": tz,
        "tz_name": tz_name,
        "days": days,
        "out_file": out_file,
        "interval": interval,
    }


def clean_text(value, default: str = "") -> str:
    if value is None:
        return default
    cleaned = " ".join(str(value).split())
    return cleaned if cleaned else default


def to_local_datetime(dt: datetime, tz: ZoneInfo) -> datetime:
    """Convert an aware datetime to TZ, or localize a floating (naive) datetime to TZ."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=tz)
    return dt.astimezone(tz)


def fetch_raw_ics(ics_url: str, timeout: int = 30) -> bytes:
    req = urllib.request.Request(ics_url, headers={"User-Agent": "DemCal/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            return response.read()
    except urllib.error.HTTPError as exc:
        # Never log ICS_URL because Google Calendar private URLs include a secret token.
        raise RuntimeError(f"Calendar feed HTTP error: {exc.code} {exc.reason}") from None
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Calendar feed network error: {exc.reason}") from None


def parse_events(raw_ics: bytes, tz: ZoneInfo, days: int, now: datetime) -> list[dict]:
    start_date = now.date()
    end_date = start_date + timedelta(days=days)  # exclusive

    window_start = datetime.combine(start_date, dt_time.min, tzinfo=tz)
    window_end = datetime.combine(end_date, dt_time.min, tzinfo=tz)

    cal = Calendar.from_ical(raw_ics)
    items: list[dict] = []

    for event in of(cal).between(window_start, window_end):
        status = clean_text(event.get("STATUS")).upper()
        if status == "CANCELLED":
            continue

        dtstart_prop = event.get("DTSTART")
        if dtstart_prop is None or dtstart_prop.dt is None:
            continue

        summary = clean_text(event.get("SUMMARY"), default="Event")
        location = clean_text(event.get("LOCATION"), default="")
        dtstart = dtstart_prop.dt

        dtend_prop = event.get("DTEND")
        dtend = dtend_prop.dt if (dtend_prop is not None and dtend_prop.dt is not None) else None
        duration_prop = event.get("DURATION")
        duration = duration_prop.dt if (duration_prop is not None and duration_prop.dt is not None) else None

        if isinstance(dtstart, datetime):
            start_local = to_local_datetime(dtstart, tz)
            if isinstance(dtend, datetime):
                end_local = to_local_datetime(dtend, tz)
            elif isinstance(duration, timedelta):
                end_local = start_local + duration
            else:
                end_local = start_local

            event_date = start_local.date()
            if start_date <= event_date < end_date:
                end_sort_time = None
                if end_local > start_local and end_local.date() == event_date:
                    end_sort_time = end_local.hour * 60 + end_local.minute
                elif end_local.date() > event_date:
                    end_sort_time = 24 * 60

                items.append({
                    "date": event_date.strftime("%Y-%m-%d"),
                    "allDay": False,
                    # 24-hour HH:MM matches index.html's formatDisplayTime() and shouldDisplayTodayEvent()
                    "time": start_local.strftime("%H:%M"),
                    "sortTime": start_local.hour * 60 + start_local.minute,
                    "endSortTime": end_sort_time,
                    "title": summary,
                    "location": location,
                })
        elif isinstance(dtstart, date):
            # RFC 5545 DATE values have an exclusive DTEND; expand multi-day events across visible days.
            if isinstance(dtend, date) and not isinstance(dtend, datetime) and dtend > dtstart:
                span_end = dtend
            elif isinstance(duration, timedelta) and duration.days > 0:
                span_end = dtstart + timedelta(days=duration.days)
            else:
                span_end = dtstart + timedelta(days=1)

            cur = max(dtstart, start_date)
            last_exclusive = min(span_end, end_date)
            while cur < last_exclusive:
                items.append({
                    "date": cur.strftime("%Y-%m-%d"),
                    "allDay": True,
                    "time": "",
                    "sortTime": -1,
                    "endSortTime": None,
                    "title": summary,
                    "location": location,
                })
                cur += timedelta(days=1)

    items.sort(key=lambda x: (x["date"], 0 if x["allDay"] else 1, x["sortTime"], x["title"].lower()))
    return items


def write_json_atomic(out_path: str, payload: dict) -> None:
    abs_out = os.path.abspath(out_path)
    target_dir = os.path.dirname(abs_out)
    os.makedirs(target_dir, exist_ok=True)

    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            dir=target_dir,
            prefix=".events.",
            suffix=".tmp",
            delete=False,
            encoding="utf-8",
        ) as tmp:
            tmp_path = tmp.name
            json.dump(payload, tmp, indent=2, ensure_ascii=False)
            tmp.write("\n")
            tmp.flush()
            os.fsync(tmp.fileno())

        os.chmod(tmp_path, 0o644)
        os.replace(tmp_path, abs_out)
        tmp_path = None
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


def run_once(cfg: dict) -> None:
    now = datetime.now(cfg["tz"])
    raw_ics = fetch_raw_ics(cfg["ics_url"])
    items = parse_events(raw_ics, cfg["tz"], cfg["days"], now)

    payload = {
        "generated": now.isoformat(),
        "timezone": cfg["tz_name"],
        "days": cfg["days"],
        "events": items,
    }
    write_json_atomic(cfg["out_file"], payload)
    print(f"[{now.strftime('%Y-%m-%d %H:%M:%S')}] Wrote {cfg['out_file']} with {len(items)} events.", flush=True)


def main() -> int:
    try:
        cfg = get_config()
    except RuntimeError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr, flush=True)
        return 1

    if cfg["interval"] == 0:
        try:
            run_once(cfg)
            return 0
        except Exception as exc:
            print(f"Fetch failed: {exc}", file=sys.stderr, flush=True)
            return 1

    running = True

    def handle_signal(_signum, _frame):
        nonlocal running
        running = False

    signal.signal(signal.SIGTERM, handle_signal)
    signal.signal(signal.SIGINT, handle_signal)

    print(f"Starting DemCal fetcher loop every {cfg['interval']}s (TZ={cfg['tz_name']}, DAYS={cfg['days']}).", flush=True)
    while running:
        try:
            run_once(cfg)
        except Exception as exc:
            print(f"Fetch failed (will retry in {cfg['interval']}s): {exc}", file=sys.stderr, flush=True)

        # Sleep in short increments so SIGTERM exits promptly
        for _ in range(cfg["interval"]):
            if not running:
                break
            time.sleep(1)

    print("DemCal fetcher stopped cleanly.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
