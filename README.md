# homeserver

Single source of truth for all home services, across hosts. Config in Git;
data volumes and secrets are git-ignored.

## Layout

```
homeserver/
├── README.md
├── .env.example           # not yet: shared env template
├── .gitignore
├── immich/                # photos server (this host)
│   ├── docker-compose.yml
│   ├── hwaccel.transcoding.yml
│   ├── .env               # git-ignored (DB password)
│   ├── nginx/immich.conf
│   ├── library/           # uploads (git-ignored, created by migration)
│   └── postgres/          # DB data (git-ignored, created by migration)
├── uptime-kuma/           # monitoring (this host)
│   └── docker-compose.yml # UI on :3001, data in ./data (git-ignored)
├── pi/                    # Raspberry Pi host
│   └── pihole/            # DNS + ad blocking + local DNS records
│       ├── docker-compose.yml
│       ├── .env.example
│       └── README.md
└── docs/
    └── HOMESERVER.md      # private planning notes, git-ignored
```

Rules:

- One Compose stack per service, one directory each. Stacks that run on the Pi
  live under `pi/`.
- All config in Git. Data volumes git-ignored; secrets in per-stack `.env`
  (git-ignored).
- Adding a service = copy a stack dir, edit, `docker compose up -d`.

## Current state

- **This host:** laptop (Zbook) running Docker — Immich + Uptime-Kuma.
  Static IP `192.168.178.10/24` on Wi-Fi `wlp2s0` (`ipv4.method manual`),
  DNS pinned to the Pi-hole (`192.168.178.11`).
- **Router:** ISP router at `192.168.178.1` — acts as gateway only; its DHCP
  is **disabled** (any "static IP"/reservation entries in it are inert).
- **DHCP + DNS:** Pi-hole on the Pi serves DHCP for the whole LAN and hands
  itself out as DNS; local DNS record `photos.davidhappel.nl → 192.168.178.10`.
  Cutover notes, static-IP details and gotchas in `pi/pihole/README.md`.
- **Raspberry Pi:** Pi 4B, Ethernet, static `192.168.178.11/24` via
  `/etc/netplan/` — runs Pi-hole in Docker with `network_mode: host`
  (required for DHCP; see `pi/pihole/README.md`).
- **Immich:** running from `immich/` here; nginx reverse proxy on :80/:443,
  Let's Encrypt cert for `photos.davidhappel.nl`, certbot renew loop
- **Uptime-Kuma:** monitors Immich (hostname + LAN direct-IP), Pi-hole web UI
  and DNS, router; monitors are managed via `scripts/kuma-monitors.py`.

## Running & updating services

All stacks run via Docker Compose from their own directory — always `cd`
into the stack dir first so `.env` and relative paths resolve.

### This host (laptop)

```sh
cd ~/homeserver/immich          # or ~/homeserver/uptime-kuma

docker compose up -d            # start / apply changes
docker compose ps               # status + health
docker compose logs -f --tail=100
docker compose down             # stop (named volumes are kept)
```

### Updating a service

```sh
cd ~/homeserver/immich
docker compose pull             # fetch new images
docker compose up -d            # recreate only changed containers
docker image prune -f           # optional: drop old dangling images
```

Check `docker compose ps` afterwards — every service should show
`(healthy)`. For Immich specifically, verify the API after an update:

```sh
curl -s http://localhost/api/server/version
```

The database image in `immich/docker-compose.yml` is pinned to a specific
Postgres/vectorchord version on purpose — only change it when the Immich
release notes say so, and back up `postgres/` first (DB migrations run
automatically on first start after an update).

### After editing nginx config

```sh
cd ~/homeserver/immich && docker compose restart immich-proxy
```

(Required — a plain `nginx -s reload` inside the container is not enough,
see Conventions below.)

### Pi-hole (Raspberry Pi)

The stack is managed on the Pi, not from the laptop. Full first-deploy steps
are in `pi/pihole/README.md`; after that, on the Pi:

```sh
cd ~/pihole
docker compose pull && docker compose up -d
```

### TLS (Immich, this host)

Certbot renews automatically in the background (12-hour loop). Only needed
once, or after wiping the `letsencrypt` volume (from `immich/`):

```sh
docker compose run --rm certbot certonly --webroot -w /var/www/certbot --email you@example.com --agree-tos --no-eff-email -d photos.davidhappel.nl
```

## Conventions

- nginx config is a single-file bind mount: after edits run
  `docker compose restart immich-proxy` (plain reload is not enough).
- `.env` files contain secrets — never commit. `.env.example` is the template.

## TODO

- [x] Move stacks into this repo layout; init git
- [x] Deploy Pi-hole on the Pi (see pi/pihole/README.md)
- [x] Router swap: new ISP router at `192.168.178.1`; DHCP + DNS moved to
      Pi-hole, both servers static (.10 laptop, .11 Pi)
- [ ] Install Dockge (manages these same compose files)
- [x] Add Uptime-Kuma (monitors Immich, Pi-hole, router)
- [ ] Add restic backup job (uploads, pg_dump, this repo)
- [ ] Later: DDNS + port forwarding; Caddy/Traefik if service count grows
