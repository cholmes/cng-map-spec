# Examples

The canonical example map documents. Every `*.map.json` here validates
against [`../json-schema/schema.json`](../json-schema/schema.json)
(`python3 ../scripts/validate-examples.py`, run in CI), and every URL in
them resolves to real public data — except where a document deliberately
demonstrates failure, noted below. Client demos (cng-map-remix,
cng-map-openlayers, cng-map-deckgl) sync their galleries from this
directory; edit here, not there.

| Document | What it shows |
| --- | --- |
| [simple.map.json](simple.map.json) | The minimal teaching example: one PMTiles vector layer (All The Places cafes, filtered inline style), tooltip, popup, legend, `provenance`. |
| [remix.map.json](remix.map.json) | A fork of a map: `derived_from`/provenance links, groups, legend, COG + GeoParquet layers. **Illustrative placeholder URLs** (`*.example.com`) — it pairs with [maps-catalog/](maps-catalog/) and is not meant to render. |
| [maplibre-extension.map.json](maplibre-extension.map.json) | The MapLibre vendor extension: `maplibre:terrain`, `maplibre:sky`, globe projection; degrades to a flat two-layer map. |
| [store-locators.map.json](store-locators.map.json) | PMTiles archive + hosted `style.href` + `provenance` at a STAC collection; publisher legend. |
| [us-counties.map.json](us-counties.map.json) | A FlatGeobuf file drawn with an inline style; `slot: above-labels`. |
| [sentinel-2-cog.map.json](sentinel-2-cog.map.json) | A Sentinel-2 true-colour COG straight from object storage; `nodata`. |
| [italy-orthophotos.map.json](italy-orthophotos.map.json) | Exclusive group (`visibility_mode`), `tilejson` raster + vector sources, `xyz`, hosted style, `extent.zoom_range`, layer `minzoom`. |
| [nz-buildings-pmtiles.map.json](nz-buildings-pmtiles.map.json) | A 288 MB PMTiles archive read by range request; inline style, layer `minzoom`. |
| [cog-rescale.map.json](cog-rescale.map.json) | `cog` source portrayal hints: `bidx`, `rescale`, `resampling`. |
| [vector-files.map.json](vector-files.map.json) | `flatgeobuf` + `geoparquet` sources read directly in the browser (the OGC GeoParquet example file). |
| [ogc-api-tiles.map.json](ogc-api-tiles.map.json) | `ogc-tiles` vector tileset; two Layer Objects styling different `source-layer`s of one tileset. |
| [wms-wmts.map.json](wms-wmts.map.json) | `wms` and `wmts` sources in an exclusive group. |
| [source-alternates.map.json](source-alternates.map.json) | `source.alternates` fallback: the primary PMTiles href is a **deliberate 404**; the alternate XYZ delivery, marked `purpose: "fallback"`, renders. |

Not maps:

- [default-portrayal.style.json](default-portrayal.style.json) — the
  normative default portrayal, as a Layer Style profile document.
- [maps-catalog/](maps-catalog/) — a STAC Collection + Item publishing
  a map.
