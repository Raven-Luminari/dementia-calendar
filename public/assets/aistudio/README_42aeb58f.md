# DemCal (Dementia Calendar)

A high-contrast, low-clutter day clock and calendar display designed for dementia orientation on tablets, laptops, and phones.

## Architecture

- **Front-end (`index.html`):** Static HTML/CSS/JS display that renders the live clock, a prominent "Today" panel, and upcoming days, polling `./events.json` every 30 seconds.
- **Fetcher container (`Dockerfile`, `fetch_events.py`, `requirements.txt`):** Python 3.11 container using `icalendar` and `recurring-ical-events` to fetch a calendar feed over HTTP(S) and atomically write `events.json` with `0644` permissions.
- **Scheduler:** A wrapper script invoked via cron once per minute (running immediately, sleeping 30 seconds, and running again) to keep `events.json` updated roughly every 30 seconds.

## Configuration

Copy `.env.example` to `.env` (never commit `.env` or `events.json`):

```env
ICS_URL=https://calendar.google.com/calendar/ical/YOUR_CALENDAR_ID/private-YOUR_TOKEN/basic.ics
TZ=Europe/London
DAYS=7
OUT_FILE=/app/events.json
```

## Build & Run

```bash
docker build -t dementia-calendar-fetcher:latest .

docker run --rm \
  --env-file .env \
  -v "$(pwd)":/app \
  dementia-calendar-fetcher:latest
```
