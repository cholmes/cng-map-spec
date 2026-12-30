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

Ordered simple → rich:

| Document | What it shows |
| --- | --- |
| [simple.map.json](simple.map.json) | The minimal useful map: one PMTiles vector layer (All The Places cafes, filtered inline style), tooltip, popup, legend, `provenance`. |
| [us-counties.map.json](us-counties.map.json) | A FlatGeobuf file drawn with an inline style; `slot: above-labels`. |
| [vector-files.map.json](vector-files.map.json) | `flatgeobuf` + `geoparquet` sources read directly in the browser (the OGC GeoParquet example file). |
| [nz-buildings-pmtiles.map.json](nz-buildings-pmtiles.map.json) | A 288 MB PMTiles archive read by range request; inline style, layer `minzoom`. |
| [cog-rescale.map.json](cog-rescale.map.json) | `cog` source portrayal hints: `bidx`, `rescale`, `resampling`. |
| [sentinel-2-cog.map.json](sentinel-2-cog.map.json) | A Sentinel-2 true-colour COG straight from object storage; `nodata`. |
| [store-locators.map.json](store-locators.map.json) | PMTiles archive + hosted `style.href` + `provenance` at a STAC collection; publisher legend. |
| [ogc-api-tiles.map.json](ogc-api-tiles.map.json) | `ogc-tiles` vector tileset; two Layer Objects styling different `source-layer`s of one tileset. |
| [wms-wmts.map.json](wms-wmts.map.json) | `wms` and `wmts` sources in an exclusive group. |
| [source-alternates.map.json](source-alternates.map.json) | `source.alternates` failover: the primary PMTiles href is a **deliberate 404** (documented in its description); the alternate XYZ delivery, marked `purpose: "fallback"`, renders. |
| [italy-orthophotos.map.json](italy-orthophotos.map.json) | Exclusive group (`visibility_mode`), `tilejson` raster + vector sources, `xyz`, hosted style, `extent.zoom_range`, layer `minzoom`. |
| [maplibre-extension.map.json](maplibre-extension.map.json) | The MapLibre vendor extension: `maplibre:terrain`, `maplibre:sky`, globe projection; degrades to a flat two-layer map. |
| [earthquakes-live.map.json](earthquakes-live.map.json) | A live `geojson` feed (USGS, M2.5+, last 30 days); `interpolate`/`step` data-driven circles, tooltip + popup + `highlight`, legend with `field` and `values` ranges. |
| [buildings-two-mappers.map.json](buildings-two-mappers.map.json) | A 208 GB PMTiles archive (VIDA Google + Microsoft footprints) read by range request; categorical `match` palette on `bf_source`, `minzoom`, opacity, legend `field`/`values`. |
| [world-land-cover.map.json](world-land-cover.map.json) | ESA WorldCover 2021 as a global `cog` overview (`resampling: nearest`), a `purpose: "rendered"` tile alternate, the official categorical legend, and `interaction.scroll_zoom: false` (the embed-poster pattern). |
| [gibs-daily-earth.map.json](gibs-daily-earth.map.json) | NASA GIBS `wmts` with `template` + `dimensions` (`Time: default`) so no capabilities fetch is needed, `xyz` alternates marked `fallback` (GIBS is `{z}/{y}/{x}`), an exclusive satellite group, `extent.zoom_range`. |
| [namib-sand-sea.map.json](namib-sand-sea.map.json) | One Sentinel-2 scene three ways: `cog` with the required render core (`bidx`, `rescale`, `nodata`, `resampling`) + `colormap_name`, `source.crs` (UTM 33S), exclusive group, `provenance`/`uses` into the live Earth Search STAC item. |
| [us-county-income.map.json](us-county-income.map.json) | A `geoparquet` primary with `pmtiles` (`faster`) and `tilejson` (`fallback`) alternates sharing one stylesheet; `step` choropleth, legend wired with `field` + `values`, `provenance.asset`, default `below-labels` slot. |
| [ring-of-fire.map.json](ring-of-fire.map.json) | USGS ComCat earthquakes over GEM active faults; the filters extension (`range` on `year`), `derived_from` lineage to `earthquakes-live`, `match` palettes, geoparquet fallback deliveries. |
| [hurricane-melissa.map.json](hurricane-melissa.map.json) | The flagship: nested groups (`parent`) with an exclusive footprint subgroup, a `cog` beside vector layers, three deliveries of one dataset (`pmtiles`/`tilejson` `faster`/`geoparquet` `fallback`), the annotations extension, `provenance` + `uses` into four publishers' STAC collections. |
