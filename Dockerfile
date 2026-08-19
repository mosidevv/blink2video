FROM python:3.12-slim@sha256:2c941e860699f878900b0edc2403613c234d4b32eda3cc9fa7036991a2a63c4a

# Le ffmpeg de Debian inclut drawtext/libfreetype, indispensable à
# l'horodatage. Le compte applicatif n'a aucun droit root à l'exécution.
RUN apt-get update -qq \
    && apt-get install -y -qq --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 1000 blink \
    && useradd --uid 1000 --gid blink --no-create-home --shell /usr/sbin/nologin blink

WORKDIR /app
COPY requirements.lock .
RUN pip install --no-cache-dir --require-hashes -r requirements.lock

COPY --chown=blink:blink . .
RUN mkdir -p /data && chown blink:blink /data

ENV BLINK_HOME=/data \
    BLINK_BIND=0.0.0.0 \
    BLINK_CONTAINER=1 \
    BLINK_REQUIRE_WEB_AUTH=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
VOLUME /data

USER blink:blink
EXPOSE 8765
STOPSIGNAL SIGTERM
HEALTHCHECK --interval=30s --timeout=5s --start-period=90s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8765/api/health', timeout=3).read()"

# "serve" seul ne télécharge ni ne fusionne. "start" supervise le tableau de
# bord, les alertes, les deux sources de clips et les archives périodiques.
CMD ["python", "-u", "blink2video.py", "start"]
