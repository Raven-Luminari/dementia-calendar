FROM python:3.11-slim

LABEL org.opencontainers.image.source="https://github.com/Raven-Luminari/demcal" \
      org.opencontainers.image.description="DemCal calendar fetcher that writes events.json atomically for the dementia-friendly display" \
      org.opencontainers.image.licenses="MIT"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TZ=Europe/London \
    DAYS=7 \
    OUT_FILE=/app/events.json \
    INTERVAL=0

# Install tzdata + CA certs so ZoneInfo() and HTTPS requests work reliably in slim images
RUN apt-get update \
    && apt-get install -y --no-install-recommends tzdata ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Keep code in /opt/demcal so bind-mounting /app for events.json never shadows fetch_events.py
WORKDIR /opt/demcal

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY fetch_events.py ./
RUN chmod 0755 /opt/demcal/fetch_events.py \
    && mkdir -p /app

ENTRYPOINT ["python3", "/opt/demcal/fetch_events.py"]
