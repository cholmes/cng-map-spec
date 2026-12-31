# Cloud-Native Map Specification

- **Title:** Cloud-Native Map
- **Version:** 0.1.0 (strawman — see [Known gaps](#known-gaps))
- **Media type:** `application/json` (optionally with
  `profile="https://cholmes.github.io/cng-map-spec/v0.1.0"`); a dedicated
  media type may be registered if the spec graduates
- **File suffix:** `.map.json`
- **JSON Schema:** [json-schema/schema.json](json-schema/schema.json)
- **Validator:** [validator/](validator/) — schema plus lint rules, in the browser
- **Conformance suite:** [conformance/](conformance/) — fixture documents
  paired with the behaviour a client must produce, for the rules no schema
  can check
- **Status:** Draft for discussion

A **map document** describes an ordered set of layers over a basemap,
with styling, an opening view, metadata, and provenance. It is a single
JSON file that is **resolvable from the document alone**: every reference
is a direct URL — no catalog lookup, no registry of service profiles, no
capabilities document, and no second specification to implement. (One
exception, acknowledged rather than hidden: a [`wmts`](#wmts) source
needs its capabilities document unless the publisher supplies a
`template`.)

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

1. **Provenance**: a layer's optional `provenance` object points at the
   STAC Item or Collection its source came from.
2. **Cataloging maps**: the recommended way to publish many maps is a
   STAC Collection whose Items each carry a map document as an asset with
   role `map` (see [Best practice: a maps catalog](#best-practice-a-maps-catalog)).
3. **Inlining**: the same Map and Layer objects can be embedded in a STAC
   Catalog/Collection/Item with document-local references (`asset`,
   `link`, `render` keys) in place of `source.href` — which is what the
   [stac-extensions/maps](https://github.com/stac-extensions/maps)
   extension does. That extension is best understood as the *inline
   profile* of this spec; see [Inline profile](#inline-profile-stac).

## General rules

- **Unknown fields MUST be ignored** by clients. This is what makes
  extension and minor-version evolution possible.
- **Version tolerance**: documents with the same major version are
  compatible; a client built for `0.1.x` SHOULD open a `0.2.x` document,
  ignoring fields it does not know. (During `0.x`, minor versions play
  the major-version role.)
- **Relative references** (`source.href`, `style.href`,
  `provenance.href`, link `href`s, legend image `href`s, and
  **`thumbnail`**) resolve against the map's `self` link if present,
  otherwise against the URL the document was retrieved from. Clients that
  fork or re-save a map to a new location MUST absolutize all relative
  references first. A document shared without a retrieval URL (a local
  file, a document packed into a link) has no base: such documents MUST
  use absolute references, and editors MUST absolutize when exporting or
  sharing them.
  - **`thumbnail` is named explicitly** because it is the one reference
    that is not under an `href` key. The obvious absolutizer walks `href`
    keys and silently leaves a relative thumbnail broken; this bit at
    least one implementation. Skip `data:` URIs.
  - **One carve-out: a sidecar the exporter writes itself.** An exporter
    MAY leave `thumbnail` relative when it writes the image beside the
    document in the same act (`document.map.json` +
    `document.thumbnail.webp` saved or downloaded together) — a client
    download produced exactly this pair and it resolves. The pair MUST
    then travel together: move or re-host either alone and the reference
    breaks, so an exporter that cannot guarantee the sibling SHOULD
    absolutize instead.
  - **URL templates are carved out.** An `xyz` `href` containing `{z}`,
    `{x}`, `{y}` or `{s}` is a template, not a URL. If it is relative, a
    client resolves it as a URL and then **restores the braces** —
    percent-encoding them, as a URL parser will, breaks the template.
    An absolute template passes through untouched. Publishers SHOULD use
    absolute templates and avoid the problem; the same applies to a
    `wmts` `template`.
- **Forks drop the thumbnail.** A fork inherits `thumbnail` from its
  parent, so until it is saved its card shows a picture of a map that no
  longer exists — including layers the forker removed. A client that
  forks a map SHOULD drop `thumbnail` or regenerate it, and MUST NOT
  carry it over as the fork's own.
- **Forks record the parent.** A client that forks a map SHOULD write a
  [`derived_from`](#link-object) link to the parent document whenever the
  parent's URL is known — which it is in the ordinary case, because the
  document was opened from one. Lineage is cheap to write at the moment
  of the fork and unrecoverable afterwards.
- **Unsupported source types**: a client that does not support a source
  type SHOULD skip the layer and inform the user, and MUST NOT fail the
  whole map.

## Map Object

The root of a map document.

| Field       | Type                              | Description |
| ----------- | --------------------------------- | ----------- |
| map_version | string                            | **REQUIRED.** The version of this spec the document conforms to, e.g. `"0.1.0"`. |
| type        | string                            | **REQUIRED.** MUST be `"Map"`. |
| id          | string                            | Identifier for the map, unique within its publisher. |
| title       | string                            | **REQUIRED.** Human-readable title. |
| description | string                            | Description; [CommonMark](https://commonmark.org/) MAY be used. |
| attribution | string                            | Map-level attribution. Per-layer attribution goes on layers. Renderers collect attribution from sources and so have no home for this one: surfacing it is the embedding application's job. |
| license     | string                            | License of the map composition itself (SPDX identifier or `other`), not of the underlying data. |
| created     | string                            | RFC 3339 creation time. |
| updated     | string                            | RFC 3339 last-update time. |
| keywords    | \[string]                         | Keywords for discovery. |
| thumbnail   | string                            | Optional preview image for galleries and link cards. SHOULD be a URL to a small image, absolute or relative to the document; when publishing a map as a file, the convention is a sibling image (e.g. `map.thumbnail.webp`) referenced by relative URL. A `data:image/...` URI is permitted for a fully self-contained document but SHOULD be at most 8 kB; clients MAY strip or regenerate a data-URI thumbnail, and SHOULD NOT include one in a document meant to be shared as text (diffed, packed into a URL, posted inline). Clients SHOULD show the thumbnail when present and MAY render their own preview when absent. |
| view        | [View Object](#view-object)       | The opening camera: `bbox`, or `center` + `zoom`. Default: fit `extent.bbox` if present, else the union of layer `bbox` values that are present, else the world. |
| extent      | [Extent Object](#extent-object)   | Constraints on where/how far the reader can navigate. |
| interaction | [Interaction Object](#interaction-object) | Which input gestures move the camera. |
| projection  | string \| object                  | Projection as an authority code, e.g. `"EPSG:3857"`, or a [Projection Object](#projection-object) carrying a definition and a validity extent. Default: `"EPSG:3857"` (clients MAY present Web Mercator content on a globe). `view.zoom` and all `minzoom`/`maxzoom`/`zoom_range` fields are defined against the WebMercatorQuad tiling scheme regardless of display projection. |
| basemap     | [Layer Object](#layer-object)     | The basemap. Uses the same Layer shape; commonly a `maplibre-style` or `xyz` source. See [Rendering](#rendering-a-map-document) for how overlays interleave with basemap labels. |
| layers      | \[[Layer Object](#layer-object)]  | Overlay layers, **bottom to top**: `layers[0]` draws first and sits at the bottom, the last entry draws last and sits on top. MAY be omitted or empty — a map with no layers and no basemap is a valid blank canvas (editors start there), shown as an empty world. |
| groups      | \[[Group Object](#group-object)]  | Layer groups, for layer-switcher structure and exclusive visibility. Switcher order follows this array. |
| legend      | [Legend Object](#legend-object)   | An authored map-level legend. If both this and per-layer legends are present, clients show this first, then the legends of visible layers. |
| links       | \[[Link Object](#link-object)]    | Typed relations: provenance, self, etc. (A preview image goes in `thumbnail`, not a link.) |
| style_spec  | object                            | Which style dialect the document's stylesheets are written in: `{dialect, min_version?}`. Absent means `{"dialect": "maplibre"}`. See [Style dialect](#style-dialect). |
| extensions  | \[string]                         | JSON Schema URIs of the [extensions](#extensions) this document uses. |

**Reserved names.** `bookmarks`, `time` and `active_layer` are reserved
at the root and **undefined in 0.1** — a conforming document MUST NOT use
them, and a client MUST NOT assign them a meaning of its own. They are
reserved for the same reason `dimensions` is (see
[Inline profile](#inline-profile-stac)): each is a thing six or seven
peer formats already carry under a different spelling (ArcGIS
`bookmarks`, kepler `cameraBookmarks[]`, MapStore `mapViews[]`, VC Map
`viewpoints[]`, QGIS Map Themes; `quac:active_collection`, GeoLibre
`selectedLayerId`), and reserving one word now is cheaper than
reconciling three later. `bookmarks` will be defined in 0.2 as a list of
named views — the view primitive, not an authored narrative tour.

**The `layers` array runs bottom to top; a layer switcher conventionally
displays it top-first.** Two implementations read the array in opposite
directions before this was said plainly, so: the *render* order is
`layers` as written (first = bottom), and the *switcher* order is its
reverse (last = first row). Everything else keyed on order — the
exclusive-group tie-break, slot insertion — follows the render order.

3D terrain, sky and fog are out of scope for v0.1 (a `maplibre-style`
basemap's own terrain is ignored, see [Style Object](#style-object));
`view.pitch` still applies, e.g. for tilted views of extruded data.

### View Object

Either `bbox`, or `center` **and** `zoom`.

| Field   | Type      | Description |
| ------- | --------- | ----------- |
| bbox    | \[number] | The opening view as a bounding box in WGS 84, 4 numbers. Clients fit it to the viewport. |
| center  | \[number] | `[longitude, latitude]` in WGS 84. REQUIRED with `zoom` if `bbox` is absent. |
| zoom    | number    | Zoom level (0–24, WebMercatorQuad). REQUIRED with `center` if `bbox` is absent. |
| bearing | number    | Degrees clockwise from north. Default `0`. |
| pitch   | number    | Degrees from nadir. Default `0`. |

A strictly 2D client has no use for `pitch` and no per-layer subject to
hang it on: it SHOULD ignore a non-zero `pitch` and report
`approximated` at [map level](#layer-status) **once**, not per layer.

`bbox` is the viewport-independent spelling and the one an editor can
write without knowing the reader's window, which is why **`bbox` wins
when both are present**: a document carrying both is one an editor
re-saved, and the box is the authored intent. `bearing` and `pitch` apply
to either form. The same box in `extent.bbox` is a navigation limit, not
an opening view — they are different fields on purpose.

### Extent Object

Constraints on the reader's navigation, distinct from the opening `view`.

| Field      | Type      | Description |
| ---------- | --------- | ----------- |
| bbox       | \[number] | Maximum bounds in WGS 84, 4 or 6 numbers as in STAC. Clients SHOULD prevent panning beyond it. |
| zoom_range | \[number] | `[min, max]`, the zooms the reader can reach, **both inclusive** — the reader can zoom *to* either end, matching MapLibre's map `minZoom`/`maxZoom` options. `max` MUST be ≥ `min`. |

**`zoom_range` replaces `extent.minzoom`/`extent.maxzoom`**, which 0.1.0
spelled exactly like a Layer's pair while meaning something different:
the extent's `maxzoom` is inclusive, the Layer's is exclusive. Four
implementation tracks hit it, and QGIS's own converter was found
subtracting 1 from a `maxzoom` in shipping code. The
[conventions table](#zoom-and-scale-conventions) removes the
*implementation* error; it cannot remove the *reading* error, which is
two fields spelled the same meaning different things. One differently
spelled field can. Clients MAY read the 0.1.0 spelling as a legacy
alias; publishers MUST NOT write it.

### Interaction Object

Which input gestures move the camera. Every field is a boolean and every
default is `true`.

| Field        | Description |
| ------------ | ----------- |
| scroll_zoom  | The scroll wheel (or trackpad) zooms. |
| drag_pan     | Dragging pans. |
| drag_rotate  | Dragging with the secondary button (or modifier) changes `bearing` and `pitch`. |
| touch_zoom   | Pinch zooms. |
| touch_rotate | Two-finger twist rotates. |
| keyboard     | Arrow and `+`/`-` keys move the camera. |

`interaction` is in the core because it is the same subject as `view`
and `extent` — how the reader moves the camera — and because
`scroll_zoom` alone earns it: scroll capture is the bug every embedder
of a map hits, and the author of an embedded map is the one who knows
whether the page scrolls or the map does. A client honouring embedding
SHOULD respect these fields; one that cannot MAY ignore them, reporting
`approximated` at [map level](#layer-status).

Application chrome — which buttons and panels a viewer draws — is
deliberately **not** in the core; see
[extensions/controls](extensions/controls).

### Projection Object

The object form of `projection`, for the projections an authority code
alone does not deliver.

| Field  | Type      | Description |
| ------ | --------- | ----------- |
| code   | string    | **REQUIRED.** Authority code, e.g. `"EPSG:28992"`. The string form of `projection` is shorthand for this field alone. |
| def    | string    | A definition of the CRS — PROJ string or WKT2 — for clients whose reprojection library has no registry lookup. |
| extent | \[number] | Validity extent in the projected CRS's own units, 4 numbers. |

Non-3857 documents are the single biggest blocker to the European SDI
cluster, and a bare code does not clear it: Tailormap ships EPSG:28992
with WKT, proj4, bounds *and* unit, and geobox renders six European CRSs
with a different basemap catalogue per projection. `def` and `extent`
are what a client needs to do more than name the projection.

**`102100` MUST be read as `EPSG:3857`.** It is Esri's code for Web
Mercator and appears throughout ArcGIS Web Map JSON; a converter that
passes it through unaliased produces a document no other client resolves.

**A display-only client is conforming.** In QGIS `projection` governs
display and nothing else, so a document's scale bounds come out in the
wrong place. Such a client MUST report `approximated` at
[map level](#layer-status) naming the projection, rather than claim the
document was honoured.

### Layer Object

One layer: exactly one source, optional style and presentation fields.
The `basemap` uses the same object (`slot`, `group`, `popup`,
`highlight` and `minzoom`/`maxzoom` are ignored on the basemap;
`tooltip` is honoured — a name on hover over basemap features costs
nothing and is often the only interaction a basemap needs).

| Field       | Type                                | Description |
| ----------- | ----------------------------------- | ----------- |
| id          | string                              | **REQUIRED.** Unique among all layers (including the basemap) in the document. |
| title       | string                              | Human-readable title, e.g. for a layer switcher. Defaults to `id`. |
| description | string                              | Description; CommonMark MAY be used. |
| attribution | string                              | Attribution shown while the layer is visible. |
| bbox        | \[number]                           | The layer's spatial extent in WGS 84 (4 or 6 numbers). Editors SHOULD write it at save time; it feeds the default `view` and catalog records without fetching sources. |
| source      | [Source Object](#source-object)     | **REQUIRED.** Where the layer's data or imagery comes from. |
| provenance  | [Provenance Object](#provenance-object) | Catalog provenance: the STAC Item/Collection this source came from. |
| style       | [Style Object](#style-object)       | Drawing rules. Applies only to sources that deliver **data** (vector tiles, GeoJSON, GeoParquet, FlatGeobuf). MUST NOT be given where the source delivers rendered imagery (raster tiles, WMS/WMTS images, COGs, complete styles). See `data_type` on tiled sources. |
| opacity     | number                              | 0–1, default `1`. Multiplies the `*-opacity` paint properties of every style layer this layer expands to. See [Opacity](#opacity). |
| visible     | boolean                             | Whether the layer is shown when the map loads. Default `true`. |
| minzoom     | number                              | Layer hidden below this zoom (**inclusive**: shown at `zoom >= minzoom`). |
| maxzoom     | number                              | Layer hidden from this zoom up (**exclusive**: shown at `zoom < maxzoom`, matching MapLibre style-layer semantics). MUST be > `minzoom` if both are given. |
| slot        | string                              | Where the layer sits relative to the basemap's labels: `"below-labels"` (default) or `"above-labels"`. `below-labels` is best-effort by architecture — see [Degraded placement](#degraded-placement). |
| group       | string                              | `id` of a [Group Object](#group-object). A value matching no Group Object is ignored (the layer is ungrouped). |
| popup       | [Popup Object](#popup-object)       | What to show on click. Ignored for imagery sources (clients MAY instead offer a pixel-value query for `cog`). |
| tooltip     | [Popup Object](#popup-object)       | Same shape as `popup`, shown on hover. Touch-only clients ignore it. Ignored for imagery sources. |
| highlight   | boolean                             | Default `false`. The client SHOULD indicate the feature under the cursor; one that cannot MUST report the layer `approximated`. See [Popup Object](#popup-object). |
| legend      | [Legend Object](#legend-object)     | An authored legend for this layer. |

#### Opacity

A Layer's `opacity` multiplies the `*-opacity` paint property of every
style layer the Layer expands to (`fill-opacity`, `line-opacity`,
`circle-opacity` and `circle-stroke-opacity`, `raster-opacity`,
`icon-opacity` and `text-opacity`, …). Where such a property is itself an
expression, clients wrap it in a multiplication.

- **A style layer's own `*-opacity` MUST NOT pre-bake the Layer's
  `opacity`.** The two compose at render time, once. A stylesheet that
  bakes it in double-applies the moment a reader moves the slider, and a
  stylesheet published beside a dataset has no business knowing what a
  map will set.
- **The set of opacity-bearing paint properties is renderer-defined.**
  It is not a closed list in this spec and cannot be: `hillshade` has no
  `*-opacity` property at all, `color-relief` spells its own differently,
  and new layer types arrive with the style spec. A client that cannot
  apply `opacity` to a given style layer warns and renders it at full
  opacity — it MUST NOT drop the layer.
- **Whole-layer and per-feature compositing differ visibly.** A renderer
  that composites the layer once shows one translucent shape where two
  features overlap; a renderer that folds opacity into a per-feature
  colour shows two stacked translucent shapes, and the overlap reads
  darker. Neither is wrong, both were measured, and the difference is
  reportable: a client folding opacity per feature SHOULD report affected
  layers as [`approximated`](#layer-status).

A client that cannot apply opacity to a whole embedded stylesheet (a
`maplibre-style` basemap) MAY ignore it, reporting `approximated`.

### Source Object

A tagged union on `type`. v0.1.0 defines the following types; the set is
**closed per spec version** — new types arrive by revision, not by
registration. (OWS Context's open "offerings" registry is the
anti-pattern: it put a dispatch table between the document and the first
pixel.) Closed means a conforming *publisher* writes only these types and
fields; consistent with the unknown-fields rule, a *validator* MAY warn
on unknown source fields but MUST NOT reject them, so newer minor
versions stay readable.

All types:

| Field | Type   | Description |
| ----- | ------ | ----------- |
| type  | string | **REQUIRED.** One of the types below. |
| href  | string | **REQUIRED** (except `geojson` with inline `data` and `local`). Absolute URL, or relative to the map document (see [General rules](#general-rules)). |
| size  | integer | Total transfer size of this delivery in bytes, approximate. See [Size](#size). |
| crs   | string | The CRS the source's own data is in, as an authority code — what the client reads, not what the map displays. See [Source CRS](#source-crs). |
| auth  | object | What the source needs in order to be fetched, never the secret itself: `{scheme, name?}`. See [Credentials](#credentials). |
| purpose | string | Why this delivery exists: `primary` \| `faster` \| `fallback` \| `lower-fidelity` \| `rendered`. On the containing source it is `primary` by definition. See [Alternate deliveries](#alternate-deliveries). |
| alternates | \[[Source Object](#source-object)] | Other deliveries of the same data, in the author's order of preference after the containing source. See [Alternate deliveries](#alternate-deliveries). Entries MUST NOT carry `alternates` of their own. |

| `type`           | Description | Additional fields |
| ---------------- | ----------- | ----------------- |
| `pmtiles`        | A [PMTiles](https://protomaps.com/docs/pmtiles) archive. | `data_type` (`"vector"`\|`"raster"`, **REQUIRED** — see [data_type](#data_type)), `source_layers` (\[string], optional: restricts which of the archive's source-layers are used, both for default portrayal and style binding) |
| `tilejson`       | A [TileJSON](https://github.com/mapbox/tilejson-spec) document. | `data_type` (`"vector"`\|`"raster"`, **REQUIRED**) |
| `xyz`            | A `{z}/{x}/{y}` tile URL template. | `format` (`"png"`, `"jpeg"`, `"webp"` = raster; `"mvt"` = vector; default raster), `min_tile_zoom` / `max_tile_zoom` (zooms for which tiles exist, both **inclusive**; clients overzoom above `max_tile_zoom`), `bounds` (\[number], 4), `scheme` (`"xyz"`\|`"tms"`), `servers` (\[string], substituted for `{s}`) |
| `cog`            | A [Cloud-Optimized GeoTIFF](https://cogeo.org). | Render parameters, split into a required core (`bidx`, `rescale`, `nodata`, `resampling`) and optional hints (`colormap_name`, `colormap`, `color_formula`, `expression`, …). Names and meanings are the [STAC render extension](https://github.com/stac-extensions/render)'s Render Object, minus `assets`. See [Rendering COGs](#rendering-cogs). |
| `geojson`        | A GeoJSON document. | `data` (inline GeoJSON object, alternative to `href`) |
| `geoparquet`     | A [GeoParquet](https://geoparquet.org) file. | — |
| `flatgeobuf`     | A [FlatGeobuf](https://flatgeobuf.org) file. | — |
| `ogc-tiles`      | An [OGC API — Tiles](https://docs.ogc.org/is/20-057/20-057.html) tileset. `href` is the tileset resource; clients read the templated `item` link from it and substitute per the tile matrix set. See [ogc-tiles](#ogc-tiles). | `data_type` (`"vector"`\|`"raster"`, **REQUIRED**), `tile_matrix_set` (default `"WebMercatorQuad"`) |
| `wms`            | An OGC WMS endpoint (delivers imagery). `href` is the service endpoint; clients append their own `GetMap` parameters. | `layers` (\[string], **required** — the protocol's own name), `styles` (\[string]), `format`, `transparent`, `dimensions` (object) |
| `wmts`           | An OGC WMTS service (delivers imagery). `href` is the **GetCapabilities URL**. See [wmts](#wmts) for `template`, the way to avoid fetching it. | `layer` (string, **required**), `style`, `format`, `tile_matrix_set`, `template` (string), `dimensions` (object) |
| `maplibre-style` | A complete [MapLibre style](https://maplibre.org/maplibre-style-spec/) rendered whole (typically a basemap). | — |
| `local`          | Data the reader must supply — a file on the authoring machine, not a URL. Valid in a **working** document, non-conforming in a published one. See [local](#local). | `name` (string, **required**), `media_type`, `size` |

#### local

A `local` source names a layer whose data the document does not carry and
cannot fetch: a file the author dragged in. It has no `href`.

```json
{ "type": "local", "name": "rivers.shp", "media_type": "application/octet-stream", "size": 2847104 }
```

It exists because in a desktop client *most* layers are local files, so
without it exporting a real QGIS project writes a document holding a
fraction of the map the user is looking at — or the client refuses to
save its own work. Users expect save-and-reopen to work before they
publish anything, and 0.1.0's editors-MUST-warn rule asked a desktop
client to lie or to lose the layer.

- A `local` source is valid in a **working document**: one that stays on
  the machine that wrote it, or in that application's own storage.
- A **published** document — shared beyond the authoring machine, served
  at a URL, posted in a link, written to a catalog — MUST NOT contain
  one. Publishing is where "resolvable from the document alone" is a
  promise, and a `local` source is the one source type that breaks it.
  Editors MUST either upload the data and rewrite the source, or refuse
  to publish, and MUST say which layer is the obstacle.
- A client opening a document that contains one reports the layer
  [`skipped`](#layer-status) with `name` as the reason, so the reader is
  told *which* file is missing rather than that something went wrong.
  A client MAY offer to re-supply it; `name`, `media_type` and `size`
  are there to let the reader recognise the right file.

#### data_type

`data_type` is REQUIRED on `pmtiles`, `tilejson` and `ogc-tiles`. It was
RECOMMENDED in 0.1.0 and every implementation asked for more: without it
a client cannot know whether a `style` applies, and a wrong guess draws
nothing at all. The publisher knows; a reader should not have to range-read
a header to find out.

**Precedence.** `data_type` is a declaration, not the truth. The
archive's or document's own header wins at runtime — a PMTiles
`tile_type`, a TileJSON's `vector_layers`, an OGC tileset's media type.
A mismatch between the two is a **warning, not an error**: the client
renders what the data actually is, and says the document is wrong. A
validator MAY warn on a mismatch it can see and MUST NOT reject a
document for one it cannot.

On `tilejson` (and on `xyz`, where `format` plays this role) the field
is sharper than a hint: it selects the client's decoding path **before
any byte arrives** — the TileJSON itself is fetched by the code path
already picked — so a wrong value typically draws nothing, silently.
That is why the field is REQUIRED, and why the archive's or service's
own metadata wins whenever the client can read it.

Note the asymmetry: the schema *enforces* the field's presence, because
presence is something a publisher controls and a validator can check,
while the field's *truth* is not checkable without the network. A client
that probes the header anyway (worth doing: it is also the cheapest way
to make a broken archive fail fast enough for `alternates` to take over)
cross-checks and reports.

#### Size

`size` is the total, approximate transfer size of **this** delivery in
bytes — the whole file for a file source, the whole archive for a
`pmtiles` one, and for a service the author's estimate or nothing at all.
It is a hint, never a contract.

It exists because a 2 GB GeoParquet file and a 2 kB GeoJSON file are the
same shape in a document until fetched, and every client that reads whole
files had to invent a ceiling instead (50,000 features in one, 120,000 in
another). A client SHOULD use it to warn before committing, and MAY
refuse a delivery over a threshold of its own — reporting the layer as
[`skipped`](#layer-status) with the size as the reason.

On `alternates` it does second duty as a cost model: it is the one
machine-readable ground a client has for preferring a later delivery to
an earlier one (see [Alternate deliveries](#alternate-deliveries)).

#### Source CRS

`crs` is an authority code for the grid the source's own data sits on —
`"EPSG:28992"` on a Dutch GeoPackage-derived GeoParquet, `"EPSG:32633"`
on a UTM COG. It is independent of the document's `projection`, which is
a display choice.

It is optional and it is a hint: the file's own header is authoritative
wherever a client can read one, exactly as with
[`data_type`](#data_type). Two things need it. A round trip through a
client that reads a projected source, reprojects it and saves the
document has nowhere to record what it read, so the next editor loses it.
And a client that cannot reproject can decide to report the layer
[`skipped`](#layer-status) *before* fetching the file rather than after
reading its header — which for the UTM COG case (see
[Rendering COGs](#rendering-cogs)) is the difference between a fast
honest skip and a wasted range read.

#### Credentials

**A map document MUST NOT embed credentials** — API keys, access tokens,
signed URLs, SAS query strings, session cookies — in any field, including
inside an `href`. A map document is a thing made to be shared, forked and
cataloged; a token in one is a leak the format invited. This is not
hypothetical: UNDP GeoHub's saved styles embed live Azure SAS tokens in
`pmtiles://…?sv=…&sig=…` today, and kepler.gl maintains a
credential-field denylist precisely because its format never said this.

Clients SHOULD warn when a source URL carries **credential-shaped query
parameters** (`key`, `api_key`, `apikey`, `token`, `access_token`, `sig`,
`signature`, `sv`, `se`, `st`, `X-Amz-Signature`, …) — on open, so a
reader knows a shared document may carry someone's secret, and on save,
so an editor does not write one. A warning, not a rejection: the list is
a heuristic and a false positive MUST NOT cost the reader the map.

The field that keeps this rule usable is `auth`, a statement of what the
source *needs*:

| Field  | Type   | Description |
| ------ | ------ | ----------- |
| scheme | string | **REQUIRED.** `"none"` (default if `auth` is absent), `"query-param"`, `"header"`, `"referrer-restricted"`, `"oauth"`. |
| name   | string | The parameter or header name the credential goes in, where the scheme has one, e.g. `"api_key"` or `"Authorization"`. |

```json
{ "type": "xyz", "href": "https://tiles.example.com/{z}/{x}/{y}.webp",
  "auth": { "scheme": "query-param", "name": "api_key" } }
```

A client supplies the credential from its own configuration — a user
setting, an environment variable, a key the embedding application holds
— and MUST NOT take one from the document. Where it has none, it reports
the layer [`skipped`](#layer-status) with the scheme as the reason,
which is a sentence a reader can act on ("this map needs a MapTiler
key") rather than a 401 they cannot. Without `auth`, every commercial
basemap and most real WMTS services are unshareable under the rule
above, and implementers invent `source.apiKey` — which puts the secret
back in the document.

#### ogc-tiles

`href` is the tileset resource, and the template lives in its links:
clients MUST read the **templated `item` link** — the first `item` link
whose `href` carries `{tileMatrix}`/`{tileRow}`/`{tileCol}` (or the XYZ
spelling) — and MUST NOT guess a path from `href`. 0.1.0 named no
relation and the one implementation that tried picked `item` by
inspection.

Rewriting `{tileMatrix}/{tileRow}/{tileCol}` to `{z}/{y}/{x}` and
handing the result to an XYZ reader is valid **only for
WebMercatorQuad-like matrix sets** — those whose matrix ids are the zoom
level and whose rows run north to south. For any other
`tile_matrix_set`, a client without a real tile-matrix-set
implementation MAY report the layer [`skipped`](#layer-status) naming
the matrix set, which is the conforming answer rather than drawing tiles
in the wrong places.

#### wmts

`wmts` is the exception to this spec's opening promise — "no capabilities
document, and no second specification to implement". A WMTS layer name,
style and matrix set are not enough to build a tile URL, so `href` is the
**GetCapabilities URL** and a client must fetch and parse it. That is
what the desktop clients need (QGIS builds its WMTS provider from
capabilities, and so does OpenLayers's `optionsFromCapabilities`), and
pretending otherwise just moves the guess into each client: 0.1.0 left
`href` undefined and implementations variously appended
`SERVICE=WMTS&REQUEST=GetCapabilities`, assumed a tile template, or
skipped the type entirely.

The way out is `template`: a RESTful tile URL template
(`.../{TileMatrix}/{TileRow}/{TileCol}.png`, or an XYZ-shaped one) that
makes the capabilities fetch unnecessary. Publishers SHOULD supply it
where the service offers a RESTful binding. A client with a `template`
SHOULD use it and skip the capabilities document; a client without one
MUST fetch capabilities or report the layer [`skipped`](#layer-status).

`format` is added for parity with `wms`; a client without it asks for
`image/png` and may be refused.

A RESTful WMTS endpoint is also expressible as a plain `xyz` source, and
`alternates` makes publishing both trivial — which is the recommended
shape for a map that wants to be portable.

#### Alternate deliveries

The same data is often reachable more than one way: a PMTiles archive on
object storage and a tile service serving the same tiles as XYZ, or a
COG and a tiling service that renders it. A Layer still has exactly one
`source` — the canonical one, which provenance and catalog links refer
to — and that source MAY list `alternates`.

Rules:

- Every entry MUST deliver the same content as the containing source.
  For vector data: the same features and the same source-layer names,
  so the Layer's `style` and `source_layers` apply to whichever
  delivery is used. For raster data: the same pixels, **or a rendering
  of them** — a tile service drawing a Zarr store or a COG is a valid
  alternate even though it serves finished pixels rather than the
  data. Such an entry SHOULD declare `purpose: "rendered"`, which is
  what tells a client it is looking at a picture of the data rather than
  the data. A client cannot verify any of this; a stale alternate fails
  like any wrong source, so editors are the ones responsible for
  keeping entries true.
- Every entry MUST state its data class where its type has a marker: an
  `xyz` alternate of vector data MUST carry `format: "mvt"`, and
  `pmtiles`/`tilejson`/`ogc-tiles` alternates MUST carry `data_type`
  (as all sources of those types now must).
  A client otherwise guesses, and a wrong guess draws nothing.
- **Style binding keys on the chosen delivery.** `data_type` and
  `source_layers` are read from the delivery the client actually renders,
  not from the canonical source — an alternate can add a `source_layers`
  the canonical source never had (a `geoparquet` with a `pmtiles`
  alternate), or flip which code path draws the layer.
- Entries SHOULD carry [`size`](#size). It is the only ground a document
  gives a client for reordering: "a later supported entry that serves it
  better" is otherwise the client's taste against the author's order, and
  two clients reorder differently. A publisher who wants a delivery
  preferred should put it first *and* make the cost visible.
- Entries MAY carry **`purpose`**, a closed enum saying *why* the entry
  exists. The containing source is `primary` by definition and need not
  spell it.

  | `purpose` | Meaning |
  | --------- | ------- |
  | `primary` | The canonical delivery. Implicit on the containing source. |
  | `faster` | The same content, cheaper or closer. Pair it with `size`. |
  | `fallback` | For environments that cannot read the ones before it. |
  | `lower-fidelity` | Less of the data: coarser tiles, dropped attributes, a decimated geometry. |
  | `rendered` | A *rendering* of the data rather than the data — a tile service drawing a Zarr store or a COG. |

  Entries are ordered by author preference, but order alone cannot
  distinguish "faster", "the only one this environment reads" and
  "a cheaper thing that loses the map", so clients were left scoring by
  source type — a guess about intent. **Choice SHOULD weigh `purpose`**:
  a client SHOULD NOT prefer a `lower-fidelity` or `rendered` entry over
  a `primary` it can read natively unless its own capabilities force it,
  and when it does take one it SHOULD report the layer
  [`approximated`](#layer-status) naming the purpose. `size` answers only
  "faster"; these are the cases that change what the reader sees.
- For raster data whose portrayal lives on the source (e.g. a `cog` with
  render parameters), an alternate SHOULD produce the same visual
  result — e.g. a tile service that applies those same parameters.
- **Choice.** Clients walk the containing source first, then
  `alternates` in order, and pick the delivery to attempt. Choice is a
  pure function of the document and the client's capabilities — no byte
  is fetched to make it. **"Support" is not binary**: a client SHOULD
  take the first delivery it renders *natively*, skipping ones it could
  only degrade. Worked example: a vector `pmtiles` source with an `xyz`
  (`format: "mvt"`) alternate — a desktop client whose only PMTiles path
  is an untiled feature dump SHOULD take the `xyz` entry, even though it
  technically "supports" PMTiles. A client MUST render at most one
  delivery per layer, and SHOULD report when the rendered delivery is
  not the canonical source.
- **Failover.** When the chosen delivery errors at load time (404,
  CORS, a corrupt archive), a client SHOULD try the next viable
  delivery. Failover is a separate mechanism from choice — it unwinds a
  partly-built layer rather than reading a document — and a client MAY
  implement choice without it. A client that does not fail over MUST
  still report the layer [`failed`](#layer-status) with the error, and
  MUST NOT silently drop it.
- Editors that rewrite a source (e.g. a fork pointing at a copy) MUST
  drop or re-verify `alternates` rather than carry them blindly.
- Clients MAY *discover* additional deliveries out of band — e.g. by
  looking a source's `href` up in a tile service's index (such as
  `tiles.portolan-sdi.org`, whose hashed `/lookup/{prefix}.json` shards
  join a tileset's `source_url` to its tile endpoints) — and treat what
  they find as if it were listed in `alternates`. Discovered deliveries
  rank after the document's own entries; clients SHOULD look up only
  layers they would otherwise skip or degrade (not turn every map into
  N third-party requests) and SHOULD say when they use a discovered
  delivery. The join key is the `href` as the document spells it;
  services index known spellings of the same object (e.g. the
  `s3://bucket/key` and gateway-URL forms), and clients MAY try the
  spellings they know. A discovered *raster preset* bakes its own
  rendering and so cannot promise the canonical source's render
  parameters — clients SHOULD treat it as an approximation and say so.
  Editors SHOULD write discovered deliveries into `alternates` on save,
  so the next client gets them without the lookup; a written-back entry
  is a plain Source Object, indistinguishable from an authored one —
  which is why re-verification on edit is a MUST above.

#### Rendering COGs

Clients SHOULD render `cog` sources client-side; the render parameters
are **portrayal hints, not a service contract**. A client MAY instead use
a tiling service that honors the same parameters (e.g. titiler), but the
document does not name one — a map whose COGs must be served by a
specific tiler is not portable. Note the asymmetry this creates by
design: a raster layer's portrayal lives in its `source` (render
parameters), a vector layer's in `style`; editors restyle rasters by
editing the source object.

**Required core.** A client that renders `cog` sources at all MUST honour
`bidx` (band selection), `rescale` (value range per band), `nodata` and
`resampling`. These are pixel maths, every raster pipeline has them, and
a source that needs them is unreadable without them: a single-band COG
with a `rescale` dropped renders black or blank, with no error. A client
that cannot honour one of the four MUST report the layer as
[`approximated`](#layer-status), naming it.

**Optional hints.** `colormap_name`, `colormap`, `color_formula`,
`expression` and any other render-extension field are MAY. A client that
cannot apply one reports `approximated` (it drew something else) or
`skipped` (it drew nothing) with the field named.
`colormap_name` values are **matplotlib colormap names** — that is what
the render extension means and there is no registry of stops.
Approximations are allowed and expected; a client shipping hand-sampled
ramps for the common names and substituting one it has for the rest is
conforming, as long as it says so. The explicit `colormap` object is
unambiguous and publishers SHOULD prefer it where exactness matters.
`color_formula` and `expression` are rio-tiler operator languages with no
normative grammar; implementing them means reimplementing rio-tiler, and
dropping them loudly is conforming.

**Parameters live in sibling fields only.** Never in the `href`'s query
string and never in its fragment. A reader takes `href` as an opaque
URL to the GeoTIFF; anything appended there is invisible to it.

**CRS.** A COG's CRS is internal to the file, and the document has no
field for it. Reprojection is not free — some raster stacks refuse it
outright, which puts most COGs (UTM ones) out of reach. A client that
cannot reproject MUST report the layer [`skipped`](#layer-status) with
the CRS as the reason, rather than drawing it in the wrong place. A
`bbox` on the Layer does not fix this: it tells a client *where* the data
is, not what grid it is on, so a reader still cannot know whether it can
draw the layer without fetching the header.

#### Feature identity

RFC 7946 does not require a GeoJSON Feature to have an `id`, and most
published data has none. But a stable per-feature id is what makes
hover and selection work (MapLibre's `feature-state` needs one), what
`["id"]` reads in an expression, and what lets a reader's selection
survive a re-save or a round-trip through another client. Publishers
SHOULD give features stable ids — in the `id` member for GeoJSON and
FlatGeobuf, in the feature id for vector tiles, in a column named by the
data's own metadata for GeoParquet — and SHOULD keep them stable across
releases. Clients MUST NOT invent ids that outlive a session: an index
into whatever arrived first is not an identity, and two clients will
disagree about it.

### Provenance Object

Optional catalog provenance for a layer. Clients never need it to render;
it exists for attribution, freshness (re-resolving a moved asset), and
building the `uses` graph for remixing.

| Field | Type   | Description |
| ----- | ------ | ----------- |
| href  | string | **REQUIRED.** URL of a STAC Item or Collection (or another catalog record). |
| type  | string | Media type of the record, e.g. `application/geo+json`. |
| asset | string | The asset key within the record that `source.href` was taken from. |

### Style Object

Drawing rules for a data source. At least one of `href` and `layers`.

| Field  | Type      | Description |
| ------ | --------- | ----------- |
| href   | string    | URL of a MapLibre style document. |
| layers | \[object] | Inline [MapLibre style layers](https://maplibre.org/maplibre-style-spec/layers/) (at least one). |

When both are given, the inline `layers` **patch** the referenced style.

**The patch is an [RFC 7396](https://www.rfc-editor.org/rfc/rfc7396) JSON
Merge Patch, with one exception: `layers` merges by each layer's `id`,
and an override layer whose `id` the referenced style does not contain is
ignored.** An inline layer therefore merges into the referenced layer of
the same id property by property — `{"id": "roads", "paint":
{"line-color": "#f00"}}` changes the colour and keeps every other paint
and layout property the publisher wrote — and, per RFC 7396, an explicit
`null` member deletes the member it names. An inline layer naming an id
the style lacks is *ignored*, not appended: an override is a statement
about something that exists, and a publisher who has since removed a
layer has made a change the override has no standing to undo.

0.1.0 said replace-and-append, which defeats the thing the patch is for.
"Change one colour, keep the publisher's stylesheet and its future
updates" is the case every editor hit, and replacing the whole layer
object means the editor must fetch the publisher's style, inline it
entire, and throw away the reference — which is how a cataloged layer
stops tracking its catalog. These merge semantics are QUAC's,
deliberately: QUAC *merges* where this spec replaced, and *ignores*
where it appended.

**The boundary with QUAC.** QUAC is the sibling STAC profile for
interactive catalog clients, and the two are meant to compose rather than
overlap. This spec owns the **map**: `basemap`, the camera (`view`,
`extent`, `interaction`), `projection`, `slot`, layer order, and lineage
(`derived_from`, `uses`, `provenance`). QUAC owns **forms and field
rules** — how a client collects input about a dataset and what it does
with it. Where both could plausibly define a field, the one that decides
a picture is this spec's and the one that decides a control is QUAC's.

MapLibre style JSON is the single style encoding of this spec. From a
referenced style document, **only `layers`, `sprite`, `glyphs` and
`font-faces` apply**; `sources`, `center`, `zoom`, `bearing`, `pitch`,
`projection`, `terrain`, `sky` and `light` are ignored.

**Binding rules** (which style layers draw the source):

- If the source has named layers (vector tiles), only style layers whose
  `source-layer` exists in the data apply — tested against the data
  itself, further restricted by `source_layers` when given.
- If the source is a single set of features (GeoJSON, GeoParquet,
  FlatGeobuf), `source-layer` is ignored and all style layers that can
  draw the data apply.

This lets one stylesheet serve both the tiled and the file form of the
same data. Style-layer `minzoom`/`maxzoom`/`visibility` apply in addition
to the Layer Object's fields.

**A style's meaning includes the layers it does not contain**: a `line`
layer with no `fill` layer over polygons is an outline, full stop.
Clients mapping styles onto single-symbol symbology models MUST NOT
synthesize drawing rules for geometry kinds the style leaves unstyled —
an outline-only style over polygons MUST NOT gain a fill.

**Bind optimistically.** Testing `source-layer` against the data means
reading a tile, and a style is built before any tile is fetched. Clients
MAY bind every style layer before the data arrives and let the ones
naming a missing `source-layer` draw nothing: a style layer bound to
a source-layer that is not there is harmless — it is the *unbound* layer
that loses the map. `source_layers`, when present, is **authoritative**:
a client MUST restrict binding to it without fetching anything, which is
the whole reason to publish it. 0.1.0 left the fallback unstated and
implementations split between binding everything and binding nothing.

**A style layer naming no `source-layer` at all is kept**, even under a
`source_layers` restriction: the restriction says which of the data's
layers are in play, not that a style layer must name one, and the
optimistic rule above governs — an unbound layer is the one that loses
the map. Clients SHOULD report how many of the stylesheet's layers the
restriction left unbound, so a reader who sees less than they expected
learns it was `source_layers` and not the style. Both readings of
"restrict binding to it" were implemented; this is the one that keeps a
map on screen.

If no `style` is given for a data source, clients use the
[default portrayal](#default-portrayal).

#### Style dialect

**The style encoding of this spec is the MapLibre style specification —
[`@maplibre/maplibre-gl-style-spec`](https://github.com/maplibre/maplibre-gl-js/tree/main/src/style-spec)
(BSD-3-Clause) — and not Mapbox's.** "Mapbox style JSON" and "MapLibre
style JSON" were the same document once and are not now: Mapbox v3's
`imports`, `fragment`, `lights` and `fog` have no MapLibre equivalent,
and this spec already argues that `fog` is a Mapbox spelling (MapLibre
puts fog inside `sky`), which concedes the distinction is load-bearing.
The licence makes the choice as well as the divergence does:
`@mapbox/mapbox-gl-style-spec` is published under the Mapbox Terms of
Service, conditional on an account in good standing, which no
specification can require of its implementers.

The optional root field `style_spec` records the dialect in the document,
so a reader in 2030 does not have to date the file to know what a
stylesheet in it meant:

| Field       | Type   | Description |
| ----------- | ------ | ----------- |
| dialect     | string | **REQUIRED** when `style_spec` is present. `"maplibre"` is the only value defined in 0.1. |
| min_version | string | The lowest style-spec version that renders this document's styles as authored, e.g. `"8"` or a MapLibre release. A client older than it SHOULD report `approximated`. |

**`style_spec` absent means `{"dialect": "maplibre"}`.** It is a field
for stating what is already true, not a switch: nothing in 0.1 reads a
non-MapLibre dialect, and a document declaring one is not a conforming
0.1 document.

#### Default portrayal

[examples/default-portrayal.style.json](examples/default-portrayal.style.json)
is **the** normative default portrayal: a Layer Style profile document
with a fill, a line and a circle layer keyed on geometry type, in neutral
colours. Clients rendering a **feature source** (`geojson`,
`flatgeobuf`, `geoparquet`) with no `style` MUST draw it as that document
describes, up to their own translation loss. It costs one JSON file and
removes a class of "why does it look different here" reports: 0.1.0 said
only "clients use a default portrayal", so two conforming clients
rendered the same style-less layer in different colours — for exactly the
documents most likely to be machine-generated.

For a **tiled vector source** with no `style` and no `source_layers`
there is nothing to default to: the document never names the layers
inside the archive, so a client cannot write even a geometry-keyed
style. Reporting the layer [`skipped`](#layer-status) with that as the
reason is conforming, and is what a client SHOULD do rather than
range-read an archive to invent a portrayal. With `source_layers` given,
apply the default portrayal to each named layer.

**Where portrayal is a separate step, `approximated` instead.** A
renderer that builds a layer object from a source and decides its
symbology afterwards already has the tiles on screen, in its own
symbology, by the time the style step runs; calling that `skipped` would
describe something the reader can plainly see. Such a client MUST report
`approximated` with the same reason. The two words stay truthful because
`skipped` keeps meaning *not drawn and not attempted*: a client that has
attempted nothing says `skipped`, a client that cannot un-attempt its
own layer construction says `approximated`.

#### maplibre-style as an overlay

A `maplibre-style` source is usually a basemap, but it is a legal
overlay, and a whole stylesheet brings its own sources, ids and ordering.
Clients MUST:

1. **Namespace its sources** under `<layer.id>:` — every source id
   becomes `<layer.id>:<source-id>`.
2. **Namespace its layer ids** the same way, `<layer.id>:<style-layer-id>`,
   matching merge rule 1.
3. **Rewire** every style layer's `source` to the namespaced name.
4. **Drop its `background` layer.** A background covers everything below
   it, which for an overlay means the basemap.
5. Apply the Layer Object's `slot`, `visible`, `opacity` and
   `minzoom`/`maxzoom` to **all** of its layers, not just the first.

Its `center`, `zoom`, `bearing`, `pitch`, `projection`, `terrain`, `sky`
and `light` are ignored, as for a basemap; its `glyphs` and `sprite`
enter the document-wide merge below. A renderer that cannot host a second
whole stylesheet reports the layer [`skipped`](#layer-status) — this is
architectural, not a bug.

#### Layer Style profile

A **layer style** is the recommended form for a stylesheet referenced by
`style.href`: a valid MapLibre style document that is *pure portrayal*,
publishable next to a dataset (e.g. as a STAC asset with role `style`)
and bindable to any source holding that data. A conforming layer style:

- contains only `version`, `name`, `metadata`, `layers`, and optionally
  `sprite`, `glyphs`, `font-faces` — no `sources`, `center`, `zoom`,
  `bearing`, `pitch`, `projection`, `terrain`, `sky`, `light`;
- sets `source` on every style layer to the reserved name `data` (the
  binding source is supplied by whatever applies the style, which
  replaces the layer's source regardless of its name);
- keeps `source-layer` where the data has named layers, per the binding
  rules.

Because it is a MapLibre style minus its `sources` — not a dialect —
MapLibre tools read it once a consumer injects a `data` source (one JSON
assignment). Note that the strict MapLibre validator requires root
`sources`, so a profile file alone fails that check; validate the bound
form. Readers of this spec MUST accept full style documents too, applying
the four-key rule above; the profile just lets publishers promise there
is nothing to ignore. The inline `style.layers` form is this profile
minus the envelope.

The same profile is proposed to Portolan as the "Portolan style"
([portolan-sdi/portolan-spec#338](https://github.com/portolan-sdi/portolan-spec/pull/338));
the two definitions are intended to stay identical.

**Merge rules** (how multiple layers' styles become one rendered map):

1. **Ids**: clients MUST namespace each applied style layer's `id` to a
   document-unique value; `<layer.id>:<style-layer.id>` is RECOMMENDED.
   (Two Layer Objects may reference the same stylesheet.)
2. **Sources**: a style layer's `source` is ignored and replaced by the
   Layer Object's source; stylesheets SHOULD omit `source`.
3. **Glyphs**: a MapLibre map has a single `glyphs` template. Precedence:
   the basemap's `glyphs`, else the first layer (in `layers` order) whose
   stylesheet declares one. `font-faces` entries from all stylesheets
   merge, and are the portable way to ship fonts with a style.
4. **Sprites**: clients merge sprites using MapLibre's multi-sprite form,
   assigning each stylesheet's sprite the owning `layer.id` as its sprite
   id and rewriting string-literal `icon-image`/`fill-pattern`/
   `line-pattern` values accordingly. Icon names built from expressions
   cannot be rewritten — a known limitation; stylesheet authors SHOULD
   use literal names.
   - **The basemap's sprite id is `default`**, MapLibre's reserved
     unprefixed sprite. Once any layer stylesheet contributes a named
     sprite, MapLibre requires every sprite to be named, including the
     basemap's, and the basemap's own icon names are unprefixed — so
     `default` is the only id that leaves them resolvable.
   - MapLibre separates sprite id from icon name with `:`, so a
     `layer.id` containing `:` produces an unresolvable icon name. Layer
     ids SHOULD avoid `:`. A client meeting one in a layer whose
     stylesheet declares a sprite MUST reject the document rather than
     render it with silently missing icons — a missing icon looks like a
     data problem and sends the reader hunting in the wrong place.

### Group Object

| Field           | Type   | Description |
| --------------- | ------ | ----------- |
| id              | string | **REQUIRED.** Referenced by Layer `group`. |
| title           | string | Title for the layer switcher. |
| parent          | string | `id` of another Group Object, making this group its child. Absent means the group sits at the top level. A value matching no Group Object is ignored (the group is top-level). |
| visibility_mode | string | `"independent"` (default): layers toggle freely. `"exclusive"`: at most one layer in the group is visible. If more than one member is `visible` when the map loads, clients MUST show only the **last in `layers` order**. An exclusive group MAY have no visible layer (the user can turn the last one off). |

Groups structure the layer switcher only; render order is always the
`layers` array (members of a group need not be contiguous).

**Groups nest, through `parent`.** `groups` stays a flat array; the tree
is the `parent` pointers read over it. Depth is unbounded. A cycle — a
group reachable from itself through `parent` — makes the document
**invalid**; clients MUST NOT follow one, and a client that finds one
SHOULD treat the groups in it as top-level and report at
[map level](#layer-status) rather than hang.

One level does not hold a real layer tree: ArcGIS `GroupLayer` recurses,
and so do QGIS layer trees, QWC2, Masterportal, Tailormap, GeoLibre and
uMap. A `parent` pointer was chosen over a dot-path name (VC Map's
spelling) because a dot-path overloads one string with both identity and
position, so renaming a group rewrites every descendant.

**Depth changes nothing about drawing.** `layers` remains the single
source of draw order at any tree depth — a group is switcher structure,
never a render unit, and a nested group's members may be scattered
through `layers` exactly as a top-level group's may. This is the whole
reason the tree is kept out of `layers`.

The tie-break reads the same way the array does: last in `layers` order
is **top-most on the map**, and therefore the **first row** of a
top-first switcher. "The last one wins" and "the one the reader sees
first" are the same layer.

Toggling within an exclusive group is plain visibility. Whether a client
expresses the result as `visible: false` on the members that are off or
as group state of its own, the reader-visible state is identical, and a
document re-saved either way is the same map. Clients MUST NOT treat
group membership as a second, independent visibility axis.

### Legend Object

Legends are **authored content**, not derived from styles: the publisher
states exactly the entries readers should see. Clients MAY additionally
derive entries from styles, but a provided legend takes precedence —
including where the client drew something else. A client that derives
its legend from its own symbology and cannot reconcile the two SHOULD
show the authored legend anyway, or report the layer
[`approximated`](#layer-status) saying the legend describes a portrayal
it did not draw; silently substituting a derived legend for an authored
one is the one thing it MUST NOT do. The
same object is proposed to Portolan as a standalone mini-spec
([portolan-sdi/portolan-spec#340](https://github.com/portolan-sdi/portolan-spec/pull/340));
the definitions stay identical.

| Field   | Type       | Description |
| ------- | ---------- | ----------- |
| title   | string     | Legend title (often the unit). |
| field   | string     | The attribute (vector) or band (raster) the entries classify; lets clients wire the legend to filtering without parsing expressions. |
| entries | \[[Legend Entry](#legend-entry)] | **REQUIRED,** at least one. |

#### Legend Entry

| Field  | Type   | Description |
| ------ | ------ | ----------- |
| label  | string | **REQUIRED.** |
| symbol | object | **REQUIRED.** Tagged union on `type`, below. |
| values | \[any] | Which data values of the Legend's `field` this entry covers: discrete values (`["CA", "OR"]`), or `[min, max]` pairs for ranges (`[[0, 100], [100, 500]]`). |

`values` is what makes a legend clickable. `field` already names the
attribute an entry classifies; `values` says which of its values the
entry stands for, which is the other half a client needs to turn a
legend row into a filter without parsing the style's expressions. It
closes the gap a derived legend cannot: a `match` expression has
categories but no labels, so a legend derived from it "MAY produce a
legend less informative than no legend", while an authored entry with
both a label and its values is wired to the data. Give `field` whenever
`values` is present; an entry with `values` and no `field` names values
of nothing.

Symbol types (colors are CSS color strings; lengths are CSS pixels):

| `type`     | Required fields | Optional fields |
| ---------- | --------------- | ---------------- |
| `fill`     | `color`         | `opacity` (0–1), `outline` (color), `outline_width` |
| `line`     | `color`         | `width` (number, default 2), `dash` (\[number], as MapLibre `line-dasharray`), `opacity` |
| `circle`   | `color`         | `radius` (number, default 5), `outline` (color), `outline_width`, `opacity` |
| `gradient` | `stops` (\[{`color`, `value`?}], ≥ 2, in order) | — (`value` labels the stop; give it on all stops or none) |
| `image`    | `href`          | — |

### Popup Object

What a layer shows about a feature. Two Layer fields carry this shape:
`popup`, shown on click (or tap), and `tooltip`, shown on hover. A
layer may have both — the common pattern is a name on hover and the
details on click. Clients without hover (touch) ignore `tooltip`; the
popup still works.

| Field      | Type      | Description |
| ---------- | --------- | ----------- |
| attributes | \[string] | **REQUIRED.** Property names to show, in order. Clients label them with the property name unless the data's metadata (e.g. `table:columns`) provides titles/units. |

**`popup.trigger` is removed.** Its only job was choosing between
these two behaviors, and a field per behavior replaces the mode
switch. Clients MAY read the 0.1.0 spelling as a legacy alias
(`trigger: "hover"` reads as a tooltip); publishers MUST NOT write it.

**`highlight`** is the third interaction field on the Layer, a boolean
defaulting to `false`: when `true` the client SHOULD indicate the
feature under the cursor, in whatever way its renderer offers. The
core deliberately does not say how — there is no `feature-state`
dependency — but stable feature ids are what make it reliable; see
[Feature identity](#feature-identity). A client that cannot indicate
the feature MUST report the layer [`approximated`](#layer-status).

The core says *what* to show and nothing about presentation or richer
content — computed labels, docked panels, media, trigger
customization — which are [extensions/popups](extensions/popups).

### Link Object

Same shape as a STAC link: `href`, `rel`, `type`, `title`.

Relation types with defined meaning here (`derived_from` is shared with
STAC; `uses` is **coined by this spec**, not IANA-registered):

| rel            | Meaning |
| -------------- | ------- |
| `self`         | Canonical URL of this map document. Also the base for relative references. |
| `derived_from` | The map document this map was forked/remixed from. Publishers SHOULD set `type` so crawlers don't mistake the target for a STAC Item. |
| `uses`         | A dataset (STAC Item/Collection or other record) used by this map. Publishers SHOULD include one per distinct `provenance.href`, with `type` set. |
| `thumbnail`    | A preview image. |
| `license`      | Full license text. |
| `describedby`  | A landing/about page for the map. |

## Zoom and scale conventions

Every zoom in this spec is a WebMercatorQuad zoom level, regardless of
`projection`. The conventions differ per field — each matching the thing
it mirrors — so they are collected here rather than left one table apart.

| Field | Meaning | Bound |
| ----- | ------- | ----- |
| `view.zoom` | The opening zoom. | Not a bound; a position. |
| `extent.zoom_range` | `[min, max]`: the zooms the reader can reach. | **Both inclusive** (`min <= zoom <= max`) — matching MapLibre's map `minZoom`/`maxZoom` options. |
| Layer `minzoom` | Layer hidden below this zoom. | **Inclusive** (shown at `zoom >= minzoom`). |
| Layer `maxzoom` | Layer hidden from this zoom up. | **Exclusive** (shown at `zoom < maxzoom`) — matching MapLibre style-layer semantics. |
| `xyz` `min_tile_zoom` | Lowest zoom tiles exist for. | **Inclusive.** |
| `xyz` `max_tile_zoom` | Highest zoom tiles exist for; clients overzoom above it. | **Inclusive.** |
| Style-layer `minzoom`/`maxzoom` | MapLibre's own, applied in addition to the Layer's. | Inclusive / exclusive, as MapLibre defines. |

Two of these are spelled `maxzoom` and they agree: the Layer's is
exclusive, the `xyz` one inclusive, and they are about different things
(what to draw, and what exists). The reader's own ceiling used to be a
third `maxzoom`, spelled like the Layer's and meaning the opposite; it
is now `extent.zoom_range`, which cannot be misread as either. This is
the field implementers get wrong, and the bug appears at exactly one
zoom level, which is why the table exists.

One latitude, stated here so a reader of the table sees it: a client
whose zoom bounds derive from scale denominators MAY treat the Layer's
exclusive `maxzoom` as **inclusive** — the exclusive bound exists only to
match MapLibre style layers, and a one-level edge is not worth a second
scale convention — reporting the layer as
[`approximated`](#layer-status). See
[Zoom, resolution and scale](#zoom-resolution-and-scale).

### Zoom, resolution and scale

Ground resolution, in metres per CSS pixel:

```
resolution = 156543.03392 × cos(latitude) / 2^zoom
```

(The same formula appears in the [Inline profile](#inline-profile-stac)
as the conversion to the STAC maps extension's `min_resolution`/
`max_resolution`.) Scale denominator follows from it:

```
scale_denominator ≈ resolution / 0.00028
```

0.00028 m is the OGC "standardized rendering pixel" (0.28 mm), which is
what WMS, WMTS and SLD scale denominators assume, and what QGIS's own
service code assumes. MapLibre's zoom maths instead assumes a 512 px tile
at 96 dpi (≈ 0.2646 mm per pixel), so the *same* zoom lands at a slightly
different apparent scale in a desktop GIS than in a browser — about 6%.
Clients SHOULD use the OGC pixel when converting to scale denominators
and SHOULD NOT try to correct for the difference.

**The sign flips.** A higher zoom is a larger scale and therefore a
*smaller* scale denominator. So a layer's `minzoom` becomes its
**maximum** scale denominator, and its `maxzoom` becomes its **minimum**
one. In WMS and SLD, `MinScaleDenominator` bounds the zoomed-*in* end and
so pairs with `maxzoom`, not `minzoom`.

**Scale-based bounds are approximate by construction.** `resolution`
depends on latitude, and a scale range is fixed when a layer is built
while the reader goes on panning: a layer with `minzoom: 11` in a map
centred at 48° appears at a different zoom once the reader is at 60°.
A client that works in scale denominators SHOULD evaluate the conversion
at the latitude of `view.center` (or the centre of `extent.bbox`), MUST
treat the resulting bounds as approximate, and SHOULD report the layer as
[`approximated`](#layer-status) when a reader can notice. A client whose
scale is **camera-derived** (a desktop GIS recomputing scale every frame
as the reader pans) MAY instead use a fixed equatorial reference — a
`cos(latitude)` baked into a layer's bound goes stale as the reader
moves, which is worse than the error it corrects — and SHOULD report
affected layers as `approximated`; the `view.center` evaluation is for
clients that convert once. Such a client
MAY also treat the exclusive `maxzoom` as inclusive — the exclusive bound
exists only to match MapLibre style layers, and a one-level edge is not
worth a second scale convention. Report it the same way.

## Conformance

Conformance has two directions, and 0.1.0 defined neither. A client that
*reads* a map document and one that *writes* one are held to different
promises, and collapsing them is what made "MapLibre style JSON,
unmodified" read as a wall: an implementer at a portal, a desktop GIS or
a tile renderer correctly concluded their system could not represent a
map document, and stopped. Split, the same sentence is an invitation to
write a converter.

### Consumer conformance

A **conforming consumer** reads a map document and renders it. It MUST:

- resolve every source type it claims to support, and report every one
  it does not as [`skipped`](#layer-status) with the type as the reason
  — never fail the document;
- evaluate every stylesheet in the
  [core style profile](#core-style-profile) below, to the letter;
- honour `layers` order, `visible`, `opacity`, Layer
  `minzoom`/`maxzoom`, `view` and `extent`;
- honour `slot` or report the affected layers per
  [Degraded placement](#degraded-placement);
- **report every loss**, per layer or at map level, using the
  [status vocabulary](#layer-status) — an `approximated` with a reason
  is conforming; a silent approximation is not.

The last is the whole of it. A consumer may be unable to do almost
anything in this list and still conform, provided a reader is told. What
it may not do is draw something other than the document and call it the
document.

### Exporter conformance

A **conforming exporter** writes a map document from its own model. It
MUST:

- write a document that validates against the JSON Schema, with every
  REQUIRED field present and every reference absolutized;
- write no credentials (see [Credentials](#credentials)) and no `local`
  source in a published document (see [local](#local));
- **declare what it dropped.** An exporter MAY be lossy — most will be,
  because most systems carry symbology, tools and state this spec has no
  field for — but it MUST surface a list of what did not survive, in
  terms its user can act on ("3 layers used labels with expressions this
  export cannot represent"), at export time.
- **declare what it carried.** A field the exporter stashed on open and
  wrote back byte for byte, having never represented it and never let
  the user edit it, is a third thing: nothing was dropped, and yet the
  user spent a session looking at a map whose legend, popup, provenance
  or attribution the client never drew — and a layer they added got none
  of it. An exporter MUST surface carried fields too, **distinct from
  dropped**, and one note per class of field is enough ("`legend` on 4
  layers: written back exactly as given; this client holds no legend
  state"). A client that says nothing because it lost nothing is
  arguably conforming and is certainly less useful.

Dropped, carried, represented are the three fates of a field, and only
the last needs no note.

An exporter MUST NOT silently write a document that looks complete and
is not. A converter from ArcGIS Web Map JSON that drops `popupInfo`
formatting and says so is conforming; one that drops it quietly is not,
because the next reader has no way to know the map they are looking at
is partial.

### Core style profile

The **core style profile** is the subset of MapLibre style JSON that a
conforming consumer MUST evaluate. It exists so that conformance is a
check a validator can run on a document, rather than an argument about a
renderer at runtime — and so a publisher can promise a stylesheet will
render the same everywhere, which is what "MapLibre style JSON,
unmodified" implied and could not deliver.

**Layer types.** `fill`, `line`, `circle`, `symbol`, `raster`. A
consumer MUST evaluate all five. Everything else the style spec defines
— `fill-extrusion`, `heatmap`, `hillshade`, `color-relief`,
`background` in an overlay — is outside the profile.

**Expressions: the lookup-table subset, REQUIRED.** These are pure
functions of a feature's properties and the zoom, which is why they
port: every renderer family surveyed can evaluate them, and a style
built from them needs *zero* translation to reach Esri's published
capability matrix.

| | Operators |
| --- | --- |
| Data access | `get`, `has`, `geometry-type` |
| Literals | `literal` |
| Comparison | `==`, `!=`, `<`, `<=`, `>`, `>=` |
| Logic | `all`, `any`, `!` |
| Branching | `case`, `match`, `step` |
| Interpolation | `interpolate` with **`["linear"]` only** |
| Null handling | `coalesce` |
| Casts | `to-number`, `to-string`, `to-boolean` |
| Zoom | `zoom`, as the input of `interpolate` or `step` |
| Strings | `concat`, `format` |

**Expressions: the renderer tier, OPTIONAL.** `feature-state`,
`heatmap-density`, `line-progress`, `accumulated`, `collator`,
`resolved-locale`, the trigonometric and arithmetic operators,
`interpolate` with `exponential` or `cubic-bezier`, `image`,
`within`, `distance`, `index-of`, `slice`, and everything else. A
consumer MAY support any of them. When a style it renders **uses** an
operator outside its own support, it MUST report the layer
[`approximated`](#layer-status) naming the operator. `zoom` outside
`interpolate`/`step` is in this tier too: `["zoom"]` read as a bare
value is the one structural loss measured across the renderer families,
because it is a function of the frame rather than of the feature.

**Membership is checkable.** A stylesheet using only the profile's layer
types and only the REQUIRED operators is a **core-profile style**;
validators can decide this from the file, and publishers SHOULD say so
where they publish stylesheets beside data. A style outside the profile
is still a valid stylesheet and still renders in MapLibre — it just
carries no promise about anywhere else.

## Layer status

Clients SHOULD expose a per-layer status, and SHOULD use these terms for
it, so that one broken map opened in two clients is described the same
way. The vocabulary is closed and deliberately small:

| Status | Meaning |
| ------ | ------- |
| `loading` | The layer's source or style is being fetched. |
| `loaded` | Drawn as the document asks. |
| `approximated` | Drawn, but not as authored. **Carries a reason.** |
| `hidden` | Not drawn because `visible` is `false`, or the reader turned it off. |
| `hidden-by-group` | Not drawn because an exclusive group gave the slot to another member. SHOULD name that member. |
| `skipped` | Not drawn and not attempted — an unsupported source type, a CRS the client cannot reproject, a tiled source with no style and no `source_layers`. **Carries a reason.** |
| `failed` | Attempted and did not load — 404, CORS, a corrupt archive. **Carries a reason.** |

Rules:

- `hidden` and `hidden-by-group` are separate because readers ask
  different questions about them ("I turned that off" versus "why did
  that one go away").
- `skipped` and `failed` are separate because one is a fact about the
  client and the other a fact about the server.
- `skipped` means *not attempted*, which is why a renderer that has
  already built and drawn a layer before styling runs reports
  `approximated` where this spec otherwise says `skipped` — see
  [Default portrayal](#default-portrayal). The reason is the same; only
  the word that would have been a lie changes.
- Where a client renders a delivery other than the canonical `source`
  (see [Alternate deliveries](#alternate-deliveries)), or applies a
  degraded `slot` placement (see [Rendering](#rendering-a-map-document)),
  or cannot honour a style construct, the status is `approximated` with a
  reason naming what changed — not `loaded`.
- A status is a client-side report, not a document field. Nothing here is
  written into a map document.

**Map-level status.** Some conditions have no layer to report against:
an unenforced `extent`, an ignored `projection`, an unsupported
document-level field. Clients SHOULD report these at **map level** with
the same vocabulary — a map-level status list mirroring the per-layer
one, where `approximated` with a reason is the common case. The
vocabulary does not grow a second spelling for the document; only the
subject changes.

> The vocabulary is taken from the clients that independently invented
> one: `cng-map-remix`'s `packages/map-doc/src/status.ts` uses exactly
> these seven terms, and RustGIS reports per-layer loss as a `Report` of
> `approximated(layer, reason)` notes, proposing `skipped` /
> `approximated` / `ignored` as the three words a spec should define.
> (`ignored` — unknown fields, with a count — is a property of the
> document, not of a layer, and is left to validators.) Where every
> implementation ships its own words for "the server said 404" versus
> "its group gave the slot away", two maps cannot be compared.

## Rendering a map document

The normative client algorithm:

1. **Basemap.** Resolve the basemap layer. For a `maplibre-style` source,
   load the style whole (its `center`/`zoom`/`bearing`/`pitch`/`terrain`/
   `sky`/`light` are ignored; everything else applies). For other source
   types, synthesize a minimal style around the source. Record the index
   of the basemap style's first `symbol` layer **whose layout has a
   `text-field`**, falling back to the first `symbol` layer, else the end
   of the basemap's layers: this is the *label boundary*. (The
   `text-field` test matters on real basemaps: e.g. OpenFreeMap Liberty's
   first `symbol` layer is a road arrow at index 61, while its first
   label is at index 88.)
2. **Overlays, bottom to top.** For each entry of `layers`:
   a. Resolve the source; if the type is unsupported, skip the layer and
      surface a warning.
   b. Resolve the style (fetch `href` or take inline `layers`); apply the
      binding rules; if the layer has no style and a data source, use a
      default portrayal.
   c. Apply the merge rules (namespaced ids, source substitution, glyph
      precedence, sprite namespacing).
   d. Apply Layer `opacity`, `visible`, `minzoom`/`maxzoom`.
   e. Insert the resulting style layers **before the label boundary** if
      `slot` is `"below-labels"` (default), or after all basemap layers
      if `"above-labels"`. Overlays keep their own relative order within
      each slot. A client that cannot interleave does what
      [Degraded placement](#degraded-placement) requires.
3. **Groups.** Enforce exclusive visibility (last visible member wins).
4. **Camera and limits.** Apply `view` (or its default), then `extent` as
   navigation constraints (`extent.zoom_range` bounds the *reachable*
   zooms, both ends inclusive), then `interaction` as gesture settings.
5. **UI.** Build the layer switcher from `groups` order then ungrouped
   layers in `layers` order (top-most first is conventional); show
   attribution of all visible layers; show the map-level legend, then
   visible layers' legends; wire popups per layer. The map's own
   `attribution` belongs to no source and so has no renderer to put it
   in: surfacing it is the embedding application's job, and a rendering
   library SHOULD return it rather than draw it.

### Degraded placement

`below-labels` is **best-effort by architecture**, not by effort. Three
measured renderer families cannot honour it at any level of care:

- a renderer compositing in **its own canvas** above the basemap's
  (overlaid deck.gl: every overlay covers every basemap label, measured
  in `cng-map-deckgl`);
- a renderer with **one layer object per source and one symbol per
  layer** (a desktop GIS, RustGIS), which has no notion of a style layer
  to insert between;
- a renderer whose basemap pipeline **merges runs** of style layers
  sharing a source (OpenLayers via `ol-mapbox-style`: OpenFreeMap
  Liberty's 111 style layers collapse to 3 layers, run sizes 1/1/109,
  with the label boundary buried inside the 109).

Such a client MUST place every overlay **above the whole basemap** and
MUST report each affected layer as [`approximated`](#layer-status) with a
reason saying the slot could not be honoured. It MUST NOT silently place
overlays below the basemap's fills and lines: a `below-labels` overlay
spliced in at the only available boundary disappears under buildings and
casings, which is worse than ignoring the field.

**No basemap, nothing to report.** With no `basemap` in the document
there are no labels for `below-labels` to be below, so placing every
overlay above the whole (empty) basemap loses nothing and no degradation
is owed: a client MUST NOT report `slot` degraded on a basemap-less map.
Read literally, "report each affected layer" fires on every overlay of
every basemap-less map, which trains readers to ignore the report.

The precise path out is a **declared boundary**. A basemap style MAY
declare where its labels begin by including an empty `symbol` layer with
the reserved id `cng:label-boundary`: a layer that draws nothing, in the
minimal legal MapLibre form — `"type": "symbol"`, a `layout` with
`"visibility": "none"` and no `text-field`, referencing any of the
style's sources (with a `source-layer` where that source is vector; the
style spec requires a `source` on every non-`background` layer). Clients
that interleave insert overlay layers **immediately before** this layer
when present, and MUST prefer it to the `text-field` heuristic. Clients
MUST locate it by its id, and MUST NOT locate it by position or index —
a style's layer *count* is never significant in this spec, so adding the
boundary layer (or any other) breaks nothing that keyed on ids. This
costs basemap publishers one layer and removes the guesswork about
someone else's stylesheet — the heuristic held on every basemap tried
across the seven implementations, but a one-off `text-field` on a shield
layer would silently push every overlay to the bottom of the stack.

## Extensions

The core stays small; everything else is an extension, the STAC model:

- An extension is identified by a **JSON Schema URI** listed in the
  document's `extensions` array, and owns a **field prefix** (e.g.
  `maplibre:`). Its fields may appear at any level (Map, Layer, Source,
  basemap) as its schema defines. An extension that adds no document
  fields at all — [session-delta](extensions/session-delta) specifies a
  URL fragment — needs no prefix and is not listed in `extensions`.
- Clients that do not know an extension ignore its fields (the
  unknown-fields rule); validators validate against each listed schema
  they can fetch and ignore the rest.
- **Vendor extensions** are the expected starting point: a client that
  needs options the core deliberately omits (e.g. a MapLibre client
  capturing `light`, `terrain`, `sky`, globe options) publishes them
  under its prefix. An extension that several implementations adopt is a
  candidate to graduate into the core, field names intact. (There is no
  `fog`: MapLibre has no top-level fog object — fog lives inside `sky`.
  Naming a field after another renderer's spelling is how a vendor
  extension goes wrong.)
- **An extension needing a delivery type the core lacks inlines a full
  source object under its own prefix** rather than adding an arm to the
  core's closed source union. `maplibre:terrain` does exactly this: it
  carries a whole `raster-dem` source, because a DEM is not a layer
  anyone draws and adding a source type to serve one renderer's terrain
  would be the tail wagging the dog. If the feature graduates, the
  source type graduates with it.
- **An extension that changes the basemap does not thereby change the
  overlays.** `maplibre:terrain` affects the basemap only; how — or
  whether — overlays drape over terrain is renderer-defined. Measured:
  in one renderer, enabling terrain makes every overlay vanish; in
  another they draw flat and visibly offset from the draped basemap.
- An extension MUST NOT change the meaning of core fields; it may only
  add. A document stripped of all extension fields MUST remain a valid,
  sensible map.

Defined here:

| Extension | Status | What it adds |
| --------- | ------ | ------------ |
| [maplibre](extensions/maplibre) | Proposal | The `maplibre:` vendor extension — light, sky, terrain, projection, transition, paint overrides. |
| [filters](extensions/filters) | Draft | A `filters[]` block for **data** filters: which rows to fetch, as opposed to the draw filter a style layer already carries. |
| [session-delta](extensions/session-delta) | Draft | A canonical fragment encoding of reader session state — camera plus per-layer visibility and opacity — against a referenced document. |
| [annotations](extensions/annotations) | Draft | Text, arrows, ink and placed images, as an inline GeoJSON FeatureCollection with namespaced properties plus groups. |
| [popups](extensions/popups) | Draft | Rich popup/tooltip content as expressions, presentation (docked vs floating, media, links), and behavior (triggers, multi-layer ordering). |
| [controls](extensions/controls) | Stub | Application chrome: which UI controls a viewer draws. Deliberately out of the core. |

The five draft extensions are decisions deferred rather than refused:
each is a thing enough peer formats carry that reserving a shape for it
is worth more than leaving three implementations to coin three. An
extension that implementations adopt is a candidate to graduate into the
core, field names intact — which is the route
[annotations](extensions/annotations) in particular is on.

## Best practice: a maps catalog

To publish a collection of maps, use a STAC Collection whose Items each
represent one map:

- The Item's `assets` include the map document with roles
  `["map", "data"]` (the `map` role is coined here; `data` keeps
  role-blind browsers surfacing it) and type `application/json`, and a
  `thumbnail`.
- The Item's geometry/bbox is the map's `extent.bbox` (or the union of
  layer `bbox` values), and `datetime` is the map's `updated` time.
- The Item mirrors the map's `derived_from`/`uses` links (with `type`
  set), so lineage is visible to STAC tooling without fetching the map
  document.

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

Relative references resolve against the **containing document's**
location. Keys survive copying, moving and URL re-signing of the
containing document — which is why inline mode exists. The
[stac-extensions/maps](https://github.com/stac-extensions/maps)
extension defines this embedding today; the intent is to converge so one
object model serves both modes.

Divergences and conversion rules (v0.1):

- **Zoom vs resolution.** This spec uses `minzoom`/`maxzoom`
  (WebMercatorQuad zoom levels); the extension uses `min_resolution`/
  `max_resolution` in ground meters per CSS pixel. Conversion:
  `resolution = 156543.03392 × cos(latitude) / 2^zoom`, evaluated at the
  latitude of `view.center` (or the center of the extent). If both
  spellings appear in one object, the resolution fields win.
- **Projection.** `projection` ≡ the extension's `proj:code`;
  `proj:wkt2`/`proj:projjson`-only projections have no standalone
  equivalent and are dropped on conversion.
- **View.** The extension has no `view` (only `bbox`): converting
  standalone → inline loses `center`/`zoom`/`bearing`/`pitch`.
- **Reserved names.** `dimensions` (map-level non-spatial dimension
  defaults, keyed on `cube:dimensions` names) and `roles` (`"default"`
  marks the default map among several) are the extension's fields; this
  spec reserves both names for future alignment and defines neither in
  v0.1.
- **Styles.** The extension allows any stylesheet media type; this spec
  is MapLibre-only. Converting extension → standalone MUST reject
  non-MapLibre stylesheet `type`s.
- **Basemap.** The extension has no basemap slot (a basemap is just the
  bottom layer, usually an embedded link). Converting inline → standalone
  MAY promote the bottom layer to `basemap`, but that is a heuristic, not
  a rule.
- This spec's `groups`, `legend`, `popup`, `slot` and provenance links
  have no extension equivalent yet.

## Known gaps

Named here so reviewers don't have to find them:

- The sprite-merge rule can't rewrite icon names built from expressions.
- Basemap label interleaving keys on the first labeled `symbol` layer,
  which is a heuristic. `cng:label-boundary` is reserved for a
  style-declared boundary (see [Degraded placement](#degraded-placement))
  but no basemap publishes it yet.
- `cog` portrayal assumes a client-side renderer; there is no portable
  way to delegate to a tiler.
- `attribution` allows "HTML or plain text" with no way to tell which.
- `thumbnail` carries no dimensions, aspect ratio or media type, so a
  gallery cannot lay a card out before the bytes arrive.
- `popup.attributes` has no "everything the data has" option, so a
  reader clicking a feature with none of the named attributes gets an
  empty popup. Vector-tile properties vary by tile and by zoom, which
  makes an exhaustive list impossible to author.
- Annotations are an [extension](extensions/annotations), not core, and
  **parametric geometry** is unsolved in it either way: a circle an
  author draws is a circle until it is saved, and then it is a polygon.
- Antimeridian-crossing `bbox`/`extent` behavior is unspecified.
- Non-spatial dimensions (`time` sliders etc.) are deferred; `time` is
  [reserved](#map-object) and undefined. The interim pattern is dated
  layers in an exclusive group.
- There is **one basemap slot**, which forces every editor to bake a
  tile vendor into itself — both editors here shipped a basemap switcher
  and both apologised for it. `basemaps[]` with a `selected` id, a lone
  `basemap` being the one-element case, is planned for 0.2.
- Legends are authored only. GeoLibre's derive-plus-overrides — store
  the user's edits as overrides over a legend derived from the style, so
  they survive a layer change — is the better design and waits on 0.2.

## Design notes

See [docs/2026-12-30-cng-map-design.md](docs/2026-12-30-cng-map-design.md)
for the full rationale, the survey of prior art (OWS Context, ArcGIS Web
Map JSON, GeoNode, Felt, kepler.gl, GeoLibre, squidmaps, MapLibre), and
the record of the STAC-only vs. independent-spec discussion.

See [docs/2026-12-30-consolidation.md](docs/2026-12-30-consolidation.md)
for what seven implementations built against 0.1.0 taught the spec: one
lesson per track, the changes that came from them, and the questions
they raised that are not yet decided.

## Samples and examples

The example corpus is split in two, both schema-validated in CI:

- [samples/](samples/) — real, renderable maps. Every href resolves to
  real public data (link-checked in CI), and the client demos sync their
  galleries from here. See [samples/README.md](samples/README.md) for the
  full list; the minimal teaching example is
  [samples/simple.map.json](samples/simple.map.json).
- [examples/](examples/) — teaching documents whose URLs are deliberate
  placeholders (`*.example.com`), labeled as such in each description and
  not meant to render:
  - [examples/remix.map.json](examples/remix.map.json) — a fork of a map
    with provenance links, groups, legend, COG + GeoParquet layers
    (pairs with the STAC example).
  - [examples/maps-catalog](examples/maps-catalog) — a STAC Collection +
    Item publishing a map.
  - [examples/default-portrayal.style.json](examples/default-portrayal.style.json)
    — the normative [default portrayal](#default-portrayal), as a Layer
    Style profile document. Not a map.
