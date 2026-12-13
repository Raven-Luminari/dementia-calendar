================================================================================
DemCal Fetcher - unRAID Docker & Environment Variable Setup Guide
================================================================================

Image: ghcr.io/raven-luminari/demcal-fetcher:latest
(Note: Docker/GHCR repository names must be strictly lowercase.)


1. REQUIRED & OPTIONAL ENVIRONMENT VARIABLES
--------------------------------------------------------------------------------
Never put your private calendar URL in source code or Git. Configure all
settings using environment variables:

  ICS_URL   (Required) Secret iCalendar (.ics) feed URL.
            Example (Google Calendar):
            Calendar Settings -> Integrate calendar ->
            "Secret address in iCal format"
            https://calendar.google.com/calendar/ical/.../private-.../basic.ics

  TZ        (Optional, default: Europe/London)
            IANA timezone name used to convert event times and calculate
            Today/Tomorrow boundaries.
            Examples: Europe/London, America/New_York, Australia/Sydney
            IMPORTANT: Make sure the tablet/display clock uses the same timezone.

  DAYS      (Optional, default: 7)
            Number of days to include starting from Today (1 to 60).

  OUT_FILE  (Optional, default: /app/events.json)
            Destination path INSIDE the container where events.json is written
            atomically with 0644 permissions.

  INTERVAL  (Optional, default: 0)
            0  = Fetch once and exit (use with cron / unRAID User Scripts).
            30 = Run continuously inside unRAID's Docker tab, refreshing every
                 30 seconds (no cron script needed).


2. GHCR PACKAGE VISIBILITY (BEFORE FIRST PULL)
--------------------------------------------------------------------------------
After the GitHub Action pushes your image for the first time:
  - Option A (Easiest): On GitHub, open the "demcal-fetcher" package under
    Raven-Luminari -> Package settings -> Change visibility to Public.
    (Safe because NO secrets or calendar URLs are stored in the image.)
  - Option B (Keep Private): Create a GitHub Personal Access Token (classic)
    with the `read:packages` scope, then run once in unRAID Terminal:
      echo "YOUR_GITHUB_PAT" | docker login ghcr.io -u Raven-Luminari --password-stdin


3. METHOD A — UNRAID DOCKER TAB (RECOMMENDED GUI SETUP)
--------------------------------------------------------------------------------
This runs DemCal as a managed container in the unRAID Docker UI (using
INTERVAL=30 so you don't need a separate cron job):

  1. Place `index.html` in your web-served folder on unRAID, e.g.:
       /mnt/user/appdata/demcal/www/index.html
  2. In the unRAID WebGUI, go to Docker -> Add Container.
  3. Toggle "Basic View" to "Advanced View" (top right) if you want to set
     extra parameters, or stay in Basic View and fill in:
       Name:       demcal-fetcher
       Repository: ghcr.io/raven-luminari/demcal-fetcher:latest
       Network:    bridge
       Extra Parameters (Advanced View): --restart unless-stopped
  4. Click "+ Add another Path, Port, Variable, Label or Device":

     [Path Mapping]
       Config Type:    Path
       Name:           Web Output Directory
       Container Path: /app
       Host Path:      /mnt/user/appdata/demcal/www
       Access Mode:    Read/Write

     [Variable 1 - ICS_URL]
       Config Type: Variable
       Name:        Calendar ICS URL
       Key:         ICS_URL
       Value:       https://calendar.google.com/calendar/ical/YOUR_ID/private-TOKEN/basic.ics
       (Tip: Do NOT wrap the URL in quotes in the unRAID GUI.)

     [Variable 2 - TZ]
       Config Type: Variable
       Name:        Timezone
       Key:         TZ
       Value:       Europe/London

     [Variable 3 - DAYS]
       Config Type: Variable
       Name:        Days to Fetch
       Key:         DAYS
       Value:       7

     [Variable 4 - OUT_FILE]
       Config Type: Variable
       Name:        Output File Path
       Key:         OUT_FILE
       Value:       /app/events.json

     [Variable 5 - INTERVAL]
       Config Type: Variable
       Name:        Refresh Interval (seconds)
       Key:         INTERVAL
       Value:       30

  5. Click Apply. Check the container logs (click icon -> Logs) to confirm:
       [2026-...] Wrote /app/events.json with N events.


4. METHOD B — UNRAID TERMINAL / USER SCRIPTS (CRON + --env-file)
--------------------------------------------------------------------------------
If you prefer running the container as a one-shot job every 30 seconds via the
unRAID "User Scripts" plugin:

  Step 1: Create the appdata directory and .env file in unRAID Terminal:

    mkdir -p /mnt/user/appdata/demcal/www
    nano /mnt/user/appdata/demcal/.env

  Paste the following (no quotes around values):

    ICS_URL=https://calendar.google.com/calendar/ical/YOUR_ID/private-TOKEN/basic.ics
    TZ=Europe/London
    DAYS=7
    OUT_FILE=/app/events.json
    INTERVAL=0

  Lock down permissions on .env so only root can read your secret calendar URL:

    chmod 600 /mnt/user/appdata/demcal/.env

  Step 2: Pull the image from GHCR:

    docker pull ghcr.io/raven-luminari/demcal-fetcher:latest

  Step 3: Test a single run manually:

    docker run --rm \
      --env-file /mnt/user/appdata/demcal/.env \
      -v /mnt/user/appdata/demcal/www:/app \
      ghcr.io/raven-luminari/demcal-fetcher:latest

  Step 4: Schedule via unRAID "User Scripts" plugin (Custom cron: * * * * *):

    #!/bin/bash
    set -u
    run_fetch() {
      docker run --rm \
        --env-file /mnt/user/appdata/demcal/.env \
        -v /mnt/user/appdata/demcal/www:/app \
        ghcr.io/raven-luminari/demcal-fetcher:latest
    }
    run_fetch
    sleep 30
    run_fetch


5. SERVING INDEX.HTML & EVENTS.JSON
--------------------------------------------------------------------------------
Point your static web server on unRAID (Nginx, SWAG, Caddy, or Apache) to:
  /mnt/user/appdata/demcal/www

That directory should contain:
  - index.html      (static front-end)
  - events.json     (written atomically with 0644 permissions by the fetcher)
  - calendar-icon.png (optional iPad/tablet Home Screen icon)

Verify from unRAID Terminal that events.json is valid and readable:
  ls -la /mnt/user/appdata/demcal/www/events.json
  cat /mnt/user/appdata/demcal/www/events.json


6. TROUBLESHOOTING
--------------------------------------------------------------------------------
- "unauthorized" or "denied" on docker pull:
    Your GHCR package is still Private. Either change it to Public on GitHub
    or run `docker login ghcr.io` on unRAID with a read:packages PAT.
- "can't open file ... fetch_events.py":
    Make sure you are using the updated Dockerfile which stores fetch_events.py
    in /opt/demcal (not /app, which gets hidden by the -v ...:/app mount).
- Times are off by 1 hour (DST mismatch):
    Verify TZ is an IANA name like Europe/London (never GMT+1) and that the
    display tablet's own clock & timezone are set accurately.
- events.json has permission denied in Nginx/Caddy:
    The fetcher explicitly sets chmod 0644 on events.json before atomic replace.
    Ensure the parent directory (/mnt/user/appdata/demcal/www) is 0755 so the
    web server user can traverse into it.
