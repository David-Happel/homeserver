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

1. [x] Reserve the Pi's IP (`.11`) in the Zyxel router — make sure the entry is
   **enabled** (disabled reservations are silently ignored), and that the
   DHCP pool includes `.11`.
2. [x] Set the DNS server handed out by the router's DHCP to the Pi's IP —
   and **remove any secondary public DNS** (e.g. `1.1.1.1`): clients would
   use it and bypass Pi-hole entirely. (The Zyxel has no local DNS records —
   Pi-hole now fills that gap.)
3. [x] Keep a fallback: note the router IP (192.168.1.1) and a public resolver
   (1.1.1.1) somewhere reachable offline. If the Pi is down, name resolution
   for the whole LAN dies with it — the laptop's direct-IP nginx block
   (`http://192.168.1.10`) still works as an escape hatch.

## Local DNS: routes `photos.davidhappel.nl` to Immich on the LAN

The Zyxel can't store local DNS records, so clients on the Wi-Fi currently
need the raw IP (`http://192.168.1.10`) for Immich. Pi-hole replaces that:
it resolves the public name to the laptop's LAN IP, so the Immich app (and
browsers) just use `https://photos.davidhappel.nl` everywhere — same URL on
Wi-Fi and on mobile data, valid TLS either way.

Setup, in Pi-hole's web UI (`http://192.168.1.11`):

- *Local DNS → DNS records*: add
  `photos.davidhappel.nl` → `192.168.1.10`
- Add one record per future service the same way (`<name>.davidhappel.nl`
  → `192.168.1.10`); keeping every service on the laptop at one IP is why
  its reservation matters.
- Pi-hole itself needs no reverse proxy: `pihole.davidhappel.nl` →
  `192.168.1.11` works as soon as the record exists, because its webserver
  answers any hostname on :80. UI lives under `/admin`.

Why it's safe:

- The laptop's nginx serves the same hostname on :443 with a valid
  Let's Encrypt cert, so LAN clients get no certificate warnings.
- Pi-hole's DNS rebinding protection does **not** block this: answers for
  names defined as local records are explicitly allowed to point at private
  IPs. (If you ever use conditional forwarding instead and clients suddenly
  can't reach the domain, check the rebinding setting.)
- Public resolution is unaffected — clients outside the LAN still get the
  real public IP, which matters later for DDNS + port forwarding.

After adding the record, clear the stale IP on clients if needed: toggle
Wi-Fi off/on (phones) or `sudo resolvectl flush-caches` on Linux.

### DHCP: Pi-hole takes over (new router can't hand out internal DNS)

The new router doesn't allow setting the DHCP DNS server to an internal IP,
so Pi-hole runs its own DHCP server instead — the lease itself points every
client at the Pi-hole. Requirements:

- The compose service uses `network_mode: host` (already set). DHCP broadcasts
  never reach a bridge-mode container — `ports:` mappings are not enough.
- `cap_add: NET_ADMIN` (already set).
- Settings → DHCP in the web UI: range + **router/gateway IP must match the
  new router's subnet**. If the subnet changed from the Zyxel's `192.168.1.x`,
  update these before disabling the router's DHCP.
- Cutover order: enable Pi-hole DHCP → disable the router's DHCP → force
  clients to renew (toggle Wi-Fi). Old leases stick until renewed.
- Verify a client got its DNS from the Pi: `nslookup pi.hole`, or check the
  DHCP server field in the client's network details.
- Escape hatch if the Pi is down: clients keep working on existing leases;
  only *new* leases stall. Re-enabling the router's DHCP recovers the network.

### Static IPs (post cutover, new router subnet 192.168.178.0/24)

- **Immich laptop:** true static (`ipv4.method manual`) at `192.168.178.10/24`,
  gateway `.1`, DNS pinned to the Pi-hole (`192.168.178.11`). The router's old
  DHCP reservation is inert (its DHCP is off) and can be deleted.
- **The Pi itself:** static at `192.168.178.11/24` via
  `/etc/netplan/90-NM-*.yaml` (dhcp4 off, default route via `.1`, DNS `.11`).
- Never let the Pi's IP drift — the whole LAN's DNS and every local DNS record
  point at it.

### Gotcha: never `nmcli device reapply`/`con mod` on the Pi

The Pi's ethernet connection is netplan-managed (profile `netplan-eth0`, Ubuntu
image). `nmcli device reapply` on it can deactivate the connection without
recovery — the Pi drops off the network and SSH is gone until a physical
reboot. Change its network config only via `/etc/netplan/*.yaml` +
`sudo netplan apply`. (Encountered 2025-11: reapply orphaned the interface; a
power cycle restored it, applying the static config at boot.)

### Gotcha: changing router DNS doesn't reach running containers

Docker snapshots the host's `/etc/resolv.conf` into containers at creation.
If a container is (re)created while the host lease still carries an old or
secondary public DNS (e.g. `1.1.1.1`), the container keeps bypassing Pi-hole
— and musl-based images (Alpine, like uptime-kuma) query nameservers in
parallel, so the public resolver often wins the race. Symptom: monitors or
apps in containers resolve the *public* IP for local names and time out on
hairpin NAT, while the host resolves fine.

Fix: renew the host lease, then `docker compose up -d --force-recreate` the
affected stacks.

## Files

- `docker-compose.yml` — the stack (Pi-hole v6, FTLCONF_* env vars)
- `.env.example` — template; real `.env` stays untracked
- `etc-pihole/` — created at runtime, git-ignored (contains web password hash, blocklists state)
