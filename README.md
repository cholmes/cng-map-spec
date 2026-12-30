# Cloud-Native Map Specification

- **Title:** Cloud-Native Map (CNG Map)
- **Version:** 0.1.0 (prototype)
- **Media type (proposed):** `application/vnd.cng-map+json`
- **File suffix:** `.map.json`
- **JSON Schema:** [json-schema/schema.json](json-schema/schema.json)
- **Status:** Draft for discussion

A **map document** describes an ordered set of layers over a basemap,
with styling, an opening view, metadata, and provenance. It is a single
JSON file that is complete on its own: a client can render it without
consulting a catalog, a registry, or a second specification.

It is what [OGC Web Map Context](https://www.ogc.org/standards/wmc/) and
[OWS Context](https://www.ogc.org/standards/owc/) aimed at, rebuilt for
the cloud-native geospatial stack: layers point directly at
[COG](https://cogeo.org), [PMTiles](https://protomaps.com/docs/pmtiles),
[GeoParquet](https://geoparquet.org), FlatGeobuf, GeoJSON, TileJSON and
tile/image services; drawing rules are
[MapLibre style](https://maplibre.org/maplibre-style-spec/) JSON,
unmodified.

Maps are meant to be **shared and remixed**: a map records which map it
was forked from and which datasets it uses, and a collection of maps is
published as an ordinary [STAC](https://stacspec.org) catalog beside the
data catalog — same crawlers, same browsers (the
[GeoNode](https://geonode.org) pattern, where maps and datasets are peer
resources with clone/uses lineage).

## Relationship to STAC

This spec is independent of STAC but designed to compose with it:

1. **Provenance**: a layer's optional `data` object points at the STAC
   Item or Collection its source came from.
2. **Cataloging maps**: the recommended way to publish many maps is a
   STAC Collection whose Items each carry a map document as an asset with
   role `map` (see [Best practice: a maps catalog](#best-practice-a-maps-catalog)).
3. **Inlining**: the same Map and Layer objects can be embedded in a STAC
   Catalog/Collection/Item with document-local references (`asset`,
   `link`, `render` keys) in place of `source.href` — which is what the
   [stac-extensions/maps](https://github.com/stac-extensions/maps)
   extension does. That extension is best understood as the *inline
   profile* of this spec; see [Inline profile](#inline-profile-stac).

## Map Object

The root of a map document.

| Field         | Type                              | Description |
| ------------- | --------------------------------- | ----------- |
| cng_map_version | string                          | **REQUIRED.** The version of this spec the document conforms to, e.g. `"0.1.0"`. |
| type          | string                            | **REQUIRED.** MUST be `"Map"`. |
| id            | string                            | Identifier for the map, unique within its publisher. |
| title         | string                            | **REQUIRED.** Human-readable title. |
| description   | string                            | Description; [CommonMark](https://commonmark.org/) MAY be used. |
| attribution   | string                            | Map-level attribution (HTML or plain text). Per-layer attribution goes on layers. |
| license       | string                            | License of the map composition itself (SPDX identifier or `other`), not of the underlying data. |
| created       | string                            | RFC 3339 creation time. |
| updated       | string                            | RFC 3339 last-update time. |
| keywords      | \[string]                         | Keywords for discovery. |
| view          | [View Object](#view-object)       | The opening camera. Defaults: computed from `extent.bbox`, else from layer extents, else world. |
| extent        | [Extent Object](#extent-object)   | Constraints on where/how far the reader can navigate. |
| projection    | string                            | Projection as an authority code, e.g. `"EPSG:3857"`. Default: clients choose (typically Web Mercator or globe). |
| basemap       | [Layer Object](#layer-object)     | The basemap, drawn below all `layers`. Uses the same Layer shape; commonly a `maplibre-style` or `xyz` source. |
| layers        | \[[Layer Object](#layer-object)]  | **REQUIRED.** Overlay layers, bottom to top. MAY be empty only if `basemap` is present. |
| groups        | \[[Group Object](#group-object)]  | Layer groups, for layer-switcher structure and exclusive visibility. |
| legend        | [Legend Object](#legend-object)   | An authored map-level legend. Per-layer legends go on layers. |
| links         | \[[Link Object](#link-object)]    | Typed relations: provenance, self, thumbnail, etc. |

### View Object

| Field   | Type      | Description |
| ------- | --------- | ----------- |
| center  | \[number] | **REQUIRED.** `[longitude, latitude]` in WGS 84. |
| zoom    | number    | **REQUIRED.** Web map zoom level (0–24, WebMercatorQuad convention). |
| bearing | number    | Degrees clockwise from north. Default `0`. |
| pitch   | number    | Degrees from nadir. Default `0`. |

### Extent Object

Constraints on the reader's navigation, distinct from the opening `view`.

| Field   | Type      | Description |
| ------- | --------- | ----------- |
| bbox    | \[number] | Maximum bounds `[west, south, east, north]` in WGS 84. Clients SHOULD prevent panning beyond it. |
| minzoom | number    | Minimum zoom the reader can reach. |
| maxzoom | number    | Maximum zoom the reader can reach. |

### Layer Object

One layer: exactly one source, optional style and presentation fields.
The `basemap` uses the same object.

| Field       | Type                                | Description |
| ----------- | ----------------------------------- | ----------- |
| id          | string                              | **REQUIRED.** Unique among all layers (including the basemap) in the document. |
| title       | string                              | Human-readable title, e.g. for a layer switcher. Defaults to `id`. |
| description | string                              | Description; CommonMark MAY be used. |
| attribution | string                              | Attribution shown while the layer is visible. |
| source      | [Source Object](#source-object)     | **REQUIRED.** Where the layer's data or imagery comes from. |
| data        | [Data Link Object](#data-link-object) | Catalog provenance: the STAC Item/Collection this source came from. |
| style       | [Style Object](#style-object)       | Drawing rules for data sources. MUST NOT be given for sources that deliver rendered imagery (`xyz` raster, `wms`, `wmts`, `cog` with its own rendering, `maplibre-style`). |
| opacity     | number                              | 0–1, default `1`. |
| visible     | boolean                             | Whether the layer is shown when the map loads. Default `true`. |
| minzoom     | number                              | Layer hidden below this zoom (inclusive). |
| maxzoom     | number                              | Layer hidden at and above this zoom (exclusive), matching MapLibre semantics. |
| group       | string                              | `id` of a [Group Object](#group-object). |
| popup       | [Popup Object](#popup-object)       | What to show on feature click/hover. |
| legend      | [Legend Object](#legend-object)     | An authored legend for this layer. |

### Source Object

A tagged union on `type`. v0.1.0 defines the following types; the set is
closed per spec version (new types arrive by revision, not by
registration — see the design doc for why OWS Context's open "offerings"
model is the anti-pattern here).

| `type`           | Description | Additional fields |
| ---------------- | ----------- | ----------------- |
| `pmtiles`        | A [PMTiles](https://protomaps.com/docs/pmtiles) archive (vector or raster). | `layers` (\[string], optional: source-layers to use) |
| `tilejson`       | A [TileJSON](https://github.com/mapbox/tilejson-spec) document. | — |
| `xyz`            | A `{z}/{x}/{y}` tile URL template (raster or vector by `format`). | `format` (`"png"`, `"jpeg"`, `"webp"`, `"mvt"`; default raster), `minzoom`, `maxzoom`, `bounds`, `scheme` (`"xyz"`\|`"tms"`), `servers` (\[string], substituted for `{s}`) |
| `cog`            | A [Cloud-Optimized GeoTIFF](https://cogeo.org). | `bands` (\[int]), `rescale` (\[\[min,max]]), `colormap` / render parameters — RECOMMENDED to follow the [STAC render extension](https://github.com/stac-extensions/render) field names |
| `geojson`        | A GeoJSON document (by URL or inline). | `data` (inline GeoJSON object, alternative to `href`) |
| `geoparquet`     | A [GeoParquet](https://geoparquet.org) file. | — |
| `flatgeobuf`     | A [FlatGeobuf](https://flatgeobuf.org) file. | — |
| `wms`            | An OGC WMS endpoint. | `layers` (\[string], **required**), `styles` (\[string]), `format`, `transparent`, `dimensions` (object) |
| `wmts`           | An OGC WMTS endpoint. | `layer` (string, **required**), `style`, `tile_matrix_set`, `dimensions` (object) |
| `maplibre-style` | A complete [MapLibre style](https://maplibre.org/maplibre-style-spec/) rendered whole (typically a basemap). | — |

All types:

| Field | Type   | Description |
| ----- | ------ | ----------- |
| type  | string | **REQUIRED.** One of the types above. |
| href  | string | **REQUIRED** (except `geojson` with inline `data`). Absolute URL, or relative to the map document's location. |

A client that does not support a source type SHOULD skip the layer and
inform the user, and MUST NOT fail the whole map.

### Data Link Object

Optional catalog provenance for a layer. Clients never need it to render;
it exists for attribution, freshness (re-resolving a moved asset), and
building the `uses` graph for remixing.

| Field | Type   | Description |
| ----- | ------ | ----------- |
| href  | string | **REQUIRED.** URL of a STAC Item or Collection (or another catalog record). |
| type  | string | Media type of the record, e.g. `application/geo+json`. |
| asset | string | The asset key within the record that `source.href` was taken from. |

### Style Object

Drawing rules for a data source. Exactly one of `href` and `layers`.

| Field  | Type      | Description |
| ------ | --------- | ----------- |
| href   | string    | URL of a MapLibre style document. |
| layers | \[object] | Inline [MapLibre style layers](https://maplibre.org/maplibre-style-spec/layers/). |

MapLibre style JSON is the single style encoding of this spec. From a
referenced style document, **only `layers`, `sprite`, `glyphs` and
`font-faces` apply**; `sources`, `center`, `zoom`, `bearing`, `pitch`,
`projection`, `terrain`, `sky` and `light` are ignored (the Layer's
`source` replaces the style's sources). Binding rules:

- If the source has named layers (vector tiles), only style layers whose
  `source-layer` exists in the data apply.
- If the source is a single set of features (GeoJSON, GeoParquet,
  FlatGeobuf), `source-layer` is ignored and all style layers that can
  draw the data apply.

This lets one stylesheet serve both the tiled and the file form of the
same data. Style-layer `minzoom`/`maxzoom`/`visibility` apply in addition
to the Layer Object's fields. If no `style` is given for a data source,
clients use a default portrayal.

### Group Object

| Field          | Type   | Description |
| -------------- | ------ | ----------- |
| id             | string | **REQUIRED.** Referenced by Layer `group`. |
| title          | string | Title for the layer switcher. |
| visibilityMode | string | `"independent"` (default): layers toggle freely. `"exclusive"`: at most one layer in the group is visible; turning one on turns the others off. |

Groups structure the layer switcher only; render order is always the
`layers` array.

### Legend Object

Legends are **authored content**, not derived from styles: the publisher
states exactly the entries readers should see. Clients MAY additionally
derive entries from styles, but a provided legend takes precedence.

| Field   | Type       | Description |
| ------- | ---------- | ----------- |
| title   | string     | Legend title (often the unit). |
| entries | \[[Legend Entry](#legend-entry)] | **REQUIRED.** |

#### Legend Entry

| Field  | Type   | Description |
| ------ | ------ | ----------- |
| label  | string | **REQUIRED.** |
| symbol | object | **REQUIRED.** Tagged union on `type`: `fill` (`color`, `outline`), `line` (`color`, `width`, `dash`), `circle` (`color`, `radius`, `outline`), `gradient` (`stops: [{color, value?}]`), `image` (`href`). |

### Popup Object

| Field      | Type      | Description |
| ---------- | --------- | ----------- |
| attributes | \[string] | Property names to show, in order. Clients label them with the property name unless the data's metadata (e.g. `table:columns`) provides titles/units. |

### Link Object

Same shape as a STAC link: `href`, `rel`, `type`, `title`.

Relation types with defined meaning here:

| rel            | Meaning |
| -------------- | ------- |
| `self`         | Canonical URL of this map document. |
| `derived_from` | The map document this map was forked/remixed from. |
| `uses`         | A dataset (STAC Item/Collection or other record) used by this map. Clients and catalogs can build the dependency graph from these; publishers SHOULD include one per distinct `data.href`. |
| `thumbnail`    | A preview image. |
| `license`      | Full license text. |
| `describedby`  | A landing/about page for the map. |

## Best practice: a maps catalog

To publish a collection of maps, use a STAC Collection whose Items each
represent one map:

- The Item's `assets` include the map document with role `map` and type
  `application/vnd.cng-map+json`, and a `thumbnail`.
- The Item's geometry/bbox is the map's `extent.bbox` (or the union of
  layer extents), and `datetime` is the map's `updated` time.
- The Item mirrors the map's `derived_from`/`uses` links, so lineage is
  visible to STAC tooling without fetching the map document.

This gives maps the same discovery, search, APIs and browsers as data —
a maps tree beside the data tree, with no new catalog machinery.

## Inline profile (STAC)

When a map describes *one STAC object's own contents* (the default
visualization of an Item or Collection), the same Map and Layer objects
can be embedded in that document under a `maps` field. In inline mode a
Layer's `source` is replaced by exactly one document-local reference:

| Field  | Meaning |
| ------ | ------- |
| asset  | Key of an asset in the containing document. |
| link   | `id` of a link in the containing document (per web-map-links). |
| render | Key of a render (render extension) in the containing document. |

Keys survive copying, moving and URL re-signing of the containing
document — which is why inline mode exists. The
[stac-extensions/maps](https://github.com/stac-extensions/maps)
extension defines this embedding today (with `dimensions` and
resolution-based visibility ranges as documented there); the intent is to
converge it with this spec so one object model serves both modes.

Known divergences to reconcile (v0.1): this spec uses `minzoom`/`maxzoom`
(web-renderer-native) where the STAC extension uses ground resolution in
m/px (projection-independent); this spec has `basemap`, `groups`,
`legend`, `popup` and provenance links, which the extension does not yet.

## Design notes

See [docs/2026-12-30-cng-map-design.md](docs/2026-12-30-cng-map-design.md)
for the full rationale, the survey of prior art (OWS Context, ArcGIS Web
Map JSON, GeoNode, Felt, kepler.gl, GeoLibre, squidmaps, MapLibre), and
the record of the STAC-only vs. independent-spec discussion.

## Examples

- [examples/simple.map.json](examples/simple.map.json) — one PMTiles
  layer with an inline style over a basemap style.
- [examples/remix.map.json](examples/remix.map.json) — a fork of a map
  with provenance links, groups, legend, COG + GeoParquet layers.
- [examples/maps-catalog](examples/maps-catalog) — a STAC Collection +
  Item publishing a map.
