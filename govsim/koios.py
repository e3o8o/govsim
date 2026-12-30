"""Read Cardano governance data from the public Koios API."""

import json
import socket
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://api.koios.rest/api/v1"
PAGE = 1000
PAUSE_SECONDS = 0.25

_real_getaddrinfo = socket.getaddrinfo


def _ipv4_first(*args, **kwargs):
    """Try IPv4 addresses first, so a machine without IPv6 does not hang."""
    found = _real_getaddrinfo(*args, **kwargs)
    return sorted(found, key=lambda entry: entry[0] != socket.AF_INET)


socket.getaddrinfo = _ipv4_first


def get(path, params=None, attempts=4):
    """Return every row of one Koios endpoint, following its pages."""
    rows = []
    offset = 0
    while True:
        query = dict(params or {})
        query.update({"limit": PAGE, "offset": offset})
        url = f"{BASE}/{path}?{urllib.parse.urlencode(query)}"
        page = _get_json(url, attempts)
        rows.extend(page)
        if len(page) < PAGE:
            return rows
        offset += PAGE


def _get_json(url, attempts):
    for attempt in range(1, attempts + 1):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "govsim-prototype"})
            with urllib.request.urlopen(request, timeout=60) as response:
                time.sleep(PAUSE_SECONDS)
                return json.load(response)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
            if attempt == attempts:
                raise
            time.sleep(2 * attempt)
