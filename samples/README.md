# Samples

Real, renderable map documents. Every `*.map.json` here validates against
[`../json-schema/schema.json`](../json-schema/schema.json) and **all hrefs
are real and link-checked in CI** (`python3 ../scripts/check-sample-links.py`
— every URL must answer 200/206, with tile templates substituted). The one
deliberate exception is `source-alternates`' broken primary, which exists to
demonstrate failover and is asserted *to fail* by the same check.

The client demos (cng-map-remix, cng-map-openlayers, cng-map-deckgl) sync
their galleries from this directory; edit here, not there. Deliberately-fake
teaching documents live in [`../examples/`](../examples/) instead.

| Document | What it shows |
| --- | --- |
| [simple.map.json](simple.map.json) | The minimal teaching example: one PMTiles vector layer (All The Places cafes, filtered inline style), tooltip, popup, legend, `provenance`. |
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
| [source-alternates.map.json](source-alternates.map.json) | `source.alternates` fallback: the primary PMTiles href is a **deliberate 404** (documented in its description); the alternate XYZ delivery, marked `purpose: "fallback"`, renders. |
