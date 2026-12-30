# Changelog

## Unreleased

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
