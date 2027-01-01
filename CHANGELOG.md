# Changelog

## Unreleased

### Restructure: a small core and official extensions

The README is now the core alone: the map document, its layers,
sources, camera, ordering, and the loss-reporting rules. Everything
else moved to **official extensions**, each a standalone document under
[extensions/](extensions/), on the STAC model of a tight core with an
ecosystem around it. No field changed its name, shape or meaning, so
`map_version` stays `0.1.0`; what changed is where each is specified
and that documents SHOULD (exporters MUST) declare the official
extensions they use in `extensions`.

- New official extensions, text moved from the core:
  [styles](extensions/styles) (the Style Object, merge patch, binding
  and merge rules, Layer Style profile, core style profile,
  `style_spec`), [legends](extensions/legends),
  [popups](extensions/popups) (now owns `popup`/`tooltip`/`highlight`
  plus the former `popups:` rich fields),
  [groups](extensions/groups), [projections](extensions/projections)
  (`projection` and the source `crs` hint),
  [provenance](extensions/provenance) (the Provenance Object,
  `derived_from`/`uses`, fork rules),
  [alternates](extensions/alternates) (`alternates`, `purpose`,
  choice/failover, discovery), and
  [ogc-services](extensions/ogc-services) (the `wms` and `wmts` source
  types; the core's "no capabilities document" promise now holds
  without exception). [controls](extensions/controls) gains the
  `interaction` object, moved from the core.
- The extension mechanism now distinguishes **official extensions**,
  which may own unprefixed field names (reserved by the core) and add
  source types, from **vendor extensions**, which use a prefix and may
  not touch the source union.
- Nearly all rationale prose moved out of the spec into
  [docs/rationale.md](docs/rationale.md), which opens with the method,
  the formats surveyed and the implementations built, and closes with a
  per-implementation appendix.

### Answers to the QGIS plugin's open questions (§15–18 and leftovers)

`qgis-cng-map/docs/spec-feedback.md` is the fourth implementation report
against 0.1.0 and the first from a desktop GIS whose layer construction
and portrayal are separate steps. Its four new sections and two of its
smaller items are now settled in the text; no field changed, so
`map_version` stays `0.1.0`.

- **Binding fallback is decided** ([Style Object](extensions/styles/README.md#style-object)).
  Under a `source_layers` restriction, a style layer that names no
  `source-layer` **at all** is kept — the restriction says which of the
  data's layers are in play, not that a style layer must name one, and
  the optimistic rule two paragraphs earlier governs. Clients SHOULD
  report how many of the stylesheet's layers the restriction left
  unbound. (§16; both readings had been implemented.)
- **`skipped` versus `approximated` for an unstyleable tiled source**
  ([Default portrayal](README.md#default-portrayal),
  [Layer status](README.md#layer-status)). `skipped` remains the SHOULD
  for a client that has drawn nothing. A renderer that has already built
  and drawn the layer in its own symbology by the time styling runs
  reports `approximated` with the same reason, because `skipped` keeps
  meaning *not drawn and not attempted* and such a client cannot
  un-attempt its own layer construction. (§17.)
- **Exporter conformance gains `carried`**
  ([Exporter conformance](README.md#exporter-conformance)). A field
  stashed on open and written back byte for byte, never represented and
  never editable, is neither dropped nor represented. An exporter MUST
  surface carried fields distinct from dropped, one note per class of
  field being enough. (§15.)
- **No basemap, no degraded placement**
  ([Degraded placement](README.md#degraded-placement)). With no
  `basemap` there are no labels to be below, so a client MUST NOT report
  `slot` degraded; read literally the old rule fired on every overlay of
  every basemap-less map. (§18.)
- **Forks record the parent** ([General rules](README.md#general-rules)).
  A fork SHOULD write a `derived_from` link to the parent document when
  its URL is known — which it is whenever the document was opened from
  one. Lineage is unrecoverable after the fact.
- **One carve-out to absolutize-on-re-save**
  ([General rules](README.md#general-rules)). An exporter MAY leave
  `thumbnail` relative when it writes the image beside the document in
  the same act (`document.map.json` + `document.thumbnail.webp`), as a
  real client download does; the pair must then travel together.
- **`ogc-tiles` names its link relation** ([ogc-tiles](README.md#ogc-tiles)).
  Clients MUST read the templated `item` link from the tileset resource
  rather than guess a path. Rewriting
  `{tileMatrix}/{tileRow}/{tileCol}` to `{z}/{y}/{x}` is valid only for
  WebMercatorQuad-like sets; otherwise a client MAY skip the layer,
  naming the matrix set. (§6.)
- **Two smaller items** (§13). A strictly 2D client ignores `view.pitch`
  and reports `approximated` at map level **once**
  ([View Object](README.md#view-object)). A client deriving its legend
  from its own symbology SHOULD show an authored legend it cannot
  reconcile, or report the layer `approximated`, and MUST NOT silently
  substitute its own ([Legend Object](extensions/legends/README.md#legend-object)).

The suite's `default-portrayal-tiled-skipped` case now carries one
expectation per renderer family, under the new
`unified-portrayal-clients` / `separate-portrayal-clients` capability
tags.

### Canonical identifiers moved to GitHub Pages

GitHub Pages is now enabled on the repository, so
`https://cholmes.github.io/cng-map-spec/...` URLs resolve. All normative
identity now uses them, replacing both the interim
`raw.githubusercontent.com` URLs and the aspirational versioned
(`.../v0.1.0/schema.json`) paths that never resolved:

- `$id` of `json-schema/schema.json` and of the three published
  extension schemas (`filters`, `annotations`, `maplibre`) now point at
  the live Pages paths (e.g.
  `https://cholmes.github.io/cng-map-spec/extensions/filters/schema.json`).
- The samples' `extensions[]` identifier arrays (`ring-of-fire`,
  `hurricane-melissa`, `maplibre-extension`) cite the same URLs, so the
  declared identifier and the resolving URL are finally one string.
- The `describedby` and `derived_from` links that had fallen back to
  raw URLs (`maplibre-extension`, `ring-of-fire`) now use Pages URLs.
- The published extensions' README **Identifier** lines match their
  schemas' `$id`. The three draft extensions without a published schema
  (`controls`, `popups`, `session-delta`) keep their placeholder
  identifiers until their schemas land.

See decision memo item 25 (`docs/2026-12-30-consolidation.md`).

### Eight flagship samples

Eight new documents in `samples/`, surveyed from the Portolan registry
and the wider cloud-native ecosystem, each a real map and together
covering the whole spec:

- **hurricane-melissa** — Melissa over Jamaica (NHC track/cone/swath,
  Microsoft AI for Good building-damage H3, WorldPop children COG, OCHA
  parishes): nested groups via `parent`, an exclusive subgroup, three
  deliveries of one dataset, the annotations extension, `provenance` +
  `uses` into four STAC collections.
- **us-county-income** — ACS median household income: `geoparquet`
  primary with `pmtiles`/`tilejson` alternates (`faster`/`fallback`),
  a `step` choropleth, legend `field` + `values` ranges.
- **ring-of-fire** — a century of USGS ComCat M5+ quakes over GEM
  active faults: the filters extension, `derived_from` lineage,
  `match` palettes.
- **earthquakes-live** — the USGS last-30-days GeoJSON feed; the same
  circle grammar, always current.
- **world-land-cover** — ESA WorldCover 2021 global COG overview with a
  `purpose: "rendered"` tile alternate, the official class legend, and
  `interaction.scroll_zoom: false` (the embed-poster pattern).
- **gibs-daily-earth** — NASA GIBS WMTS with `template` + `dimensions`
  and `xyz` fallbacks; yesterday's planet from VIIRS.
- **namib-sand-sea** — one Sentinel-2 scene as TCI / NIR / stretched
  red: the required `cog` render core, `source.crs`, provenance into
  the live Earth Search STAC item.
- **buildings-two-mappers** — VIDA's merged Google + Microsoft
  footprints (208 GB PMTiles) coloured by who mapped each building.

Supporting changes: `extensions/filters/schema.json` and
`extensions/annotations/schema.json` are now published (the draft
READMEs promised them), and the link checker substitutes WMTS RESTful
placeholders (`{TileMatrix}`, `{TileRow}`, `{TileCol}`, `{Time}`).

### Example corpus split into samples/ and examples/

- New `samples/` directory: real, renderable maps whose every href
  resolves to real public data. All twelve formerly-"real" documents
  moved there (simple, maplibre-extension, store-locators, us-counties,
  sentinel-2-cog, italy-orthophotos, cog-rescale, ogc-api-tiles,
  wms-wmts, vector-files, nz-buildings-pmtiles, source-alternates —
  the last with its deliberate-404 primary documented in its
  description and asserted by the link check). Client demos now sync
  from `samples/` only.
- `examples/` keeps the deliberately-fake teaching documents
  (remix.map.json, maps-catalog/, default-portrayal.style.json); each
  map's description now states its URLs are illustrative placeholders.
- `samples/maplibre-extension.map.json` no longer points at the
  not-yet-live `cholmes.github.io` pages site: its `extensions[]`
  identifier and docs link now use resolving
  `raw.githubusercontent.com` URLs.
- New `scripts/check-sample-links.py`: every URL in `samples/*.map.json`
  must answer 200/206 (ranged GET, tile templates substituted, WMS
  endpoints checked as GetCapabilities); wired into CI alongside the
  schema validation, which now covers both directories.

### Decisions from the consolidation memo

All seventeen open items in
[docs/2026-12-30-consolidation.md](docs/2026-12-30-consolidation.md) are
decided; the memo records each choice against its item. Twelve are
applied to the spec below, four ship as draft extensions, and three are
deferred to 0.2.

**BREAKING (while 0.1)**

- **`extent.minzoom`/`extent.maxzoom` are renamed to
  `extent.zoom_range: [min, max]`, both inclusive** (memo 13). Three
  fields spelled `maxzoom` carried two conventions, and the reader's
  ceiling was the one spelled like a Layer's while meaning the opposite.
  The [conventions table](README.md#zoom-and-scale-conventions) removed
  the implementation error but not the reading error; a differently
  spelled field does. This breaks every document carrying an `extent`
  zoom bound — which is why it happens now, at 0.1, rather than never.
  Clients MAY read the old spelling as a legacy alias; publishers MUST
  NOT write it. `examples/remix.map.json` and
  `examples/italy-orthophotos.map.json` are updated.
- **`popup.trigger` is removed.** Its only job was choosing between
  click and hover, and a field per behavior — `popup` shown on click,
  the new `tooltip` shown on hover — replaces the mode switch and lets
  a layer have both, the common name-on-hover, details-on-click
  pattern. Same license as the `zoom_range` rename: clients MAY read
  the 0.1.0 spelling as a legacy alias (`trigger: "hover"` reads as a
  tooltip); publishers MUST NOT write it. No example used it.

**Changed**

- **Style overrides merge as [RFC 7396](https://www.rfc-editor.org/rfc/rfc7396)
  JSON Merge Patch**, replacing 0.1.0's replace-and-append rule, with one
  exception: `layers` merges by each layer's `id`, and an override layer
  whose `id` the referenced style lacks is **ignored** rather than
  appended (memo 1). An inline layer now changes one paint property and
  keeps the rest of the publisher's layer; replacement defeated the
  reference the patch exists to preserve. The semantics are QUAC's. The
  **boundary with QUAC** is stated: this spec owns `basemap`, the camera
  (`view`, `extent`, `interaction`), `projection`, `slot`, layer order
  and lineage; QUAC owns forms and field rules.
- **The style dialect is MapLibre's, normatively** (memo 3) —
  `@maplibre/maplibre-gl-style-spec` (BSD-3-Clause), not Mapbox's, whose
  package licence is the Mapbox Terms of Service. The dialects have
  diverged (`imports`, `fragment`, `lights`, `fog`).
- **`groups` nests** (memo 8). A new optional `parent` on the Group
  Object points at another group; depth is unbounded, cycles are
  invalid, and `layers` remains the single source of draw order at any
  depth. One level does not hold a real QGIS or ArcGIS layer tree. A
  `parent` pointer was chosen over dot-path names, which overload one
  string with identity and position.
- **Alternates choice SHOULD weigh `purpose`** (memo 16): a new closed
  enum on each alternate — `primary` | `faster` | `fallback` |
  `lower-fidelity` | `rendered` (the containing source is `primary` by
  definition). Entries were preference-ordered with nothing saying *why*
  they existed, so clients scored by source type, which is a guess about
  intent. A client SHOULD NOT prefer `lower-fidelity` or `rendered` over
  a readable primary unless its capabilities force it. The
  Zarr-rendered-as-tiles carve-out now cites `rendered` by name.

**Added**

- **Conformance is split into *consumer* and *exporter*** (memo 2, and
  memo 20's expression question), in a new **Conformance** section. A
  consumer MUST render the core profile and MUST report every loss with
  the status vocabulary; an exporter MAY be lossy but MUST declare what
  it dropped. Six of seven research files converged on this being the
  highest-leverage paragraph available: it turns "this format cannot
  represent our portal" into a converter PR.
- **A named core style profile**: the subset of MapLibre style JSON a
  conforming consumer MUST evaluate — layer types `fill`, `line`,
  `circle`, `symbol`, `raster`, and the lookup-table expression subset
  (`get`, `has`, `literal`, the comparisons, `all`/`any`/`!`, `case`,
  `match`, `step`, `interpolate` linear only, `coalesce`, the casts,
  `zoom` as an `interpolate`/`step` input, `geometry-type`, `concat`,
  `format`) as REQUIRED. Renderer-state operators (`feature-state`,
  `heatmap-density`, `line-progress`, `accumulated`, `collator`, the
  trigonometric operators, exponential and bezier `interpolate`, bare
  `["zoom"]`) are the **renderer tier**: MAY support, MUST report
  `approximated` when a style uses one outside their support.
  Membership is checkable, so a stylesheet can be called a
  *core-profile style*.
- **`interaction`**, an optional root object (memo 4): `scroll_zoom`,
  `drag_pan`, `drag_rotate`, `touch_zoom`, `touch_rotate`, `keyboard`,
  all booleans defaulting to `true`. Clients honouring embedding SHOULD
  respect them; scroll capture is the bug every embedder hits.
  `controls` is explicitly **out of core** — application chrome, and
  that road ends at ArcGIS's `formSignatureInput`.
- **The CRS story** (memo 6): `projection` grows an object form
  `{code, def?, extent?}`, the string form staying as shorthand for
  `code`; a new optional `source.crs` records the grid a source's own
  data sits on, so a round trip restores what it read; and **code
  `102100` MUST be read as `EPSG:3857`**. The honest text stays: a
  display-only client reports `approximated` at map level.
- **Credentials** (memo 10): documents **MUST NOT** embed credentials —
  API keys, tokens, signed URLs — in any field, including inside an
  `href`; clients SHOULD warn on credential-shaped query parameters, on
  open and on save. The rule is made usable by a new optional
  `source.auth: {scheme, name?}` with scheme
  `none` | `query-param` | `header` | `referrer-restricted` | `oauth` —
  a hint at what the source needs, never the secret. Without it every
  commercial basemap is unshareable and implementers invent
  `source.apiKey`.
- **A `local` source type** (memo 14): `{type: "local", name,
  media_type?, size?}`, a layer whose data the reader must supply. Valid
  in a **working** document; a **published** one MUST NOT contain it.
  Clients opening one report the layer `skipped` with the file's name.
  In a desktop GIS most layers are local files, and the old
  editors-MUST-warn rule asked such a client to lie or to refuse to save
  its own work.
- **Legend entries take `values`** (memo 17): the data values an entry
  covers, as discrete values or `[min, max]` pairs. It pairs with the
  `field` member and completes the legend→filter wiring `field` was
  added for.
- **`tooltip`**, an optional Layer (and basemap) field with the Popup
  Object's shape (`attributes` REQUIRED, same labeling rules), shown on
  hover. Touch-only clients ignore it; the popup still works.
- **`highlight`**, an optional Layer boolean defaulting to `false`: the
  client SHOULD indicate the feature under the cursor, in whatever way
  its renderer offers; one that cannot MUST report the layer
  `approximated`. The core deliberately does not say how — no
  `feature-state` dependency — and stable feature ids are what make it
  reliable. `examples/simple.map.json` gains a `tooltip` as the
  teaching case.
- **Reserved names** (memo 12): `bookmarks`, `time` and `active_layer`
  are reserved at the root and undefined in 0.1, as `dimensions` is.
  Reserving is free and stops three implementations coining three
  spellings of one word.

**Extensions** (new `extensions/` entries, each status *draft
extension*)

- [extensions/filters](extensions/filters) (memo 7) — a `filters[]`
  block for **data** filters, `{id, field, type, value, domain?,
  inverted?, applies_to[]}`. The core's "filters need no field" conflated
  a draw filter with a data filter; a `geoparquet` layer cannot express
  `WHERE state = 'CA'`, and hyparquet can push down row-group predicates
  and gets none to push.
- [extensions/session-delta](extensions/session-delta) (memo 9) — a
  canonical fragment encoding of `{center, zoom, bearing, pitch}` plus
  per-layer visibility and opacity against a referenced document. Both
  clients in this project instead packed the whole document into the URL
  and break at a few hundred kilobytes.
- [extensions/annotations](extensions/annotations) (memo 11) — text,
  arrows, ink and placed images as an inline GeoJSON FeatureCollection
  with namespaced properties plus groups (Felt's shape, which needs no
  new source type and no new style encoding). Promotion to core is the
  plan if it is adopted; parametric geometry stays unsettled.
- [extensions/popups](extensions/popups) — everything past the core's
  attributes-on-click/hover: rich content as a MapLibre `format`
  expression in `popups:content` beside the core `attributes` (which
  stays the fallback for consumers without the extension),
  presentation (floating vs docked, anchor, max size, media and link
  properties), and behavior (trigger customization, multi-layer popup
  ordering).
- [extensions/controls](extensions/controls) (memo 4) — a stub for
  application chrome, recording why it is not core.

**Deferred to 0.2**, recorded rather than implemented

- `basemaps[]` with a `selected` id, a lone `basemap` being the
  one-element case (memo 5). One slot forces every editor to bake a tile
  vendor into itself.
- `bookmarks` defined as a list of named views — the view primitive, not
  an authored story tour (memo 12).
- Derive-plus-overrides legends, GeoLibre's design: store only the
  user's edits over a style-derived legend so they survive a layer
  change (memo 17). It needs the conformance split first, which now
  exists.

- `examples/` is now the canonical example corpus: the real-data maps
  the client demos shipped (store locators, US counties, Sentinel-2 COG,
  Italy orthophotos from cng-map-remix; PMTiles, COG rescale, OGC API
  Tiles, FlatGeobuf+GeoParquet, WMS+WMTS, source-alternates from
  cng-map-openlayers) live here as `examples/*.map.json`, with an
  `examples/README.md` index. Demos sync from this directory.
- `examples/simple.map.json` no longer points at a placeholder
  (`data.example.com`) PMTiles URL that every honest client skipped: it
  now draws real All The Places cafes (CC0) from the Portolan mirror,
  filtered with an inline style, over a real basemap. Every URL in every
  example resolves, except the documented deliberate 404 in
  `source-alternates.map.json` and the illustrative placeholder URLs in
  `remix.map.json`.
- `scripts/validate-examples.py` validates every example against the
  JSON Schema; a GitHub Actions workflow runs it on every push and PR.

- `source.alternates`: promoted from Known gaps into the core Source
  Object — other deliveries of the same data, ordered by preference
  (driven by three independent clients needing the tile-service
  fallback, QGIS most of all: it has no PMTiles vector path).
- `thumbnail` on the Map Object: optional preview image (URL or data
  URI); was previously only a link rel mention.
- `thumbnail` is URL-first: a data URI remains permitted for a fully
  self-contained document but SHOULD be at most 8 kB, clients MAY strip
  or regenerate it, and documents meant to be shared as text (diffed,
  packed into a URL, posted inline) SHOULD NOT carry one. When
  publishing a map as a file, the convention is a sibling image (e.g.
  `map.thumbnail.webp`) referenced by relative URL.
- Legend Object aligned with the Portolan legends proposal
  (portolan-spec#340): `field`, symbol `opacity`/`outline_width`.

### From seven implementations

Seven clients were built against 0.1.0 — QGIS, MapLibre GL JS, deck.gl,
OpenLayers, `cng-map-remix` (clean-room), Map Studio, and a survey of
would-be adopters. Every change below was confirmed by two or more of
them; see [docs/2026-12-30-consolidation.md](docs/2026-12-30-consolidation.md)
for who found what, and for the questions left open.

**New sections**

- **Zoom and scale conventions**: one table of every zoom field and its
  inclusivity, the zoom↔resolution formula (moved out of the STAC inline
  profile into the body), the zoom↔scale-denominator conversion with the
  OGC 0.28 mm pixel and MapLibre's differing assumption, the sign flip
  (`minzoom` ↔ max scale denominator; WMS `MinScaleDenominator` pairs
  with `maxzoom`), and the rule that scale-based bounds are approximate
  and MAY treat the exclusive `maxzoom` as inclusive.
- **Layer status**: a closed vocabulary — `loading`, `loaded`,
  `approximated`, `hidden`, `hidden-by-group`, `skipped`, `failed` —
  that clients SHOULD use, so one broken map opened in two clients is
  described the same way.
- **Degraded placement**: `below-labels` is best-effort *by
  architecture*. Own-canvas, per-layer and run-merging renderers MUST
  place overlays above the whole basemap and report `approximated`, and
  MUST NOT bury them under the basemap's fills. `cng:label-boundary`
  reserved as the declared-boundary escape hatch.
- **Default portrayal**: now a file —
  `examples/default-portrayal.style.json` — and normative for feature
  sources. A tiled vector source with no style and no `source_layers` is
  skip-with-warning.
- **Opacity**, **Feature identity**, **data_type**, **Size**, **wmts**,
  **maplibre-style as an overlay**: each a short section where the prose
  used to be a clause.

**Changed**

- `data_type` is **REQUIRED** on `pmtiles`, `tilejson` and `ogc-tiles`
  (was RECOMMENDED), enforced by the schema. The archive's own header
  wins at runtime; a mismatch is a warning, not an error.
- `wmts`: `href` is defined as the **GetCapabilities URL**, with a new
  optional `template` that makes the fetch unnecessary and a new
  `format` for parity with `wms`. The "no capabilities document" promise
  now names this exception.
- `cog` render parameters split into a required core (`bidx`, `rescale`,
  `nodata`, `resampling`) and optional hints (`colormap_name`,
  `colormap`, `color_formula`, `expression`); `colormap_name` is defined
  as matplotlib names; parameters live only in sibling fields, never in
  the href; a client that cannot reproject a COG's internal CRS MUST
  skip with a reason.
- Style binding is **optimistic**: bind before the data arrives, and
  `source_layers` is authoritative. `data_type` and `source_layers` are
  read from the delivery actually rendered, not the canonical source.
- A style layer's own `*-opacity` MUST NOT pre-bake the Layer's
  `opacity`; the opacity-bearing property set is renderer-defined.
- Relative references: `thumbnail` is named explicitly (it is the one
  reference not under an `href` key); relative `xyz`/`wmts` templates
  resolve then restore their braces; a fork drops or regenerates the
  inherited thumbnail.
- Sprites: the basemap's sprite id is `default`; a layer id containing
  `:` collides with MapLibre's spriteId:iconName separator and MUST be
  rejected rather than rendered with missing icons.
- `layers` is stated loudly as bottom-to-top with switchers top-first
  (two implementations read it in opposite directions); the exclusive
  tie-break names the top-most layer; toggling in an exclusive group is
  plain visibility, not a second axis.
- Map-level `attribution` is the embedding application's job; renderers
  have no home for it.
- Extensions: `fog` dropped from the worked example (MapLibre has none —
  it lives in `sky`); an extension needing a delivery type the core
  lacks inlines a full source object under its own prefix; an extension
  that changes the basemap does not thereby change the overlays.

**Added**

- `view.bbox` as an alternative to `center` + `zoom`; `bbox` wins when
  both are present.
- `source.size`: approximate transfer size in bytes, on any Source
  Object. Closes the no-size-hint gap and gives `alternates` a cost
  model.

### From the RustGIS track (eighth implementation)

- `cng:label-boundary` has one spelling: a reserved **empty `symbol`
  layer** (`layout.visibility: "none"`) in the basemap style; the
  metadata-key spelling is removed. Clients locate it by id, never by
  position; layer count is never significant.
- Alternates **choice** (pure function of document and capabilities) and
  **failover** (SHOULD, on load error) are split; a client that does not
  fail over MUST report the layer `failed`, not drop it silently.
- Scale conversion: camera-derived-scale clients MAY use a fixed
  equatorial reference, reporting `approximated`; the
  exclusive-`maxzoom`-as-inclusive latitude now sits with the zoom
  table.
- Style Object: a style's meaning includes the layers it does not
  contain — single-symbol clients MUST NOT synthesize rules for
  unstyled geometry kinds (an outline-only style gains no fill).
- **Map-level status**: conditions with no layer (unenforced `extent`,
  ignored `projection`) are reported at map level with the same
  vocabulary.
- `data_type` on `tilejson`/`xyz`: a wrong value picks the wrong
  decoding path before any byte arrives and typically draws nothing
  silently — named as the reason the field is REQUIRED and the
  service's own metadata wins.

**Known gaps**: pruned the resolved entries (size hint, multiple
deliveries, the COG core/hints split); added thumbnail dimensions,
`alternates` purpose, `popup.attributes` with no "all fields" option,
and the absence of any annotation model.

## 0.1.0 — 2026-12-30

Initial prototype: Map/Layer/Source/Style/Group/Legend/Popup objects,
JSON Schema, examples, maps-catalog best practice, STAC inline profile
sketch. Drafted from the stac-extensions/maps discussion (#8, #9, #11)
and a prior-art survey (see docs/).
