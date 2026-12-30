# Cloud-Native Map (CNG Map) — design document

*2026-12-30. Drafted from research into stac-extensions/maps issues #1–#12,
portolan-spec #235, and a survey of prior art (OGC WMC/OWS Context, MapML,
GeoNode, ArcGIS Web Map JSON, Felt, kepler.gl, KML, QGIS, GeoLibre,
squidmaps, MapLibre style spec).*

## Intent

A small, independent JSON spec for a **map document**: an ordered set of
layers over a basemap, with styling, a view, metadata, and provenance —
shareable, remixable, and resolvable from the document alone. What OGC
Web Map Context / OWS Context tried to be, rebuilt on the cloud-native
stack (COG, PMTiles, GeoParquet, FlatGeobuf, TileJSON, MapLibre styles)
and designed to live *beside* a STAC catalog, not inside one.

The gap is still open at OGC today (verified 2026-12-30 against the
opengeospatial org and docs.ogc.org): no successor to WMC/OWS Context
exists anywhere in the OGC API family. OGC API — Maps (20-058) renders
images on request; OGC API — Styles manages one style resource at a
time; neither stores a composed map, and the 2016–17 attempts to carry
OWS Context forward (the Common Object Container SWG proposal, the
GeoPackage `ows_context` extension) died — the GeoPackage thread
explicitly for the lack of a style encoding. Two adjacent efforts are
worth naming so readers don't think they were missed: **SymCore 2.0 /
CartoSym** is OGC's active per-layer styling model (real implementations
in 2026, including a MapLibre bridge) but has no layer list or map
container; **MapML** (W3C community group, very much alive) is the
closest living "composed map as artifact," but it is HTML markup,
page-embedded rather than catalogable and forkable, and not an OGC
standard. Full citations:
[research/ogc-modern.md](research/ogc-modern.md).

Primary scenario: a Portolan Browser with a "maps" tree next to the data
catalog — a map creator where people compose layers from catalog
collections, edit styles, change basemaps, save the result as a document,
and others open, fork, and modify it (the GeoNode pattern, cloud-native).

## Why independent, not STAC-only

The stac-extensions/maps maintainers' objections to standalone files are
mechanical, not conceptual:

1. Asset-key references survive copy/move/URL re-signing; URLs don't.
2. A standalone file can't say "asset B04 of the Item you're looking at"
   (the `item_maps` templating case).
3. External files pointing back into STAC risk circular references.

All three are answered by **one object model, two reference modes**:

- **Standalone mode**: layer sources are URLs. The document is complete
  and client-resolvable on its own. This is the mode a maps tree,
  map creator, and remix ecosystem need — none of which a STAC-embedded
  map can serve, because a STAC map can only reference the parts of the
  one document that contains it (by design).
- **Inline mode**: the same Map/Layer/Style objects embedded in a STAC
  Catalog/Collection/Item, with sources given as `asset` / `link` /
  `render` keys resolved against the containing document. This is what
  stac-extensions/maps already is; that extension becomes the inlining
  profile of this spec rather than a competitor.

Emmanuel Mathot already described this outcome in stac-extensions/maps#8
("the same object can become a standalone document, with URLs in place of
keys"); the only disagreement was whether a real standalone use case
existed yet. Portolan Browser is that use case.

Empirical support: no successful map-document format models itself as
catalog metadata. ArcGIS Web Map JSON — the one that won — is a
first-class portal item whose layers *reference* catalog items by id.
GeoNode converged on the same split (generic resource + portable JSON
blob, with `clone_of` and `uses` provenance links). Meanwhile the open
issues on stac-extensions/maps (legends #5, groups #3, popups #12,
external map links #11) are all map-document concerns with no STAC
content — the extension is already growing a map document inside itself.

## Goals

- A map document a MapLibre-based client can render with no dispatch
  tables and no second spec to read.
- Remixable: fork a map, keep provenance (`derived_from`), keep pointers
  to the data items used (`uses`).
- Catalogable: a map is discoverable through STAC (an Item with a map
  asset), so the maps tree reuses STAC crawlers, browsers, and APIs.
- Reuse, don't invent: MapLibre style JSON for all drawing rules; STAC
  web-map-links vocabulary for service types; STAC render extension for
  raster portrayal; STAC links model for relations.

## Non-goals / anti-goals

- Not an application project file. No print layouts, processing history,
  dashboards, widgets, plugin state, editor state. (GeoLibre's
  `.geolibre.json` and QGIS `.qgs` show where that road ends: one
  implementation that can read the whole file.)
- Not a style spec. Paint rules are MapLibre's job.
- Not a server API. OGC API - Maps/Tiles/Styles are sources a layer can
  point at, not competitors.
- No multi-format escape hatches ("any stylesheet identified by media
  type"). OWS Context died of optionality. One blessed style encoding:
  MapLibre.

## Key design decisions

1. **Basemap and overlays share one Layer shape** (ArcGIS lesson), split
   by position: a `basemap` slot and a `layers` array. A whole MapLibre
   style is a source type (`maplibre-style`), so "basemap = a style URL"
   is just a layer.
2. **Closed source-type enum, flat fields** (web-map-links lesson, OWC
   anti-lesson): `pmtiles`, `tilejson`, `xyz`, `cog`, `geojson`,
   `geoparquet`, `flatgeobuf`, `wms`, `wmts`, `maplibre-style`. New types
   come by spec revision, not by URN.
3. **Direct source URLs + optional catalog provenance.** `source.href`
   must resolve without consulting a catalog (keeps clients simple);
   an optional `data` object links the STAC Item/Collection + asset key
   the source came from, for freshness, attribution, and the `uses`
   graph.
4. **Styles contribute drawing rules only.** A layer `style` (URL or
   inline MapLibre style layers) has its `sources`, `center`, `zoom`,
   `projection`, `terrain`, `sky`, `light` ignored — same rule
   stac-extensions/maps PR #10 adopted.
5. **Zoom levels, not ground resolution**, for layer visibility
   (`minzoom`/`maxzoom`). Divergence from stac-extensions/maps
   (which uses m/px for projection independence): this spec is
   web-renderer-native, and every authoring tool and renderer thinks in
   zoom. Non-Mercator projections note the WebMercatorQuadrant
   equivalence.
6. **Authored legends** (not derived): explicit entries with tagged
   symbol union. Derivation from styles is a client nicety, not a spec
   requirement. (squidmaps shape; Chris's position in maps#5.)
7. **Groups with `visibilityMode: independent | exclusive`** (ArcGIS
   naming; answers maps#3).
8. **`extent` (constraints) separate from `view` (opening camera)**
   (squidmaps lesson).
9. **Provenance via links**: `derived_from` (the map this was forked
   from), `uses` (datasets referenced) — GeoNode's model as STAC-style
   link relations.
10. **Maps tree = STAC**: best practice, a maps catalog is a STAC
    Collection whose Items carry the map document as an asset
    (role `map`) plus a thumbnail. Discovery, search, and browsing come
    free; the map document itself stays independent.

## Approaches considered

- **A. STAC-only (status quo extension).** Works for "default
  visualization of one STAC object"; cannot express cross-catalog maps,
  a maps tree, or remixing, since references are confined to one
  document. Rejected as the whole answer; kept as the inline profile.
- **B. Independent spec, STAC-inlinable (chosen).** One object model,
  two reference modes, as above.
- **C. "Just use MapLibre styles + metadata".** Tempting (Protomaps
  ships bare styles today) but a style lacks layer identity/titles,
  groups, basemap/overlay split, legends, attribution per layer, doc
  metadata, and provenance — and stuffing all that into `metadata` makes
  an unversioned folk spec. Rejected, but the spec deliberately sits
  *above* style JSON and uses it unmodified.

## What's left to the builder

- Exact JSON Schema (draft 2020-12) published at a stable URL.
- The STAC inline profile write-up (a follow-on PR/issue to
  stac-extensions/maps rather than a fork fight).
- v0.2 candidates: non-spatial `dimensions` defaults (datacube names),
  popup templates beyond attribute lists, bookmarks, render-extension
  reference for COG portrayal parameters, annotation elements (Felt's
  `elements`), sprite/glyph portability guidance.
