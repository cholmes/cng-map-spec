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
TIMEOUT = 10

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
    if status in (200, 206):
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
