# Cloud-Native Map Specification

- **Title:** Cloud-Native Map
- **Version:** 0.1.0 (strawman; see [Known gaps](#known-gaps))
- **Media type:** `application/json` (optionally with
  `profile="https://cholmes.github.io/cng-map-spec/v0.1.0"`); a dedicated
  media type may be registered if the spec graduates
- **File suffix:** `.map.json`
- **JSON Schema:** [json-schema/schema.json](json-schema/schema.json)
- **Validator:** [validator/](validator/), schema plus lint rules, in the browser
- **Conformance suite:** [conformance/](conformance/), fixture documents
  paired with the behaviour a client must produce, for the rules no schema
  can check
- **Rationale:** [docs/rationale.md](docs/rationale.md): why each rule
  is what it is, the prior-art survey, and what the implementations taught
- **Status:** Draft for discussion

A **map document** describes an ordered set of layers over a basemap,
with an opening view, metadata, and room to grow. It is a single JSON
file that is **resolvable from the document alone**: every reference is
a direct URL. There is no catalog lookup, no registry of service
profiles, no capabilities document, and no second specification to
implement.

It is what [OWS Context](https://www.ogc.org/standards/owc/) aimed at,
rebuilt for the cloud-native geospatial stack: layers point directly at
[COG](https://cogeo.org), [PMTiles](https://protomaps.com/docs/pmtiles),
[GeoParquet](https://geoparquet.org), FlatGeobuf, GeoJSON, TileJSON and
tile services; drawing rules are
[MapLibre style](https://maplibre.org/maplibre-style-spec/) JSON,
unmodified (the [styles extension](extensions/styles)). A map records
which map it was forked from and which datasets it uses (the
[provenance extension](extensions/provenance)), and a collection of maps
is published as an ordinary [STAC](https://stacspec.org) catalog beside
the data catalog, with the same crawlers and the same browsers.

## Core and extensions

The spec follows the STAC model: a small core that is quick to
implement, and an ecosystem of extensions for everything past it. The
**core** is the map itself (layers, sources, order, camera, metadata),
and a core-only client can open any map document and show the reader
the right data in the right place. Styling, legends, popups, groups,
projections, lineage and OGC services are **official extensions**,
specified in this repository (see [Extensions](#extensions)).

A document SHOULD list the identifier of every extension it uses in its
`extensions` array. Official extensions own field names without a
prefix (`style`, `legend`, `projection`, …); the core reserves those
names, so a document is unambiguous whether or not the declaration is
present, and a 0.1 consumer accepts documents that omit it. Clients
that do not implement an extension ignore its fields, which is always
safe: every official extension is designed so that the document without
it is the same map, more plainly dressed.

## Relationship to STAC

This spec is independent of STAC but designed to compose with it:

1. **Provenance**: the [provenance extension](extensions/provenance)
   points each layer at the STAC Item or Collection its source came from.
2. **Cataloging maps**: the recommended way to publish many maps is a
   STAC Collection whose Items each carry a map document as an asset with
   role `map` (see [Best practice: a maps catalog](#best-practice-a-maps-catalog)).
3. **Inlining**: the same Map and Layer objects can be embedded in a STAC
   Catalog/Collection/Item with document-local references (`asset`,
   `link`, `render` keys) in place of `source.href`, which is what the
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
- **Relative references** (`source.href`, link `href`s, `thumbnail`, and
  the reference fields extensions add) resolve against the map's `self`
  link if present, otherwise against the URL the document was retrieved
  from. A document with no retrieval URL (a local file, a document
  packed into a link) has no base and MUST use absolute references.
  Clients that fork or re-save a map to a new location MUST absolutize
  all relative references first. See
  [Resolving references](#resolving-references) for the cases that have
  bitten implementations.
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
| thumbnail   | string                            | Optional preview image for galleries and link cards. SHOULD be a URL to a small image, absolute or relative to the document; when publishing a map as a file, the convention is a sibling image (e.g. `map.thumbnail.webp`) referenced by relative URL. A `data:image/...` URI is permitted for a fully self-contained document but SHOULD be at most 8 kB; clients MAY strip or regenerate a data-URI thumbnail, and SHOULD NOT include one in a document meant to be shared as text. Clients SHOULD show the thumbnail when present and MAY render their own preview when absent. |
| view        | [View Object](#view-object)       | The opening camera: `bbox`, or `center` + `zoom`. Default: fit `extent.bbox` if present, else the union of layer `bbox` values that are present, else the world. |
| extent      | [Extent Object](#extent-object)   | Constraints on where/how far the reader can navigate. |
| basemap     | [Layer Object](#layer-object)     | The basemap. Uses the same Layer shape; commonly a `maplibre-style` or `xyz` source. `slot` and `minzoom`/`maxzoom` are ignored on the basemap. See [Rendering](#rendering-a-map-document) for how overlays interleave with basemap labels. |
| layers      | \[[Layer Object](#layer-object)]  | Overlay layers, **bottom to top**: `layers[0]` draws first and sits at the bottom, the last entry draws last and sits on top. MAY be omitted or empty — a map with no layers and no basemap is a valid blank canvas (editors start there), shown as an empty world. |
| links       | \[[Link Object](#link-object)]    | Typed relations. (A preview image goes in `thumbnail`, not a link.) |
| extensions  | \[string]                         | Identifiers (JSON Schema URIs) of the [extensions](#extensions) this document uses. |

**Display and coordinates.** Coordinates are WGS 84 and display is Web
Mercator (`EPSG:3857`; clients MAY present the content on a globe).
`view.zoom` and all `minzoom`/`maxzoom`/`zoom_range` fields are defined
against the WebMercatorQuad tiling scheme. Other display projections
are the [projections extension](extensions/projections).

**Reserved names.** Official extensions own these root names:
`projection` ([projections](extensions/projections)), `interaction`
([controls](extensions/controls)), `groups`
([groups](extensions/groups)), `legend` ([legends](extensions/legends)),
`style_spec` ([styles](extensions/styles)). `bookmarks`, `time` and
`active_layer` are reserved and **undefined in 0.1**: a conforming
document MUST NOT use them, and a client MUST NOT assign them a meaning
of its own (each is a thing several peer formats carry under different
spellings; see the [rationale](docs/rationale.md)). `bookmarks` will be
defined in 0.2 as a list of named views. `dimensions` and `roles` are
reserved for alignment with the
[inline profile](#inline-profile-stac).

**The `layers` array runs bottom to top; a layer switcher conventionally
displays it top-first.** The *render* order is `layers` as written
(first = bottom), and the *switcher* order is its reverse (last = first
row). Everything else keyed on order (slot insertion, the groups
extension's exclusive tie-break) follows the render order.

3D terrain, sky and fog are out of scope for v0.1; `view.pitch` still
applies, e.g. for tilted views of extruded data.

### View Object

Either `bbox`, or `center` **and** `zoom`.

| Field   | Type      | Description |
| ------- | --------- | ----------- |
| bbox    | \[number] | The opening view as a bounding box in WGS 84, 4 numbers. Clients fit it to the viewport. |
| center  | \[number] | `[longitude, latitude]` in WGS 84. REQUIRED with `zoom` if `bbox` is absent. |
| zoom    | number    | Zoom level (0–24, WebMercatorQuad). REQUIRED with `center` if `bbox` is absent. |
| bearing | number    | Degrees clockwise from north. Default `0`. |
| pitch   | number    | Degrees from nadir. Default `0`. |

**`bbox` wins when both forms are present**: it is the
viewport-independent spelling an editor can write without knowing the
reader's window, so a document carrying both is one an editor re-saved,
and the box is the authored intent. `bearing` and `pitch` apply to
either form. The same box in `extent.bbox` is a navigation limit, not an
opening view; they are different fields on purpose.

A strictly 2D client SHOULD ignore a non-zero `pitch` and report
`approximated` at [map level](#layer-status) **once**, not per layer.

### Extent Object

Constraints on the reader's navigation, distinct from the opening `view`.

| Field      | Type      | Description |
| ---------- | --------- | ----------- |
| bbox       | \[number] | Maximum bounds in WGS 84, 4 or 6 numbers as in STAC. Clients SHOULD prevent panning beyond it. |
| zoom_range | \[number] | `[min, max]`, the zooms the reader can reach, **both inclusive** — the reader can zoom *to* either end, matching MapLibre's map `minZoom`/`maxZoom` options. `max` MUST be ≥ `min`. |

`zoom_range` replaces an earlier `extent.minzoom`/`extent.maxzoom`
spelling, which looked like a Layer's pair while meaning something
different (inclusive where the Layer's is exclusive). Clients MAY read
the old spelling as a legacy alias; publishers MUST NOT write it.

### Layer Object

One layer: exactly one source plus presentation fields. The `basemap`
uses the same object.

| Field       | Type                                | Description |
| ----------- | ----------------------------------- | ----------- |
| id          | string                              | **REQUIRED.** Unique among all layers (including the basemap) in the document. |
| title       | string                              | Human-readable title, e.g. for a layer switcher. Defaults to `id`. |
| description | string                              | Description; CommonMark MAY be used. |
| attribution | string                              | Attribution shown while the layer is visible. |
| bbox        | \[number]                           | The layer's spatial extent in WGS 84 (4 or 6 numbers). Editors SHOULD write it at save time; it feeds the default `view` and catalog records without fetching sources. |
| source      | [Source Object](#source-object)     | **REQUIRED.** Where the layer's data or imagery comes from. |
| opacity     | number                              | 0–1, default `1`. See [Opacity](#opacity). |
| visible     | boolean                             | Whether the layer is shown when the map loads. Default `true`. |
| minzoom     | number                              | Layer hidden below this zoom (**inclusive**: shown at `zoom >= minzoom`). |
| maxzoom     | number                              | Layer hidden from this zoom up (**exclusive**: shown at `zoom < maxzoom`, matching MapLibre style-layer semantics). MUST be > `minzoom` if both are given. |
| slot        | string                              | Where the layer sits relative to the basemap's labels: `"below-labels"` (default) or `"above-labels"`. `below-labels` is best-effort by architecture — see [Degraded placement](#degraded-placement). |

**Reserved names.** Official extensions own these Layer names: `style`
([styles](extensions/styles)), `legend` ([legends](extensions/legends)),
`popup`, `tooltip` and `highlight` ([popups](extensions/popups)),
`group` ([groups](extensions/groups)), `provenance`
([provenance](extensions/provenance)).

#### Opacity

A Layer's `opacity` multiplies the `*-opacity` paint property of every
style layer the Layer expands to (its own styles-extension layers, or
the default portrayal's). Where such a property is itself an expression,
clients wrap it in a multiplication.

- **A style layer's own `*-opacity` MUST NOT pre-bake the Layer's
  `opacity`.** The two compose at render time, once.
- **The set of opacity-bearing paint properties is renderer-defined**,
  not a closed list: new layer types arrive with the style spec. A
  client that cannot apply `opacity` to a given style layer warns and
  renders it at full opacity; it MUST NOT drop the layer.
- **Whole-layer and per-feature compositing differ visibly** where
  features overlap. Neither is wrong; a client folding opacity into
  per-feature colour SHOULD report affected layers as
  [`approximated`](#layer-status).

A client that cannot apply opacity to a whole embedded stylesheet (a
`maplibre-style` basemap) MAY ignore it, reporting `approximated`.

### Source Object

A tagged union on `type`. The set is **closed per spec version**: new
types arrive by spec revision or by an official extension
(`wms`/`wmts` are the [ogc-services extension](extensions/ogc-services)),
never by open registration. Closed means a conforming *publisher*
writes only defined types and fields; consistent with the unknown-fields
rule, a *validator* MAY warn on unknown source fields but MUST NOT
reject them.

All types:

| Field | Type   | Description |
| ----- | ------ | ----------- |
| type  | string | **REQUIRED.** One of the types below. |
| href  | string | **REQUIRED** (except `geojson` with inline `data` and `local`). Absolute URL, or relative to the map document (see [General rules](#general-rules)). |
| size  | integer | Total transfer size of this delivery in bytes, approximate. See [Size](#size). |
| auth  | object | What the source needs in order to be fetched, never the secret itself: `{scheme, name?}`. See [Credentials](#credentials). |

Reserved on every source: `crs`
([projections](extensions/projections)), `alternates` and `purpose`
([alternates](extensions/alternates)).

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
| `maplibre-style` | A complete [MapLibre style](https://maplibre.org/maplibre-style-spec/) rendered whole (typically a basemap). See the [styles extension](extensions/styles) for overlay use. | — |
| `local`          | Data the reader must supply — a file on the authoring machine, not a URL. Valid in a **working** document, non-conforming in a published one. See [local](#local). | `name` (string, **required**), `media_type`, `size` |

#### local

A `local` source names a layer whose data the document does not carry
and cannot fetch: a file the author dragged in. It has no `href`.

```json
{ "type": "local", "name": "rivers.shp", "media_type": "application/octet-stream", "size": 2847104 }
```

It exists because in a desktop client *most* layers are local files, and
users expect save-and-reopen to work before they publish anything.

- A `local` source is valid in a **working document**: one that stays on
  the machine that wrote it, or in that application's own storage.
- A **published** document (shared beyond the authoring machine, served
  at a URL, posted in a link, written to a catalog) MUST NOT contain
  one. Publishing is where "resolvable from the document alone" is a
  promise. Editors MUST either upload the data and rewrite the source,
  or refuse to publish, and MUST say which layer is the obstacle.
- A client opening a document that contains one reports the layer
  [`skipped`](#layer-status) with `name` as the reason. A client MAY
  offer to re-supply it; `name`, `media_type` and `size` are there to
  let the reader recognise the right file.

#### data_type

`data_type` is REQUIRED on `pmtiles`, `tilejson` and `ogc-tiles`:
without it a client cannot know how to decode the source (or, with the
styles extension, whether a `style` applies), and a wrong guess draws
nothing at all. On `tilejson` (and on `xyz`, where `format` plays this
role) it selects the client's decoding path **before any byte arrives**.
The publisher knows; a reader should not have to range-read a header to
find out.

**Precedence.** `data_type` is a declaration, not the truth. The
archive's or document's own header wins at runtime: a PMTiles
`tile_type`, a TileJSON's `vector_layers`, an OGC tileset's media type.
A mismatch between the two is a **warning, not an error**: the client
renders what the data actually is, and says the document is wrong. A
validator MAY warn on a mismatch it can see and MUST NOT reject a
document for one it cannot. A client that probes the header anyway
(worth doing: it is also the cheapest way to make a broken archive fail
fast) cross-checks and reports.

#### Size

`size` is the total, approximate transfer size of **this** delivery in
bytes: the whole file for a file source, the whole archive for a
`pmtiles` one, and for a service the author's estimate or nothing at
all. It is a hint, never a contract. A 2 GB GeoParquet file and a 2 kB
GeoJSON file are the same shape in a document until fetched; a client
SHOULD use `size` to warn before committing, and MAY refuse a delivery
over a threshold of its own, reporting the layer as
[`skipped`](#layer-status) with the size as the reason.

#### Credentials

**A map document MUST NOT embed credentials** (API keys, access tokens,
signed URLs, SAS query strings, session cookies) in any field, including
inside an `href`. A map document is a thing made to be shared, forked
and cataloged; a token in one is a leak the format invited.

Clients SHOULD warn when a source URL carries **credential-shaped query
parameters** (`key`, `api_key`, `apikey`, `token`, `access_token`,
`sig`, `signature`, `sv`, `se`, `st`, `X-Amz-Signature`, …): on open, so
a reader knows a shared document may carry someone's secret, and on
save, so an editor does not write one. A warning, not a rejection: the
list is a heuristic and a false positive MUST NOT cost the reader the
map.

The field that keeps this rule usable is `auth`, a statement of what the
source *needs*:

| Field  | Type   | Description |
| ------ | ------ | ----------- |
| scheme | string | **REQUIRED.** `"none"` (default if `auth` is absent), `"query-param"`, `"header"`, `"referrer-restricted"`, `"oauth"`. |
| name   | string | The parameter or header name the credential goes in, where the scheme has one, e.g. `"api_key"` or `"Authorization"`. |

A client supplies the credential from its own configuration and MUST
NOT take one from the document. Where it has none, it reports the layer
[`skipped`](#layer-status) with the scheme as the reason, which is a
sentence a reader can act on ("this map needs a MapTiler key") rather
than a 401 they cannot.

#### ogc-tiles

`href` is the tileset resource, and the template lives in its links:
clients MUST read the **templated `item` link**, the first `item` link
whose `href` carries `{tileMatrix}`/`{tileRow}`/`{tileCol}` (or the XYZ
spelling), and MUST NOT guess a path from `href`.

Rewriting `{tileMatrix}/{tileRow}/{tileCol}` to `{z}/{y}/{x}` and
handing the result to an XYZ reader is valid **only for
WebMercatorQuad-like matrix sets**: those whose matrix ids are the zoom
level and whose rows run north to south. For any other
`tile_matrix_set`, a client without a real tile-matrix-set
implementation MAY report the layer [`skipped`](#layer-status) naming
the matrix set, which is the conforming answer rather than drawing
tiles in the wrong places.

#### Rendering COGs

Clients SHOULD render `cog` sources client-side; the render parameters
are **portrayal hints, not a service contract**. A client MAY instead
use a tiling service that honors the same parameters, but the document
does not name one: a map whose COGs must be served by a specific tiler
is not portable. Note the asymmetry this creates by design: a raster
layer's portrayal lives in its `source` (render parameters), a vector
layer's in the styles extension's `style`; editors restyle rasters by
editing the source object.

**Required core.** A client that renders `cog` sources at all MUST
honour `bidx` (band selection), `rescale` (value range per band),
`nodata` and `resampling`. These are pixel maths, and a source that
needs them is unreadable without them: a single-band COG with a
`rescale` dropped renders black or blank, with no error. A client that
cannot honour one of the four MUST report the layer as
[`approximated`](#layer-status), naming it.

**Optional hints.** `colormap_name`, `colormap`, `color_formula`,
`expression` and any other render-extension field are MAY. A client
that cannot apply one reports `approximated` (it drew something else)
or `skipped` (it drew nothing) with the field named. `colormap_name`
values are **matplotlib colormap names**; approximations are allowed
and expected, as long as the client says so. The explicit `colormap`
object is unambiguous and publishers SHOULD prefer it where exactness
matters. `color_formula` and `expression` are rio-tiler operator
languages with no normative grammar; dropping them loudly is
conforming.

**Parameters live in sibling fields only.** Never in the `href`'s query
string and never in its fragment. A reader takes `href` as an opaque
URL to the GeoTIFF.

**CRS.** A COG's CRS is internal to the file. A client that cannot
reproject MUST report the layer [`skipped`](#layer-status) with the CRS
as the reason, rather than drawing it in the wrong place. (The
[projections extension](extensions/projections)'s `crs` hint lets it
decide before fetching the header.)

#### Feature identity

A stable per-feature id is what makes hover and selection work, and
what lets a reader's selection survive a re-save or a round-trip
through another client. Publishers SHOULD give features stable ids (in
the `id` member for GeoJSON and FlatGeobuf, in the feature id for
vector tiles, in a column named by the data's own metadata for
GeoParquet) and SHOULD keep them stable across releases. Clients MUST
NOT invent ids that outlive a session: an index into whatever arrived
first is not an identity, and two clients will disagree about it.

### Default portrayal

[examples/default-portrayal.style.json](examples/default-portrayal.style.json)
is **the** normative default portrayal: a stylesheet with a fill, a
line and a circle layer keyed on geometry type, in neutral colours
(it is a [Layer Style profile](extensions/styles/README.md#layer-style-profile)
document, but applying it needs no style machinery: three fixed rules).
Clients rendering a **feature source** (`geojson`, `flatgeobuf`,
`geoparquet`) with no applicable style MUST draw it as that document
describes, up to their own translation loss, so two conforming clients
show the same style-less layer the same way.

For a **tiled vector source** with no applicable style and no
`source_layers` there is nothing to default to: the document never
names the layers inside the archive. Reporting the layer
[`skipped`](#layer-status) with that as the reason is conforming, and
is what a client SHOULD do rather than range-read an archive to invent
a portrayal. With `source_layers` given, apply the default portrayal to
each named layer.

**Where portrayal is a separate step, `approximated` instead.** A
renderer that builds a layer from a source and decides its symbology
afterwards already has the tiles on screen by the time the style step
runs; it MUST report `approximated` with the same reason, because
`skipped` keeps meaning *not drawn and not attempted*.

### Link Object

Same shape as a STAC link: `href`, `rel`, `type`, `title`.

| rel            | Meaning |
| -------------- | ------- |
| `self`         | Canonical URL of this map document. Also the base for relative references. |
| `thumbnail`    | A preview image. |
| `license`      | Full license text. |
| `describedby`  | A landing/about page for the map. |

The [provenance extension](extensions/provenance) adds `derived_from`
and `uses`.

## Resolving references

The [general rule](#general-rules) covers the ordinary case. Three cases
have bitten implementations:

- **`thumbnail` is named explicitly** in the general rule because it is
  the one reference that is not under an `href` key. The obvious
  absolutizer walks `href` keys and silently leaves a relative thumbnail
  broken. Skip `data:` URIs.
- **One carve-out: a sidecar the exporter writes itself.** An exporter
  MAY leave `thumbnail` relative when it writes the image beside the
  document in the same act (`document.map.json` plus
  `document.thumbnail.webp` saved or downloaded together), since the pair
  resolves wherever it lands together. The pair MUST then travel
  together: an exporter that cannot guarantee the sibling SHOULD
  absolutize instead.
- **URL templates are carved out.** An `xyz` `href` containing `{z}`,
  `{x}`, `{y}` or `{s}` is a template, not a URL. If it is relative, a
  client resolves it as a URL and then **restores the braces**, because
  percent-encoding them, as a URL parser will, breaks the template. An
  absolute template passes through untouched. Publishers SHOULD use
  absolute templates and avoid the problem.

## Zoom and scale conventions

Every zoom in this spec is a WebMercatorQuad zoom level. The
conventions differ per field, each matching the thing it mirrors, so
they are collected here:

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
(what to draw, and what exists). The reader's ceiling is
`extent.zoom_range`, which cannot be misread as either.

### Zoom, resolution and scale

Ground resolution, in metres per CSS pixel:

```
resolution = 156543.03392 × cos(latitude) / 2^zoom
```

Scale denominator follows from it:

```
scale_denominator ≈ resolution / 0.00028
```

0.00028 m is the OGC "standardized rendering pixel", which is what WMS,
WMTS and SLD scale denominators assume. MapLibre's zoom maths instead
assumes a 512 px tile at 96 dpi, so the same zoom lands about 6% off in
apparent scale between a desktop GIS and a browser. Clients SHOULD use
the OGC pixel when converting to scale denominators and SHOULD NOT try
to correct for the difference.

**The sign flips.** A higher zoom is a larger scale and therefore a
*smaller* scale denominator: a layer's `minzoom` becomes its **maximum**
scale denominator, and its `maxzoom` its **minimum** one.

**Scale-based bounds are approximate by construction.** `resolution`
depends on latitude while the reader goes on panning. A client that
converts once SHOULD evaluate at the latitude of `view.center` (or the
centre of `extent.bbox`); a client whose scale is **camera-derived** (a
desktop GIS recomputing scale every frame) MAY use a fixed equatorial
reference instead. Either way the bounds are approximate, affected
layers are reported [`approximated`](#layer-status), and such a client
MAY treat the exclusive `maxzoom` as inclusive (the exclusive bound
exists only to match MapLibre style layers, and a one-level edge is not
worth a second scale convention).

## Conformance

Conformance has two directions: a client that *reads* a map document
and one that *writes* one are held to different promises. Split, "can
your system represent a map document" becomes an invitation to write a
converter.

### Consumer conformance

A **conforming consumer** reads a map document and renders it. It MUST:

- resolve every source type it claims to support, and report every one
  it does not as [`skipped`](#layer-status) with the type as the reason,
  never failing the document;
- honour `layers` order, `visible`, `opacity`, Layer
  `minzoom`/`maxzoom`, `view` and `extent`;
- honour `slot` or report the affected layers per
  [Degraded placement](#degraded-placement);
- draw unstyled feature sources per the
  [default portrayal](#default-portrayal);
- **report every loss**, per layer or at map level, using the
  [status vocabulary](#layer-status): an `approximated` with a reason
  is conforming; a silent approximation is not.

The last requirement carries the rest: a consumer may be unable to do
almost anything in this list and still conform, provided a reader is
told. What it may not do is draw something other than the document and
call it the document.

Each extension a consumer implements adds its own requirements (the
[styles extension](extensions/styles)'s core style profile is the large
one).

### Exporter conformance

A **conforming exporter** writes a map document from its own model. It
MUST:

- write a document that validates against the JSON Schema, with every
  REQUIRED field present and every reference absolutized;
- write no credentials (see [Credentials](#credentials)) and no `local`
  source in a published document (see [local](#local));
- list the official extensions it used in `extensions`;
- **declare what it dropped.** An exporter MAY be lossy (most will be),
  but it MUST surface a list of what did not survive, in terms its user
  can act on ("3 layers used labels with expressions this export cannot
  represent"), at export time.
- **declare what it carried.** A field the exporter stashed on open and
  wrote back byte for byte, having never represented it and never let
  the user edit it, is a third thing: nothing was dropped, and yet the
  user spent a session looking at a map whose legend or popup the
  client never drew. An exporter MUST surface carried fields too,
  **distinct from dropped**; one note per class of field is enough.

Dropped, carried, represented are the three fates of a field, and only
the last needs no note. An exporter MUST NOT silently write a document
that looks complete and is not.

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
| `hidden-by-group` | Not drawn because an exclusive group ([groups extension](extensions/groups)) gave the slot to another member. SHOULD name that member. |
| `skipped` | Not drawn and not attempted — an unsupported source type, a CRS the client cannot reproject, a tiled source with no portrayal. **Carries a reason.** |
| `failed` | Attempted and did not load — 404, CORS, a corrupt archive. **Carries a reason.** |

Rules:

- `hidden` and `hidden-by-group` are separate because readers ask
  different questions about them; `skipped` and `failed` are separate
  because one is a fact about the client and the other a fact about the
  server.
- `skipped` means *not attempted*; a renderer that has already built and
  drawn a layer before a rule can apply reports `approximated` instead
  (see [Default portrayal](#default-portrayal)).
- Drawing anything other than the authored form (another delivery,
  a degraded `slot`, an unsupported style construct) is `approximated`
  with a reason naming what changed, never `loaded`.
- A status is a client-side report, not a document field.

**Map-level status.** Some conditions have no layer to report against:
an unenforced `extent`, an ignored extension field, an unsupported
document-level field. Clients SHOULD report these at **map level** with
the same vocabulary.

## Rendering a map document

The normative client algorithm:

1. **Basemap.** Resolve the basemap layer. For a `maplibre-style`
   source, load the style whole (its `center`/`zoom`/`bearing`/`pitch`/
   `terrain`/`sky`/`light` are ignored; everything else applies). For
   other source types, synthesize a minimal style around the source.
   Record the *label boundary*: the index of the basemap style's first
   `symbol` layer **whose layout has a `text-field`**, falling back to
   the first `symbol` layer, else the end of the basemap's layers.
2. **Overlays, bottom to top.** For each entry of `layers`:
   a. Resolve the source; if the type is unsupported, skip the layer and
      surface a warning.
   b. Resolve the portrayal: the layer's style per the
      [styles extension](extensions/styles) where implemented and
      present, else the [default portrayal](#default-portrayal) for a
      data source.
   c. Apply the styles extension's merge rules (namespaced ids, source
      substitution, glyph precedence, sprite namespacing) where styles
      are in play.
   d. Apply Layer `opacity`, `visible`, `minzoom`/`maxzoom`.
   e. Insert the resulting style layers **before the label boundary** if
      `slot` is `"below-labels"` (default), or after all basemap layers
      if `"above-labels"`. Overlays keep their own relative order within
      each slot. A client that cannot interleave does what
      [Degraded placement](#degraded-placement) requires.
3. **Camera and limits.** Apply `view` (or its default), then `extent`
   as navigation constraints.
4. **UI.** Build the layer switcher (top-most first is conventional;
   the [groups extension](extensions/groups) structures it); show
   attribution of all visible layers; surface what the document's other
   extensions add (legends, popups, interaction). The map's own
   `attribution` belongs to no source and so has no renderer to put it
   in: surfacing it is the embedding application's job, and a rendering
   library SHOULD return it rather than draw it.

### Degraded placement

`below-labels` is **best-effort by architecture**, not by effort. Three
measured renderer families cannot honour it at any level of care: a
renderer compositing in its own canvas above the basemap's (deck.gl
overlays), a renderer with one layer object per source and one symbol
per layer (a desktop GIS), and a renderer whose basemap pipeline merges
runs of style layers sharing a source (OpenLayers via
`ol-mapbox-style`).

Such a client MUST place every overlay **above the whole basemap** and
MUST report each affected layer as [`approximated`](#layer-status) with
a reason saying the slot could not be honoured. It MUST NOT silently
place overlays below the basemap's fills and lines: a `below-labels`
overlay spliced in at the only available boundary disappears under
buildings and casings, which is worse than ignoring the field.

**No basemap, nothing to report.** With no `basemap` in the document
there are no labels for `below-labels` to be below; a client MUST NOT
report `slot` degraded on a basemap-less map.

The precise path out is a **declared boundary**. A basemap style MAY
declare where its labels begin by including an empty `symbol` layer with
the reserved id `cng:label-boundary`: a layer that draws nothing, in the
minimal legal MapLibre form of `"type": "symbol"`, a `layout` with
`"visibility": "none"` and no `text-field`, referencing any of the
style's sources (with a `source-layer` where that source is vector).
Clients that interleave insert overlay layers **immediately before**
this layer when present, and MUST prefer it to the `text-field`
heuristic. Clients MUST locate it by its id, never by position or
index: a style's layer *count* is never significant in this spec.

## Extensions

The core stays small; everything else is an extension, the STAC model:

- An extension is identified by a **JSON Schema URI** listed in the
  document's `extensions` array. A vendor extension owns a **field
  prefix** (e.g. `maplibre:`); an **official extension** (defined in
  this repository) MAY instead own unprefixed field names, which the
  core lists as reserved. An extension's fields may appear at any level
  (Map, Layer, Source, basemap) as its schema defines. An extension
  that adds no document fields at all
  ([session-delta](extensions/session-delta) specifies a URL fragment)
  is not listed in `extensions`.
- Documents SHOULD list every extension they use; exporters MUST (see
  [Exporter conformance](#exporter-conformance)). In 0.1 consumers
  accept documents that omit the declaration, since the official
  extensions' names are reserved either way.
- Clients that do not know an extension ignore its fields (the
  unknown-fields rule); validators validate against each listed schema
  they can fetch and ignore the rest.
- **Vendor extensions** are the expected starting point: a client that
  needs options the core deliberately omits publishes them under its
  prefix. An extension that several implementations adopt is a candidate
  to become official, field names intact.
- **An extension needing a delivery type the core lacks either adds an
  official source type ([ogc-services](extensions/ogc-services)) or
  inlines a full source object under its own prefix**
  (`maplibre:terrain` carries a whole `raster-dem` source). Vendor
  extensions MUST NOT add arms to the core's closed source union.
- **An extension that changes the basemap does not thereby change the
  overlays.** `maplibre:terrain` affects the basemap only; how, or
  whether, overlays drape over terrain is renderer-defined.
- An extension MUST NOT change the meaning of core fields; it may only
  add. A document stripped of all extension fields MUST remain a valid,
  sensible map.

Official extensions:

| Extension | Status | What it adds |
| --------- | ------ | ------------ |
| [styles](extensions/styles) | Draft | Authored drawing rules: the `style` object, MapLibre as the dialect, merge-patch semantics, binding and merge rules, the Layer Style profile, the core style profile. |
| [legends](extensions/legends) | Draft | Authored legends with clickable values, on the map and per layer. |
| [popups](extensions/popups) | Draft | `popup`/`tooltip`/`highlight`, plus rich content, presentation and behavior. |
| [groups](extensions/groups) | Draft | Layer groups: switcher structure, nesting, exclusive visibility. |
| [projections](extensions/projections) | Draft | Display projections beyond Web Mercator, and the source `crs` hint. |
| [provenance](extensions/provenance) | Draft | Catalog lineage: `provenance` per layer, `derived_from`/`uses` links, fork rules. |
| [alternates](extensions/alternates) | Draft | Alternate deliveries of the same data: choice, failover, `purpose`, discovery. |
| [ogc-services](extensions/ogc-services) | Draft | The `wms` and `wmts` source types. |
| [controls](extensions/controls) | Draft | The `interaction` gestures; application chrome (stub). |
| [maplibre](extensions/maplibre) | Proposal | The `maplibre:` vendor extension — light, sky, terrain, projection, transition, paint overrides. |
| [filters](extensions/filters) | Draft | A `filters[]` block for **data** filters: which rows to fetch, as opposed to the draw filter a style layer already carries. |
| [session-delta](extensions/session-delta) | Draft | A canonical fragment encoding of reader session state against a referenced document. |
| [annotations](extensions/annotations) | Draft | Text, arrows, ink and placed images, as an inline GeoJSON FeatureCollection with namespaced properties plus groups. |

The draft extensions are decisions deferred rather than refused: each is
a thing enough peer formats carry that reserving a shape for it is worth
more than leaving three implementations to coin three.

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

This gives maps the same discovery, search, APIs and browsers as data:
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
containing document, which is why inline mode exists. The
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
- **Projection.** The projections extension's `projection` ≡ the STAC
  extension's `proj:code`; `proj:wkt2`/`proj:projjson`-only projections
  have no standalone equivalent and are dropped on conversion.
- **View.** The extension has no `view` (only `bbox`): converting
  standalone → inline loses `center`/`zoom`/`bearing`/`pitch`.
- **Reserved names.** `dimensions` (map-level non-spatial dimension
  defaults, keyed on `cube:dimensions` names) and `roles` (`"default"`
  marks the default map among several) are the extension's fields; this
  spec reserves both names for future alignment and defines neither in
  v0.1.
- **Styles.** The extension allows any stylesheet media type; the styles
  extension here is MapLibre-only. Converting extension → standalone
  MUST reject non-MapLibre stylesheet `type`s.
- **Basemap.** The extension has no basemap slot (a basemap is just the
  bottom layer, usually an embedded link). Converting inline → standalone
  MAY promote the bottom layer to `basemap`, but that is a heuristic, not
  a rule.
- The groups, legends, popups and provenance extensions have no STAC
  extension equivalent yet.

## Known gaps

Named here so reviewers don't have to find them:

- Basemap label interleaving keys on the first labeled `symbol` layer,
  which is a heuristic. `cng:label-boundary` is reserved for a
  style-declared boundary (see
  [Degraded placement](#degraded-placement)) but no basemap publishes
  it yet.
- `cog` portrayal assumes a client-side renderer; there is no portable
  way to delegate to a tiler.
- `attribution` allows "HTML or plain text" with no way to tell which.
- `thumbnail` carries no dimensions, aspect ratio or media type, so a
  gallery cannot lay a card out before the bytes arrive.
- Antimeridian-crossing `bbox`/`extent` behavior is unspecified.
- Non-spatial dimensions (`time` sliders etc.) are deferred; `time` is
  [reserved](#map-object) and undefined. The interim pattern is dated
  layers in an exclusive group.
- There is **one basemap slot**, which forces every editor to bake a
  tile vendor into itself. `basemaps[]` with a `selected` id, a lone
  `basemap` being the one-element case, is planned for 0.2.
- Each extension names its own gaps (authored-only legends, the sprite
  merge's expression limitation, `popup.attributes` with no "all
  fields" option).

## Rationale and design notes

The why behind every rule above, the prior-art survey, the measured
behaviour of seven renderer families, and what each implementation
taught are in [docs/rationale.md](docs/rationale.md). The original
design discussion is in
[docs/2026-12-30-cng-map-design.md](docs/2026-12-30-cng-map-design.md)
and the implementation-feedback consolidation in
[docs/2026-12-30-consolidation.md](docs/2026-12-30-consolidation.md).

## Samples and examples

The example corpus is split in two, both schema-validated in CI:

- [samples/](samples/): real, renderable maps. Every href resolves to
  real public data (link-checked in CI), and the client demos sync their
  galleries from here. See [samples/README.md](samples/README.md) for the
  full list; the minimal teaching example is
  [samples/simple.map.json](samples/simple.map.json).
- [examples/](examples/): teaching documents whose URLs are deliberate
  placeholders (`*.example.com`), labeled as such in each description and
  not meant to render:
  - [examples/remix.map.json](examples/remix.map.json): a fork of a map
    with provenance links, groups, legend, COG + GeoParquet layers
    (pairs with the STAC example).
  - [examples/maps-catalog](examples/maps-catalog): a STAC Collection +
    Item publishing a map.
  - [examples/default-portrayal.style.json](examples/default-portrayal.style.json):
    the normative [default portrayal](#default-portrayal). Not a map.
