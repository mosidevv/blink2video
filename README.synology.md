# Synology deployment for `mosilife`

Target: Synology DS1520+ (`linux/amd64`), DSM Container Manager, Docker 24.

## What this variant changes

- Runs `blink2video start`, not `serve`, so monitoring, USB/cloud downloads and archive assembly actually run.
- Runs without root privileges, with all Linux capabilities dropped and a read-only root filesystem.
- Requires dashboard authentication and reads its password from a mounted secret file.
- Adds a health endpoint/check, bounded logs, PID/memory limits, reduced CPU scheduling weight and deterministic Python dependencies.
- Keeps credentials and registry data under `/volume1/docker`, while large video archives live under `/volume1/media/surveillance/blink`.
- Disables desktop-only controls such as autostart, folder picking, self-update and the Stop button when containerised.

## Prepare the host

Run over SSH as an account allowed to use Docker. Verify the IDs before copying `.env.example`:

```sh
id mosi
mkdir -p /volume1/docker/blink2video/{source,data}
mkdir -p /volume1/media/surveillance/blink/{raw,normalized,excluded,daily,weekly,monthly}
```

Clone this maintained branch into `/volume1/docker/blink2video/source`, then:

```sh
cd /volume1/docker/blink2video/source
cp .env.example .env
mkdir -m 700 -p secrets
umask 077
openssl rand -base64 30 > secrets/web_password
```

Save the generated dashboard password in Bitwarden. Set `BLINK_HUB` in `.env` to the exact Blink Sync Module system name shown by the account (for example, `Little Falls (Outdoor)`). Do not commit `.env` or `secrets/`.

Make the mounted directories writable by the verified `PUID:PGID`, then build and start:

```sh
docker compose build --pull
docker compose up -d
docker compose ps
docker compose logs --tail=100 blink2video
```

Open `http://192.168.68.88:8765`, authenticate with the dashboard username/password, then complete the Blink login and 2FA flow.

## Exposure policy

Port 8765 is for the private LAN only. Do not add a router forward. Do not add a public `mostlyworking.fyi` reverse-proxy hostname until HTTPS access and an additional access-control decision have been reviewed.

## Updates

The in-app updater is intentionally disabled in Docker. Update by pulling the maintained branch, rebuilding, and recreating the container:

```sh
git pull --ff-only
docker compose build --pull
docker compose up -d --force-recreate
docker image prune
```

Do not prune the previous image until the replacement has passed its validation window.
