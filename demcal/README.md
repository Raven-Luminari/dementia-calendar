# DemCal (Dementia Calendar)

A high-contrast, low-clutter day clock and 7-day calendar display designed for dementia orientation on tablets, laptops, and phones.

## Architecture

- **Front-end (`index.html`):** Static HTML/CSS/JS display rendering a live clock, a prominent "Today" panel, "Tomorrow", and an auto-collapsing "Rest of the Week" drawer, polling `./events.json` every 30 seconds.
- **Fetcher container (`Dockerfile`, `fetch_events.py`, `requirements.txt`):** Python 3.11 container using `icalendar` and `recurring-ical-events` to fetch an iCalendar (`.ics`) feed over HTTP(S) and atomically write `events.json` with `0644` permissions.
- **Publishing (`.github/workflows/ghcr.yml`):** Builds and pushes multi-arch (`linux/amd64`, `linux/arm64`) images to `ghcr.io/raven-luminari/demcal-fetcher` on pushes to `main` and version tags (`v*.*.*`).

## Configuration

Copy `.env.example` to `.env` (never commit `.env` or `events.json`):

```env
ICS_URL=https://calendar.google.com/calendar/ical/YOUR_CALENDAR_ID/private-YOUR_SECRET_TOKEN/basic.ics
TZ=Europe/London
DAYS=7
OUT_FILE=/app/events.json
INTERVAL=0
```

## Pull & Run (unRAID / Docker)

```bash
docker pull ghcr.io/raven-luminari/demcal-fetcher:latest

# Single run (for cron / unRAID User Scripts)
docker run --rm \
  --env-file /mnt/user/appdata/demcal/.env \
  -v /mnt/user/appdata/demcal/www:/app \
  ghcr.io/raven-luminari/demcal-fetcher:latest
```
## Update index.html

```bash
must be manually copied to /mnt/user/appdata/demcal/
```

See `help.txt` for full unRAID Docker GUI and User Scripts setup instructions.
