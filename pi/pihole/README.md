# Pi-hole on the Raspberry Pi

One stack directory, same convention as the other hosts: config in Git, data volumes ignored.

## OS choice

**Pi hardware:** Raspberry Pi 4B. No USB flashing on the 4B — write the OS
to the microSD with a card reader (or the laptop's SD slot + microSD
adapter), using Raspberry Pi Imager: choose *Raspberry Pi OS Lite (64-bit)*,
and in the OS customization set hostname, enable SSH, and paste your SSH
public key so the Pi is reachable headless on first boot.

Use **Raspberry Pi OS Lite (64-bit)** — plain Debian without a desktop.
It matches this repo's workflow (git clone, Docker Compose, `.env` files),
and every selfhosted image we might add runs on it. DietPi is a fine lighter
alternative for older Pis; skip Ubuntu Server (snap noise) and desktop
variants.

Run Pi-hole in Docker (this compose), not via the bare-metal installer —
the standalone install assumes it owns the whole box, which doesn't work
once other services share the Pi.

## Port 53 gotcha (do this before first start)

Debian-based systems run `systemd-resolved`, which listens on
`127.0.0.53:53` and blocks Pi-hole's DNS bind. On the Pi:

```sh
sudo sed -i 's/^#\?DNSStubListener=.*/DNSStubListener=no/' /etc/systemd/resolved.conf
sudo systemctl restart systemd-resolved
```

If Pi-hole's container starts but DNS doesn't answer, this is why.

## First deploy

```sh
scp -r pi/pihole pi:/home/<user>/pihole
ssh pi
cd pihole
cp .env.example .env && vim .env        # set PIHOLE_PASSWORD
docker compose up -d
```

## Then point the network at it

1. Reserve the Pi's IP (`.11`) in the Zyxel router — make sure the entry is
   **enabled** (disabled reservations are silently ignored), and that the
   DHCP pool includes `.11`.
2. Set the DNS server handed out by the router's DHCP to the Pi's IP.
   (The Zyxel has no local DNS records — Pi-hole now fills that gap:
   add local records under *Local DNS → DNS records*, e.g.
   `photos.davidhappel.nl → 192.168.1.10`.)
3. Keep a fallback: note the router IP (192.168.1.1) and a public resolver
   (1.1.1.1) somewhere reachable offline. If the Pi is down, name resolution
   for the whole LAN dies with it.

## Files

- `docker-compose.yml` — the stack (Pi-hole v6, FTLCONF_* env vars)
- `.env.example` — template; real `.env` stays untracked
- `etc-pihole/` — created at runtime, git-ignored (contains web password hash, blocklists state)
