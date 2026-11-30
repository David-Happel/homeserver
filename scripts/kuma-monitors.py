#!/usr/bin/env python3
"""Declarative monitor setup for Uptime-Kuma.

Run after (re)deploying Uptime-Kuma to ensure the standard monitors exist:

    python3 -m venv .venv && .venv/bin/pip install uptime-kuma-api2
    .venv/bin/python scripts/kuma-monitors.py   # with KUMA_* env vars below
    KUMA_URL=http://192.168.178.10:3001 \
    KUMA_USER=admin KUMA_PASS=... ./scripts/kuma-monitors.py

Existing monitors are left alone; anything in MONITORS that is missing is
created. Password comes from the environment, never from this file.
"""

import os
import sys

from uptime_kuma_api import UptimeKumaApi, MonitorType

# name -> kwargs for api.add_monitor()
MONITORS = {
    "Immich": dict(
        type=MonitorType.HTTP,
        url="https://photos.davidhappel.nl",
        interval=60,
    ),
    "Immich (LAN direct-IP fallback)": dict(
        type=MonitorType.HTTP,
        url="http://192.168.178.10",
        interval=120,
    ),
    "Pi-hole web UI": dict(
        type=MonitorType.HTTP,
        url="http://192.168.178.11/admin/",
        interval=60,
    ),
    "Pi-hole DNS": dict(
        type=MonitorType.DNS,
        # the name to resolve — a public name so Pi-hole's upstream
        # forwarding path is exercised, not just its local records
        hostname="example.com",
        # the server to ask — this is what actually tests Pi-hole
        dns_resolve_server="192.168.178.11",
        port=53,
        interval=60,
    ),
    "Router": dict(
        type=MonitorType.PING,
        hostname="192.168.178.1",
        interval=60,
    ),
}

# fields to compare/update when a monitor already exists
# (kuma's API uses different key names for edit than add)
EDIT_FIELDS = {
    "url": "url",
    "hostname": "hostname",
    "dns_resolve_server": "dns_resolve_server",
    "port": "port",
    "interval": "interval",
}


def main() -> int:
    url = os.environ.get("KUMA_URL", "http://192.168.178.10:3001")
    user = os.environ.get("KUMA_USER")
    password = os.environ.get("KUMA_PASS")
    if not user or not password:
        sys.exit("Set KUMA_USER and KUMA_PASS in the environment.")

    with UptimeKumaApi(url) as api:
        api.login(user, password)
        existing = {m["name"]: m for m in api.get_monitors()}
        for name, kwargs in MONITORS.items():
            if name in existing:
                m = existing[name]
                updates = {
                    EDIT_FIELDS[k]: v
                    for k, v in kwargs.items()
                    if k in EDIT_FIELDS and m.get(k) != v
                }
                if not updates:
                    print(f"  ok      {name}")
                    continue
                result = api.edit_monitor(m["id"], name=name, **updates)
                ok = result.get("ok") or result.get("monitorID")
                print(f"  {'updated' if ok else 'FAILED'}  {name}  {updates}")
                continue
            result = api.add_monitor(name=name, **kwargs)
            # v2 returns {'msg': 'successAdded', 'monitorID': N} (capital D)
            ok = result.get("ok") or result.get("monitorID")
            print(f"  {'added' if ok else 'FAILED'}  {name}  ({result})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
