export interface ReviewFinding {
  id: string;
  file: string;
  severity: 'critical' | 'major' | 'improvement';
  title: string;
  issue: string;
  fix: string;
}

export const REVIEW_FINDINGS: ReviewFinding[] = [
  {
    id: 'time-format-mismatch',
    file: 'fetch_events.py + index.html',
    severity: 'critical',
    title: '12h vs 24h time mismatch broke Today 2-hour past-event hiding',
    issue:
      'fetch_events.py emitted 12-hour strings ("2:15 pm"), while index.html expected 24-hour "HH:MM" (/^(\\d{1,2}):(\\d{2})$/) in shouldDisplayTodayEvent(). Because the regex never matched, past events on Today never disappeared after 2 hours.',
    fix:
      'Emit 24-hour "HH:MM" (plus sortTime & endSortTime) in fetch_events.py and compute Today visibility directly from sortTime/endSortTime in index.html so ongoing long visits stay visible until finished.',
  },
  {
    id: 'ghcr-lowercase',
    file: '.github/workflows/ghcr.yml',
    severity: 'critical',
    title: 'GHCR rejects uppercase repository names',
    issue:
      'Docker/OCI registries require strictly lowercase paths. Pushing to ghcr.io/Raven-Luminari/demcal-fetcher fails with "invalid reference format: repository name must be lowercase".',
    fix:
      'Use ghcr.io/raven-luminari/demcal-fetcher in the GitHub Actions workflow, docker pull, and docker run commands.',
  },
  {
    id: 'bind-mount-shadowing',
    file: 'Dockerfile',
    severity: 'critical',
    title: 'Dockerfile was missing; placing code in /app would be shadowed by -v ...:/app',
    issue:
      'Your README mounts the host folder to /app (-v "$(pwd)":/app). If fetch_events.py lives inside /app in the image, mounting /app hides the script and breaks the container.',
    fix:
      'Created a production Dockerfile that installs fetch_events.py in /opt/demcal/fetch_events.py while keeping OUT_FILE=/app/events.json, and installs tzdata + ca-certificates so ZoneInfo() works in python:3.11-slim.',
  },
  {
    id: 'multiday-allday',
    file: 'fetch_events.py',
    severity: 'major',
    title: 'Multi-day all-day events vanished after their start date',
    issue:
      'An all-day event starting yesterday and spanning 3 days (e.g., Family Visit) emitted only yesterday\'s start date, which index.html discarded—making the ongoing event disappear from Today and Tomorrow.',
    fix:
      'Expand RFC 5545 DATE ranges (respecting exclusive DTEND and DURATION) across every visible day clamped to [start_date, end_date).',
  },
  {
    id: 'floating-naive-dt',
    file: 'fetch_events.py',
    severity: 'major',
    title: 'Floating (naive) datetimes shifted to UTC on .astimezone(TZ)',
    issue:
      'Calling dtstart.astimezone(TZ) on a timezone-naive DTSTART treats it as container OS time (typically UTC) instead of the configured TZ.',
    fix:
      'Localize naive datetimes with dtstart.replace(tzinfo=TZ) and convert aware datetimes with dtstart.astimezone(TZ); pass TZ-aware bounds to recurring-ical-events.',
  },
  {
    id: 'cancelled-and-missing-dtstart',
    file: 'fetch_events.py',
    severity: 'major',
    title: 'Cancelled recurring overrides & malformed VEVENTs',
    issue:
      'Recurring exceptions with STATUS:CANCELLED were still rendered, and a VEVENT missing DTSTART caused an unhandled AttributeError.',
    fix:
      'Skip STATUS:CANCELLED entries, guard missing DTSTART, sanitize whitespace, and prevent secret ICS_URL tokens from appearing in HTTP/network error logs.',
  },
  {
    id: 'atomic-fsync-cleanup',
    file: 'fetch_events.py',
    severity: 'improvement',
    title: 'Atomic write temp-file cleanup & fsync durability',
    issue:
      'On write failure, tempfile(delete=False) left orphaned temp files behind; without fsync(), sudden power loss could leave an empty events.json.',
    fix:
      'Flush + os.fsync() before chmod(0o644) and os.replace(), with a finally block that removes orphaned temp files on error.',
  },
  {
    id: 'midnight-hourcycle-and-stale-timer',
    file: 'index.html',
    severity: 'major',
    title: 'Midnight "0:30 am" bug & broken 30s auto-close timer after refresh',
    issue:
      'Chromium en-GB with hour12: true formats midnight as "0:30 am" unless hourCycle: "h12" is set. Also, toggleRestOfWeek() captured DOM nodes that were replaced on the 30s innerHTML refresh, preventing the drawer from auto-closing on time.',
    fix:
      'Use hourCycle: "h12", re-query #restOfWeekCard/#toggleWeekBtn on timeout, honour payload.days dynamically, and keep the last valid schedule visible across brief network blips (alerting after 3 failed polls).',
  },
  {
    id: 'tzdata-pin',
    file: 'requirements.txt',
    severity: 'improvement',
    title: 'Pin tzdata for portable IANA timezone support',
    issue:
      'Minimal Python images and some local virtualenvs lack system /usr/share/zoneinfo files, causing ZoneInfoNotFoundError.',
    fix:
      'Added tzdata==2026.6 (satisfying icalendar\'s tzdata>=2025.3 requirement) and upgraded to patched icalendar==7.3.3 / recurring-ical-events==3.10.3 alongside OS tzdata in Dockerfile.',
  },
];
