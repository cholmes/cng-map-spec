# Cloud-Native Map 0.1.0 — what an implementation ran into

Written while building `project.importCngMap` in this tree: a reader for the
[Cloud-Native Map specification](https://github.com/cholmes/cng-map-spec) v0.1.0, against RustGIS
at `b0b8fde2e`. Every entry names the spec section and the file and line where the decision landed,
so a spec editor can see what the words cost.

RustGIS is an unusual second implementation, and that is the point: it renders MapLibre style JSON
(`crates/tiles/src/style.rs`) **without being MapLibre**, and it also has a symbology model of its
own (`crates/map/src/symbology.rs`) that a document has to survive a translation into. Where the
two disagree, the disagreement is a fact about the spec, not about this codebase.

Files written:

| File | What it is |
|---|---|
| `crates/map/src/cngmap.rs` | the document types, bounded; source dispatch; the alternates rule |
| `crates/map/src/cngmap/style.rs` | MapLibre style layers folded onto a RustGIS feature layer |
| `crates/engine/src/cmd/cngmap.rs` | `project.importCngMap`, the command every front end gets |
| `docs/cng-map/fixtures/*.map.json` | five documents that point at data that actually exists |

Rendered headlessly with `rustgis-cli render <doc>.map.json <out>.png --width 1200 --height 800`
(pictures land in `docs/cng-map/out/`, which `.gitignore` keeps out of the repository):

| Fixture | What drew | Status reported |
|---|---|---|
| `01-basic` | all three: OpenFreeMap Liberty basemap, OpenTopoMap XYZ at `opacity: 0.55`, two inline GeoJSON peaks with an inline circle style | 2 loaded, 1 approximated (slot) |
| `02-pmtiles` | the Protomaps Firenze archive by byte range — water, roads and buildings, with the inline style's `["interpolate", ["exponential", 1.5], ["zoom"], …]` line width evaluated | 1 loaded, 1 approximated (slot) |
| `03-cog` | a Sentinel-2 B01 COG in **UTM 36N**, reprojected to Web Mercator, `bidx: [1]` and `rescale: [[0, 3000]]` applied | 1 approximated (`nodata`, `colormap_name`, slot) |
| `04-alternates` | the third delivery: canonical `zarr` unsupported → `ogc-tiles` with a non-WebMercatorQuad matrix set unsupported → the PMTiles alternate drew | 1 approximated (not the canonical source) |
| `05-groups` | UScounties FlatGeobuf read in place by range, twice; the exclusive group left only the outline layer on | 2 loaded, 1 approximated, 1 hidden-by-group |

The COG result **refutes** a prediction in the prior assessment: UTM COGs are not out of reach
here. `terrio-crs` reprojects the tile, and the required `bidx`/`rescale` core went through
unchanged. The spec's CRS clause ("a client that cannot reproject MUST report the layer `skipped`")
is right to be conditional.

---

## 1. `slot` is unimplementable here, and the degraded rule is *almost* enough

**Spec**: "Rendering a map document" step 2e, and
[Degraded placement](https://github.com/cholmes/cng-map-spec#degraded-placement).
**Code**: `crates/engine/src/cmd/cngmap.rs` (`add_tiles`, the `if !basemap` report).

Confirmed, exactly as the prior assessment predicted. RustGIS composites one pixmap per tile layer
(`crates/tiles/src/draw.rs:285`) and blends the stack; `TileLayer.over` places a tile layer over a
*RustGIS map layer*, never inside another style's layer list. There is no style-layer index to
insert at, so no amount of care implements `below-labels`.

The degraded rule is written correctly and I could implement it in one line: place the overlay
above the whole basemap and report `approximated` with a reason. **It is sufficient.** Two things
are missing, though:

- **The reserved `cng:label-boundary` key has no stated form.** The spec says a style "MAY mark the
  layer the overlays go before with `"metadata": {"cng:label-boundary": true}`", and separately
  calls `cng:label-boundary` a "reserved empty symbol layer id". Those are two different
  conventions and the document says both. I implemented both
  (`crates/map/src/cngmap.rs::declares_label_boundary`) because I could not tell which was
  normative. **Pick one.** A metadata key on an existing layer and a reserved empty layer are not
  interchangeable: the second changes the basemap's layer count, which matters to anyone indexing
  by position — which is the whole problem being solved.
- **A client that cannot interleave has no way to say so in advance.** The status vocabulary
  reports it per layer after the fact. A document author who cares (a hillshade meant to sit under
  labels) learns nothing until a reader opens it. Not actionable in 0.1, but worth a line in Known
  gaps.

## 2. `data_type` vs. header precedence is clear in prose and unenforceable in practice

**Spec**: [data_type](https://github.com/cholmes/cng-map-spec#data_type).
**Code**: `crates/map/src/cngmap.rs::fit`, `crates/engine/src/cmd/cngmap.rs::add_tiles`.

The precedence rule ("the archive's own header wins at runtime") is well written and I agree with
it. But it is unimplementable at the point where a client has to *act on* `data_type`, because the
decision it drives happens before any byte is fetched:

- `data_type` decides which RustGIS `TileKind` the layer becomes, and `TileKind` is chosen when the
  tile layer is created, which is before the archive is opened.
- For `pmtiles` RustGIS reads the header anyway and does the right thing, so the declaration is
  harmless.
- For `tilejson` the declaration is *load-bearing*: `TileKind::Vector` and `TileKind::Raster` are
  different code paths and the TileJSON is fetched by the path that was already picked. A
  `data_type: "raster"` on a vector TileJSON draws nothing and the client never finds out.

So the asymmetry the spec names ("the schema enforces presence, the truth is not checkable") has a
sharper edge than stated: for one of the three types carrying the field, a wrong value is not a
warning, it is a blank layer. Suggest adding: *clients SHOULD pick the code path from the header
where they read one before committing, and MUST report `approximated` naming the mismatch.*

Separately, I could not implement the mismatch warning at all, because the engine command and the
tile reader are on opposite sides of a boundary — the reader knows the header, the importer knows
the document, and nothing carries the declaration down. That is a RustGIS problem, but it will be
**every** client's problem that has a tile-layer abstraction between the document and the archive.

## 3. The alternates choice rule is implementable, and the "native beats degraded" test is good

**Spec**: [Alternate deliveries](https://github.com/cholmes/cng-map-spec#alternate-deliveries).
**Code**: `crates/map/src/cngmap.rs::{Fit, fit, choose}`, tested in `fit_tests`.

This is the part of 0.1 that worked best. Modelling "support is not binary" as a three-valued
`Fit { Native, Degraded(reason), Unsupported(reason) }` and taking the lowest rank is about thirty
lines, reads cleanly, and the worked example in the spec is exactly the test I wrote. Two notes:

- **The rule as written is "first native, else…" and does not say what else.** "A client SHOULD
  take the first delivery it renders *natively*, skipping ones it could only degrade" tells me what
  to prefer but not what to do when nothing is native. I chose "the best-ranked delivery, earliest
  wins at equal rank" (`choose`), which seems obviously right, but another implementation could
  reasonably take the author's first entry and degrade it. Say so in one clause.
- **`size` as a cost model is not usable without a threshold convention.** The spec says `size`
  is "the one machine-readable ground a client has for preferring a later delivery to an earlier
  one", but a client that reorders on size is doing exactly what the next bullet forbids ("the
  client's taste against the author's order"). I used `size` only as a refusal ceiling for
  whole-file feature sources (`add_layer`, 512 MiB), never to reorder. That is conforming and I
  think it is what every client will do, so the reordering language may be dead text.

### 3b. The alternates *choice* and alternates *failover* are two mechanisms, and the spec runs them together

Measured on the spec's own `remix.map.json`. Its `fields` layer is a `geoparquet` canonical source
with a `pmtiles` alternate. RustGIS reads GeoParquet natively, so the rule picks the canonical
source — correctly — and then the fetch 404s and the layer is `failed`. The PMTiles alternate is
never tried, and the map draws nothing.

The spec does say "SHOULD try the next delivery when the chosen one fails to load", but that
sentence sits in the same bullet as the choice rule, and the two are nothing alike in code: the
choice is a pure function of the document (`cngmap::choose`, no I/O), while failover has to
unwind a partly-built layer, a half-read archive and a session's download slots. I implemented
the choice and **not** the failover, and I would guess most implementations do the same.

Suggest splitting them in the text, and saying plainly that a client MAY implement the choice
without the failover, reporting `failed` rather than reaching into `alternates`. Otherwise
"alternates make the map robust" is a promise the common implementation does not keep.

## 4. Scale denominators: the conversion is adequate, the latitude clause is not

**Spec**: [Zoom, resolution and scale](https://github.com/cholmes/cng-map-spec#zoom-resolution-and-scale).
**Code**: `crates/map/src/cngmap.rs::scale_of`, `crates/map/src/cngmap/style.rs::apply`.

The section is a real improvement and the sign-flip paragraph saved me a bug: RustGIS's
`Layer::min_scale` is the *maximum* denominator and therefore comes from `minzoom`, which is
backwards from how the field reads. Both the formula and the 0.00028 m pixel went in unchanged.

Two frictions:

- **"Evaluate the conversion at the latitude of `view.center`" is the wrong advice for a desktop
  GIS and I did not follow it.** RustGIS's scale is a property of the camera, not of a layer: it is
  recomputed every frame as the reader pans, and `Layer::min_scale` is a fixed number compared
  against it. If I bake `cos(view.center.latitude)` into the layer's bound, the layer's visibility
  becomes wrong *for the whole session* in a way that gets worse as the reader moves — the opposite
  of what the clause is trying to prevent. I used the equator (`scale_of`), which is what
  RustGIS's own `geolibre/style.rs:206` does, and reported the layer `approximated`. **The spec
  should say: a client whose scale is camera-derived SHOULD use a fixed reference latitude and
  report the approximation; the `view.center` evaluation is for clients that convert once.**
- **The "MAY treat the exclusive `maxzoom` as inclusive" latitude is load-bearing and should be
  promoted.** RustGIS's scale range is inclusive at both ends and cannot express a half-open one.
  I took the MAY and reported it. Fine — but a reader of the spec meets the exclusivity table
  first, reads three carefully-distinguished `maxzoom`s, and only four sections later learns that
  one of them may be collapsed. Put the latitude in the table.

## 5. Expression gaps bite immediately on a realistic document, and the spec cannot say so

**Spec**: [Style Object](https://github.com/cholmes/cng-map-spec#style-object) — "drawing rules are
MapLibre style JSON, unmodified".
**Code**: `crates/map/src/cngmap/style.rs::{paint_color, paint_number, shape}`.

Confirmed, and worse than predicted — but only on one of the two paths, which is the interesting
part:

- **Tiled vector sources: no loss at all.** The style layers go into
  `TileLayer.style_layers` and `crates/tiles/src/style.rs` evaluates them. The pmtiles fixture's
  `["interpolate", ["exponential", 1.5], ["zoom"], 10, 0.5, 16, 4]` on `line-width` is handled by
  the same engine MapLibre would use. This is the spec's best case and it holds.
- **Feature sources: everything expression-valued is lost.** RustGIS has no MapLibre render path
  for a dataset, so a style has to be folded into one `Symbol` per class. I kept constant paint
  values and reported every non-constant one by shape ("an interpolate expression", "a step
  expression", "a legacy stop function"). A style that does `["match", ["get", "crop"], …]` for
  fill colour — the single most common thing a published layer style does — produces a flat grey
  layer and a note.

The friction for the spec: **the same stylesheet, bound to the tiled and the file form of the same
data, renders differently in one client.** The spec sells exactly this ("This lets one stylesheet
serve both the tiled and the file form of the same data") and it is true at the document level and
false at the pixel level. That is not fixable by the spec, but it is the strongest argument for
spec implication #2 in the prior assessment: **define a core expression profile a conforming client
MUST evaluate.** Without it, a publisher cannot tell whether their style is portable, and
"MapLibre style JSON, unmodified" is a statement about syntax only.

Concretely, the profile I would have needed to implement to call this faithful is small —
`match`/`case`/`step` over `["get", …]` with literal results — and it is also exactly the profile a
desktop GIS can fold into `Renderer::Unique` and `Renderer::Graduated`, which RustGIS already has.
That is the natural line: **expressions that are a lookup table are portable; expressions that are
a function of zoom or of render state are a renderer feature.**

### 5b. "An outline with no fill" has no spelling a one-symbol model reads

**Code**: `crates/map/src/cngmap/style.rs::apply`, the `filled` flag; regression test
`cngmap_an_outline_only_style_over_areas_keeps_no_fill`.

This was a bug I shipped and then saw in a picture, which is why it is worth writing down. A
MapLibre style for polygon outlines is a `line` layer and **no `fill` layer** — absence carries
the meaning. A renderer with one symbol per layer starts from a symbol that has a fill, so the
obvious fold (apply each style layer's paint in turn) draws solid shapes where the document asked
for outlines. The fix is to notice that nothing filled and clear the fill, which is four lines and
entirely non-obvious.

The spec cannot fix this and should not try. But it is the clearest single example of why
"MapLibre style JSON, unmodified" is harder for a non-MapLibre client than it reads: the hard part
is not the operators, it is that **a MapLibre style is a list whose meaning includes what is not
in it**, and a GIS symbology model is a record whose fields all have values. Worth one sentence in
the Style Object section warning implementers that absence is significant.

## 6. `opacity` as a whole-layer composite — the latitude is there, the reporting is ambiguous

**Spec**: [Opacity](https://github.com/cholmes/cng-map-spec#opacity).
**Code**: `crates/map/src/cngmap/style.rs::apply`, `crates/engine/src/cmd/cngmap.rs::add_tiles`.

The paragraph added for whole-layer compositors is correct and I used it. One thing is unclear:
it says a client folding opacity *per feature* SHOULD report `approximated`, and separately that a
client that cannot apply opacity to an embedded stylesheet MAY ignore it, reporting `approximated`.
It does not say what a whole-layer compositor reports in the ordinary case. RustGIS composites the
whole layer for **every** layer, so by the paragraph's own logic the per-feature renderer is the
one reporting and the whole-layer one is not — which inverts which behaviour is the baseline.

I reported `approximated` for any layer with `opacity < 1` (`style.rs`, "composites the whole
layer, so features of it that overlap do not darken") on the grounds that a reader comparing two
clients should see the difference named from both sides. Suggest the spec say plainly: **both
compositing models report `approximated` when `opacity < 1` and the layer can self-overlap**, or
neither does. As written, two conforming clients produce different status reports for the same
document, which is precisely what the status vocabulary exists to prevent.

## 7. The spec's own examples cannot be rendered

**Spec**: [Examples](https://github.com/cholmes/cng-map-spec#examples).

`examples/simple.map.json` and `examples/remix.map.json` point at `data.example.com`,
`tiles.example.com` and `catalog.example.com`. Every source in them fails to load. They are
readable — my parser reads them, reports their layers, and produces the right statuses — but
`out/spec-remix.png` is a **blank white rectangle with a scale bar and the words "© Example
Imagery"**, and `out/spec-simple.png` is the demotiles basemap with nothing on it.

`examples/maplibre-extension.map.json` is the exception and it is the one that proves the point:
it renders completely (`out/spec-maplibre-extension.png` — OpenTopoMap at 0.55 over Liberty, the
Matterhorn dot, `bearing: -15` and `pitch: 65` applied, drawn flat because RustGIS ignores
`maplibre:terrain`), which is exactly what its own description promises a reader that ignores the
extension would get. One example that resolves taught me more than the two that do not.

This matters more for this spec than for most, because its claim is that a document is
**resolvable from the document alone**. A corpus of documents that resolve to nothing cannot
demonstrate that. I had to write five fixtures of my own against live data
(`docs/cng-map/fixtures/`) before I could tell whether the reader worked. Spec implication #12 in
the prior assessment ("give the spec a fixture corpus") is the single highest-value thing the spec
could add, and the bar is low: three documents pointing at OpenFreeMap, a Protomaps sample PMTiles
and a Sentinel-2 COG would have saved me a day and would catch divergence between implementations
automatically.

## 8. `legend` has no home in a GIS and I did not implement it

**Spec**: [Legend Object](https://github.com/cholmes/cng-map-spec#legend-object).

RustGIS has two legend concepts and the spec's object fits neither. A *map layer*'s legend is
**derived** from its renderer's classes (`crates/map/src/legend_classes.rs`) — there is nowhere to
put authored entries, and an authored entry that disagrees with the symbology would be a lie the
Layers pane tells. A *tile layer*'s legend is a list of **picture URLs** from WMS
GetLegendGraphic (`rustgis_data::ogc::Legend`), which matches only the spec's `image` symbol type.

So "legends are authored content, not derived from styles" is a statement a derived-legend client
cannot act on. The spec says "clients MAY additionally derive entries from styles, but a provided
legend takes precedence", which reads as *replace your derived legend with the authored one* — and
for a client whose legend is a view onto the symbology, that is a structural change, not a field to
read. Worth a sentence acknowledging that a derived-legend client reports the authored legend as
unused rather than contradicting its own symbols.

## 9. Smaller things, confirmed or found

- **`attribution` as "HTML or plain text with no way to tell which" bites on the first real
  document.** The Protomaps sample PMTiles ships
  `<a href="https://www.openstreetmap.org/copyright">© OpenStreetMap contributors</a>` in its own
  archive metadata, so a map quoting it faithfully carries markup. RustGIS draws attribution as
  plain text in the map corner, so it renders the tag. I report `approximated` when the string
  contains `<` (`add_tiles`, `style::apply`), which is a heuristic standing in for a missing field.
  **Add `attribution_type`, or say "plain text only" and let publishers strip.**
- **`thumbnail` has no consumer here at all.** RustGIS has no gallery, so the carefully-written
  absolutizing rule is unexercised. No objection — just noting that the rule's one reader is the
  web clients.
- **`popup.trigger: "hover"` has no analogue** (RustGIS identifies on click). Reported
  `approximated`, as the spec implies. Fine.
- **`extent` as a navigation limit is not enforceable** in RustGIS: there is no "prevent panning
  beyond" in the camera. Reported `approximated` at document level. The spec's SHOULD is right,
  but note that a client that ignores it entirely has no per-*layer* status to hang the report on —
  the vocabulary is per-layer and this is a map-level failure. **`approximated` with an empty
  layer name is what I did; the spec does not define a map-level status.**
- **Group `title` has no use** when exclusive-group membership is expressed as plain visibility
  (which the spec requires) and RustGIS has no group that owns a radio button. I kept the group as
  a RustGIS folder only for independent groups; exclusive ones are implemented as visibility, per
  the spec's "MUST NOT treat group membership as a second, independent visibility axis". That
  sentence is exactly right and saved a bug.
- **`source_layers` is authoritative and that is a gift.** Being able to restrict binding without
  fetching anything is what let the pmtiles fixture work on the first try
  (`add_tiles`, `q["layers"]`). Keep it.
- **The `maplibre:` extension round-trips correctly** — a reader that ignores the prefix gets the
  same two layers over the same basemap, as the example promises. I count extension fields
  separately from unknown core fields (`read_document`) and report them `skipped` with a count,
  which is what "clients that do not know an extension ignore its fields" plus "never silent"
  comes to. The Extensions section works.
- **A relative URL template needs the brace-restoration carve-out and I needed it.** `resolve` in
  the engine command joins by string rather than through a URL parser specifically so `{z}` is not
  percent-encoded. The spec's paragraph on this is doing real work; do not cut it.

## 10. For the consolidation memo

1. **Pick one spelling of `cng:label-boundary`** (metadata key or reserved layer id), not both.
2. **Say what a client does when no delivery is native** — the alternates rule stops one clause
   short.
3. **Define a core expression profile.** The split that falls out of this implementation is
   "lookup-table expressions are portable, zoom- and state-dependent ones are a renderer feature",
   and it maps onto what every desktop GIS can already express.
4. **Say which compositing model reports `approximated` for `opacity`** — as written, both can
   claim the other is the one that owes a report.
5. **Give the spec a fixture corpus against live data.** Its own examples resolve to nothing, which
   makes the "resolvable from the document alone" claim untestable.
6. **Reference latitude for scale conversion**: `view.center` is wrong for a camera-derived scale;
   allow a fixed reference and require the report.
7. **Define a map-level status**, or say that `approximated` with no layer is how map-level loss
   (an unenforced `extent`, an ignored `projection`) is reported.
8. **`data_type` on `tilejson` is load-bearing in a way `pmtiles` is not** — a wrong value draws
   nothing and never warns. Worth naming in the precedence paragraph.
9. **Split the alternates choice rule from the alternates failover rule**, and allow a client to
   implement the first without the second.
10. **Warn that absence is significant in a MapLibre style** (a `line` layer with no `fill` layer
    means an outline), because a symbology model whose fields all have values will get it wrong
    silently. This cost me a wrong picture.
