# Examples

Teaching documents. Every `*.map.json` here validates against
[`../json-schema/schema.json`](../json-schema/schema.json)
(`python3 ../scripts/validate-examples.py`, run in CI), but unlike
[`../samples/`](../samples/) these documents exist to *illustrate* spec
mechanics, and their URLs are deliberate placeholders (`*.example.com`) that
are **not meant to resolve or render**. Each document's `description` says so.
Maps whose every href is real — the ones the client demos render — live in
[`../samples/`](../samples/).

| Document | What it shows |
| --- | --- |
| [remix.map.json](remix.map.json) | A fork of a map: `derived_from`/provenance links, groups, legend, COG + GeoParquet layers. **Illustrative placeholder URLs** — it pairs with [maps-catalog/](maps-catalog/). |

Not maps:

- [default-portrayal.style.json](default-portrayal.style.json) — the
  normative default portrayal, as a Layer Style profile document.
- [maps-catalog/](maps-catalog/) — a STAC Collection + Item publishing
  a map (placeholder URLs, pairs with remix.map.json).
