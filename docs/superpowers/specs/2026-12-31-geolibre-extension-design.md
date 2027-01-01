# GeoLibre interop: the `geolibre:` vendor extension and the GeoLibre plugin

Status: draft for review. Date: 2026-12-31.

## Intent and why

GeoLibre (github.com/opengeos/GeoLibre, MIT, ~9,500 stars) is a mature
web/desktop/mobile GIS on MapLibre GL JS with a documented project format
(`.geolibre`, v0.2.0) and a plugin API. Its map model is near-1:1 with this
specification's core: `mapView` ↔ `view` (both know `bbox`), `layerGroups` ↔
groups, `legend`, `popup`, `basemapStyleUrl` ↔ a `maplibre-style` basemap, and
its layer `type` vocabulary is a superset of our source types.

The goal is two-way interop: GeoLibre opens any Cloud-Native Map document, and
a map made in GeoLibre travels as a `.map.json` that any spec client renders —
with the GeoLibre-only parts carried losslessly under a `geolibre:` prefix so
GeoLibre itself reopens them at full fidelity. The extension is the contract;
a GeoLibre plugin is the proof, the same pattern as the QGIS plugin.

## Goals

- A `geolibre:` vendor extension in this repository: schema + prose, mirroring
  how `maplibre:` is structured.
- A GeoLibre plugin (their plugin API, loaded by manifest URL into the real
  web.geolibre.app — no fork) that imports `.map.json` (registering
  `dataType=cng-map` and a file handler) and exports it with `geolibre:` keys.
- A demo link on the demos Pages site: web.geolibre.app with the plugin loaded
  and a spec sample opened.

## Non-goals

- Re-implementing GeoLibre's renderer or hosting a GeoLibre build.
- Carrying GeoLibre's SQL-derived layers, live streaming sources, or plugin
  settings as *renderable* core content; they ride as opaque `geolibre:` state.
- A RustGIS `.geolibre` writer (noted gap, separate work).

## Anti-goals

- Core keys must never require GeoLibre: a document with every `geolibre:` key
  stripped MUST remain a valid, renderable map document. (Same invariant as
  `maplibre:`.)
- No credentials in documents: GeoLibre's `redactCredentials()` invariant and
  `${NAME}` header references are honoured; the extension spec says so.

## Constraints

- GeoLibre styling is its own flat `LayerStyle` symbology (single /
  categorized / graduated / rule-based, labels, raster stretch), compiled to
  MapLibre at render time — it does not persist MapLibre style JSON per layer,
  though it can import/export it per layer.
- GeoLibre project sections with no core home: storymap, widgets, printLayout,
  appParameters, bookmarks, comments, interaction, preferences (terrain),
  joins, quickFilters, derivations, capabilities, descriptiveMetadata.
- RustGIS's GeoLibre importer documents the field-level traps: graduated
  classes are stored as lower bounds switching at equality; layer order is
  bottom-to-top; `styles` (top-level, keyed by layer id) merge over inline
  per-layer `style` objects. The extension prose pins these down.

## Approaches considered

- **A — spec only** (extension + converter script, nothing runs in GeoLibre):
  cheap, unproven in the target app.
- **B — plugin only** (import/export in GeoLibre, minimal spec): running code
  but no contract for other writers.
- **C — both (chosen)**: extension as contract, plugin as proof.

## The design

### Extension (`extensions/geolibre/`)

Identifier: `https://cholmes.github.io/cng-map-spec/extensions/geolibre/v0.1.0/schema.json`
(versioned placeholder like the other draft extensions until it stabilises).

Per-layer key:
- `geolibre:style` — the GeoLibre `LayerStyle` object verbatim (classification
  mode, stops, labels, proportional size, raster stretch…). The layer's core
  `style` SHOULD carry the compiled MapLibre layers so other clients draw the
  same thing; when both are present a GeoLibre reader prefers `geolibre:style`.
  This is the dual-representation rule and the heart of the extension.
- `geolibre:layer` — the rest of GeoLibre's per-layer state with no core
  equivalent: `joins`, `quickFilters`, `derivation`, `capabilities`,
  `connection`, `editorTracking`, `levelFilter`, `descriptiveMetadata`.

- `geolibre:version` (top-level, required when any other `geolibre:` key is
  present) — the GeoLibre project-format version the verbatim payloads were
  written in (`"0.2.0"` today), so GeoLibre can run its own migrations on them
  when its pre-1.0 format moves. [Designer's call after builder review: the
  lossless round-trip promise breaks without it, and it cannot be added
  losslessly later.]

Top-level keys (each the matching project section verbatim):
- `geolibre:storymap`, `geolibre:widgets`, `geolibre:print-layout`,
  `geolibre:app-parameters`, `geolibre:bookmarks`, `geolibre:comments`,
  `geolibre:interaction`, `geolibre:preferences` (terrain and map prefs),
  `geolibre:style-library`, `geolibre:plugins`.

Mapping rules the prose fixes (the trap list):
- Layer order: both formats are bottom-to-top in their arrays — no reversal.
- `mapView.bbox` ↔ `view.bbox`; view bbox wins over center+zoom both ways.
- `styles` (project-level, keyed by id) are folded into each layer before
  export; a `.map.json` never carries the two-place split.
- Graduated classification: `geolibre:style` keeps GeoLibre's own lower-bound
  semantics untouched (it is a vendor payload, not a translation).
- Credential redaction: a document leaving the machine passes GeoLibre's
  redaction; `${NAME}` request-header references are allowed and named as such.
- Unsupported-in-core GeoLibre layer types (duckdb-query, streaming,
  deckgl-viz, video, gaussian-splat, 3d-tiles…) export as a layer whose core
  source is the best renderable delivery when one exists, else a layer other
  clients report skipped — with the full source under `geolibre:layer` so
  GeoLibre round-trips it.

### Plugin (`geolibre-cng-map` — new directory in the demos monorepo)

- TypeScript, built against the published plugin API; distributed as a static
  manifest + JS on the demos Pages site.
- Import: register `dataType=cng-map` plus a drop/file handler for
  `*.map.json`; map core keys to layers/groups/view/legend/popups through the
  plugin API; apply `geolibre:style` when present, else hand the layer the
  compiled MapLibre style; report losses in a notice (the spec's status
  vocabulary: ready / approximated / failed).
- Export [decided: via the GeoLibre fork; scoping corrected the premise].
  The project-read API already exists but is undocumented:
  `GeoLibreAppAPI.getProjectSnapshot()` returns the full redacted project
  (layers with source/style/metadata, storymap, widgets, printLayout,
  bookmarks, preferences, legend). The docs' silence misled the earlier
  check. The fork work is therefore small and PR-quality: document
  getProjectSnapshot, detach its return (serializeProject/parseProject
  round-trip) and apply hidden-field exclusion, add
  `setLayerStyle(layerId, Partial<LayerStyle>)` — the one genuinely missing
  piece for faithful style import — and a `projectRead` sandbox capability.
  [Decided: no PRs are submitted anywhere — these changes live in the
  cholmes/GeoLibre fork only, PR-quality should Chris ever choose.]
  The plugin is a BUILT-IN (packages/plugins/src/plugins/cng-map.ts): it may
  import @geolibre/core directly (loadProject/projectFromStore/
  serializeProject/redactCredentials), which unlocks `?plugin=cng-map` and
  full-fidelity import/export without waiting on API surface. The converter
  itself lives beside the QGIS/ArcGIS project importers
  (src/lib/cng-map-import.ts), the most upstream-shaped home.
- Import coverage floor for v1 [designer's call]: every source type the plugin
  API adds directly (geojson, xyz, wms, wmts, vector-tiles, pmtiles, cog) plus
  alternates walking, so a geoparquet/flatgeobuf primary renders through its
  pmtiles/geojson alternate and is otherwise reported skipped. The demo is
  pinned to `hurricane-melissa.map.json` and `us-county-income.map.json`, both
  of which must open `ready` under that floor.
- Demo [decided: run the fork]. `GEOLIBRE_APP_BASE=./ npm run build` gives a
  relocatable static build (~250 MB; ~190 MB skipping JupyterLite) of
  apps/geolibre-desktop/dist. The built-in plugin ships in the build, so the
  demo link is `…/?plugin=cng-map&data=<sample>&dataType=cng-map` — the
  dataType hint routes the download straight to our file handler. No trust
  prompt, no registry wait, no deployment.json needed. No registry
  submission or upstream PR happens unless Chris asks.

### Order of work

1. Extension schema + prose, with one worked sample (a GeoLibre-made map as
   `.map.json`).
2. Plugin import path + demo link on the Pages site.
3. Plugin export path (round-trip), then the memo entry on what the exercise
   taught the core spec.

## Left to the builder

- Exact plugin API calls (read the saved docs in the research scratchpad and
  the published typings; the API surface is large).
- How much of `LayerStyle` the import applies natively vs. passes through
  compiled MapLibre style on first release.
- Whether the sample in (1) is hand-written or produced by the plugin's own
  exporter once (2)–(3) land.
