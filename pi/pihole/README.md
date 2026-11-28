# Pi-hole on the Raspberry Pi

One stack directory, same convention as the other hosts: config in Git, data volumes ignored.

## First deploy

```sh
scp -r pi/pihole pi:/home/<user>/pihole
ssh pi
cd pihole
cp .env.example .env && vim .env        # set PIHOLE_PASSWORD
docker compose up -d
```

## Then point the network at it

1. Reserve the Pi's IP in the Zyxel router (DHCP reservation).
2. Set the DNS server handed out by the router's DHCP to the Pi's IP.
   (The Zyxel has no local DNS records — Pi-hole now fills that gap:
   add local records under *Local DNS → DNS records*, e.g.
   `photos.davidhappel.nl → 192.168.1.115`.)
3. Keep a fallback: note the router IP (192.168.1.1) and a public resolver
   (1.1.1.1) somewhere reachable offline. If the Pi is down, name resolution
   for the whole LAN dies with it.

## Files

- `docker-compose.yml` — the stack (Pi-hole v6, FTLCONF_* env vars)
- `.env.example` — template; real `.env` stays untracked
- `etc-pihole/` — created at runtime, git-ignored (contains web password hash, blocklists state)
