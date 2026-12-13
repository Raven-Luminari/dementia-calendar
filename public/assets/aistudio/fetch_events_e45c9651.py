#!/usr/bin/env python3
import json
import os
import tempfile
import urllib.request
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from icalendar import Calendar
from recurring_ical_events import of

ICS_URL = os.environ.get("ICS_URL", "").strip()
TZ = ZoneInfo(os.environ.get("TZ", "Europe/London"))
DAYS = int(os.environ.get("DAYS", "7"))
OUT = os.environ.get("OUT_FILE", "/app/events.json")

if not ICS_URL:
    raise RuntimeError("ICS_URL environment variable is required.")

now = datetime.now(TZ)
start_date = now.date()
end_date = start_date + timedelta(days=DAYS)

req = urllib.request.Request(ICS_URL, headers={"User-Agent": "DemCal/1.0"})
with urllib.request.urlopen(req, timeout=30) as response:
    raw_ics = response.read()

cal = Calendar.from_ical(raw_ics)
items = []

for event in of(cal).between(start_date, end_date):
    summary = str(event.get("SUMMARY", "Event"))
    location = str(event.get("LOCATION", "")) if event.get("LOCATION") else ""
    dtstart = event.get("DTSTART").dt

    if isinstance(dtstart, datetime):
        event_dt = dtstart.astimezone(TZ)
        date_str = event_dt.strftime("%Y-%m-%d")
        hour = event_dt.hour % 12
        hour = 12 if hour == 0 else hour
        time_str = f"{hour}:{event_dt.strftime('%M')} {event_dt.strftime('%p').lower()}"
        sort_time = event_dt.hour * 60 + event_dt.minute
        is_all_day = False
    else:
        date_str = dtstart.strftime("%Y-%m-%d")
        time_str = "All day"
        sort_time = -1
        is_all_day = True

    items.append({
        "date": date_str,
        "allDay": is_all_day,
        "time": time_str,
        "sortTime": sort_time,
        "title": summary,
        "location": location,
    })

items.sort(key=lambda x: (x["date"], 0 if x["allDay"] else 1, x["sortTime"], x["title"]))

payload = {
    "generated": now.isoformat(),
    "days": DAYS,
    "events": items,
}

target_dir = os.path.dirname(os.path.abspath(OUT))
os.makedirs(target_dir, exist_ok=True)

with tempfile.NamedTemporaryFile("w", dir=target_dir, delete=False, encoding="utf-8") as tmp:
    json.dump(payload, tmp, indent=2)
    tmp_path = tmp.name

os.chmod(tmp_path, 0o644)
os.replace(tmp_path, OUT)
print(f"Wrote {OUT} with {len(items)} events.")
