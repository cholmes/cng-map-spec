#!/usr/bin/env python3
"""Link-check every URL in samples/*.map.json.

Every sample document must point only at real, resolving data: each http(s)
URL found anywhere in a sample (href, data, tiles, links, thumbnails) must
answer 200 or 206. Tile templates get a plausible tile substituted; a ranged
GET is used so large files are never downloaded.

A document may declare deliberate failures (e.g. source-alternates' broken
primary) in `check:expect-failures`-style situations; those URLs are listed
in EXPECTED_FAILURES below and must *fail* to resolve.

Usage: python3 scripts/check-sample-links.py [dir]   (default: samples/)
Exits non-zero if any URL misbehaves. Stdlib only.
"""

import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TIMEOUT = 30

# URLs that are deliberately broken to demonstrate a mechanism (documented in
# the sample's description). They must NOT resolve; everything else must.
EXPECTED_FAILURES = {
    "https://example.invalid/does-not-exist/area.pmtiles",
}

# Plausible tile for template substitution (zoom 2 keeps every service happy).
TILE = {
    "z": "2", "x": "2", "y": "1", "s": "a", "-y": "2",
    "fontstack": "Noto Sans Regular", "range": "0-255",
    # WMTS RESTful templates (KVP order varies per service; zoom 2 again)
    "TileMatrix": "2", "TileRow": "1", "TileCol": "2", "Time": "default",
}


def iter_urls(node):
    """Yield every http(s) URL. A bare WMS endpoint (the `href` of a
    `{"type": "wms"}` source) 400s without parameters, so it is checked as a
    GetCapabilities request instead."""
    if isinstance(node, dict):
        is_wms = node.get("type") == "wms"
        for k, v in node.items():
            if is_wms and k == "href" and isinstance(v, str) and v.startswith(("http://", "https://")):
                sep = "&" if "?" in v else "?"
                yield f"{v}{sep}SERVICE=WMS&REQUEST=GetCapabilities"
            else:
                yield from iter_urls(v)
    elif isinstance(node, list):
        for v in node:
            yield from iter_urls(v)
    elif isinstance(node, str) and node.startswith(("http://", "https://")):
        yield node


def substitute(url: str) -> str:
    for key, val in TILE.items():
        url = url.replace("{%s}" % key, val)
    return url


def _center_tile(tilejson: dict) -> tuple[int, int, int]:
    """A tile at the center of the TileJSON's bounds, at max(2, minzoom)."""
    import math

    z = max(2, int(tilejson.get("minzoom") or 0))
    bounds = tilejson.get("bounds") or [-180, -85, 180, 85]
    lon = (bounds[0] + bounds[2]) / 2
    lat = max(-85.05, min(85.05, (bounds[1] + bounds[3]) / 2))
    n = 2**z
    x = min(n - 1, max(0, int((lon + 180) / 360 * n)))
    lat_r = math.radians(lat)
    y = min(n - 1, max(0, int((1 - math.asinh(math.tan(lat_r)) / math.pi) / 2 * n)))
    return z, x, y


def probe_tilejson(url: str) -> tuple[bool, str]:
    """A 200 TileJSON over a dead tile endpoint is the trap that hid the
    2026-12-30 raster-tiler outage: the TileJSON is a static file, the tiles
    are a Lambda. For every *tilejson* URL, also fetch one real tile."""
    req = urllib.request.Request(
        url, headers={"User-Agent": "cng-map-spec-link-check/1.0"}, method="GET"
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as res:
            tilejson = json.loads(res.read())
    except Exception as err:  # noqa: BLE001
        return False, f"tilejson unreadable: {type(err).__name__}"
    tiles = tilejson.get("tiles") or []
    if not tiles or not isinstance(tiles[0], str):
        return False, "tilejson has no tiles template"
    z, x, y = _center_tile(tilejson)
    tile_url = tiles[0].replace("{z}", str(z)).replace("{x}", str(x)).replace("{y}", str(y))
    ok, detail = check(tile_url)
    return ok, f"tile {z}/{x}/{y} -> {detail}"


def check(url: str) -> tuple[bool, str]:
    req = urllib.request.Request(
        substitute(url),
        headers={"Range": "bytes=0-1023", "User-Agent": "cng-map-spec-link-check/1.0"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as res:
            status = res.status
    except urllib.error.HTTPError as err:
        return False, f"HTTP {err.code}"
    except Exception as err:  # noqa: BLE001 — report any network failure
        return False, type(err).__name__
    # 204 is a tile gateway's "empty tile here" — a healthy answer.
    if status in (200, 204, 206):
        return True, f"HTTP {status}"
    return False, f"HTTP {status}"


def main() -> int:
    directory = ROOT / (sys.argv[1] if len(sys.argv) > 1 else "samples")
    docs = sorted(directory.glob("*.map.json"))
    if not docs:
        print(f"no documents found in {directory}", file=sys.stderr)
        return 1
    failures = 0
    cache: dict[str, tuple[bool, str]] = {}
    for doc_path in docs:
        doc = json.loads(doc_path.read_text())
        urls = sorted(set(iter_urls(doc)))
        bad = []
        for url in urls:
            if url not in cache:
                cache[url] = check(url)
            ok, detail = cache[url]
            if ok and "tilejson" in url.lower() and url not in EXPECTED_FAILURES:
                probe_key = url + "#tile"
                if probe_key not in cache:
                    cache[probe_key] = probe_tilejson(url)
                tile_ok, tile_detail = cache[probe_key]
                if not tile_ok:
                    ok, detail = False, tile_detail
            if url in EXPECTED_FAILURES:
                if ok:
                    bad.append(f"{url} — expected a failure (deliberate 404) but got {detail}")
            elif not ok:
                bad.append(f"{url} — {detail}")
        rel = doc_path.relative_to(ROOT)
        if bad:
            failures += 1
            print(f"FAIL {rel}")
            for line in bad:
                print(f"  {line}")
        else:
            print(f"ok   {rel} ({len(urls)} urls)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
