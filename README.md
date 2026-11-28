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

- **This host:** laptop running Docker (Wi-Fi `wlp2s0`, `192.168.1.115/24`, dynamic lease)
- **Router:** Zyxel at `192.168.1.1` (no local DNS records — Pi-hole takes that role)
- **Immich:** running from `immich/` here; nginx reverse proxy on :80/:443,
  Let's Encrypt cert for `photos.davidhappel.nl`, certbot renew loop
- **Pi:** Pi-hole stack under `pi/pihole/`, not yet deployed

## Conventions

- nginx config is a single-file bind mount: after edits run
  `docker compose restart immich-proxy` (plain reload is not enough).
- `.env` files contain secrets — never commit. `.env.example` is the template.
- Certbot one-time run (from `immich/`):
  `docker compose run --rm certbot certonly --webroot -w /var/www/certbot --email you@example.com --agree-tos --no-eff-email -d photos.davidhappel.nl`

## TODO

- [x] Move stacks into this repo layout; init git
- [ ] Deploy Pi-hole on the Pi (see pi/pihole/README.md)
- [ ] DHCP reservation for the laptop in the Zyxel
- [ ] Install Dockge (manages these same compose files)
- [x] Add Uptime-Kuma (monitors Immich, Pi-hole)
- [ ] Add restic backup job (uploads, pg_dump, this repo)
- [ ] Later: DDNS + port forwarding; Caddy/Traefik if service count grows
