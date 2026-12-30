# What seven implementations taught the spec

Seven tracks were built or surveyed against Cloud-Native Map 0.1.0 in
parallel, deliberately across renderer families rather than within one.
Each kept a friction list. This note consolidates them: what each track
taught, what was applied to the spec, and what is left for a decision.

The method matters for reading the rest. One client (`cng-map-remix`)
was written clean-room from the spec text alone, so every place two
readings diverge is a spec bug rather than a shared assumption. The
others were written by people who could read each other's code, and the
seventh is not a renderer at all but a sweep of systems that might one
day consume a map document. Where a finding appears in only one list it
is a renderer's problem; where it appears in two it is the spec's.

## One lesson per track

**QGIS (`qgis-cng-map`) — the spec speaks a language desktop GIS does
not.** Every bound in the document is a WebMercatorQuad zoom; QGIS
layers and canvases are scale denominators, and the only conversion
formula in 0.1.0 lived in the STAC inline-profile section as a
conversion rule for someone else's extension. The plugin had to derive
the bridge itself, pick a pixel size (OGC 0.28 mm, which QGIS's own
WMS/WMTS code assumes, against MapLibre's 512 px at 96 dpi), and then
accept that a scale range fixed at build time cannot honour a zoom bound
exactly once the reader pans north. Nothing in the spec acknowledged
that a non-tiled client *cannot* be exact. That is now a conformance
statement rather than a guess.

**MapLibre GL JS (branch `cng-map`) — the reference implementation
proves which rules are mechanics and which are policy.** Because
MapLibre *is* the style language, the merge rules cost one pure function
from JSON to one `StyleSpecification` and nothing in the renderer. What
it could not do is more informative than what it could: vector tiles
with no style are skipped because a style is built before any tile is
fetched, COG render parameters are ignored because no `cog://` protocol
in the wild takes them, and map-level `attribution` is *returned*
because `AttributionControl` collects from sources and a map's own
attribution belongs to no source. Three "limitations" that are really
spec gaps, each now written down.

**deck.gl (`cng-map-deckgl`) — "MapLibre style JSON, unmodified" is a
conformance claim with no conformance level.** This track is a stress
test of one sentence: can a renderer that is not MapLibre honour a
MapLibre stylesheet? The answer is mostly, with a measured list of
exceptions — and the exceptions are not arbitrary. `["zoom"]` is the
structural loss, because every other construct is a pure function of the
feature and that one is a function of the frame. It also produced the
single most useful measurement in the sweep: `slot` is binary per
architecture, not best-effort by degree. One canvas or two, counted in
the DOM, with screenshots of the same view either honouring
`below-labels` or covering every basemap label.

**OpenLayers (`cng-map-openlayers`) — the renderer that speaks every
service natively still cannot honour the flagship field.** WMS, WMTS,
XYZ, OGC API — Tiles and COG are all first-class OL sources with no
proxy, which is exactly the diversity the track was for. But
`ol-mapbox-style` merges consecutive runs of style layers sharing a
source, so OpenFreeMap Liberty's 111 style layers collapse to 3 OL
layers with run sizes 1/1/109 and the label boundary buried inside the
109. Several demo maps written with `below-labels` rendered *invisible*
under the basemap — not an error, just painted over. The second lesson
is quieter: most OL sources are lazy, so `alternates` only works for the
source types that eagerly fetch something, and a fallback that
*succeeds* is still worth reporting.

**`cng-map-remix` (clean-room) — the divergences are where the words
were.** Twenty-one findings, and the ones that matter are the ones no
other client hit because no other client was forbidden from reading the
others: relative references *inside* a referenced stylesheet are
unspecified; "all style layers that can draw the data apply" is not
decidable from the document; the basemap's sprite has no defined name
(it reserved `default`, a guess, which is now the rule); a layer id
containing `:` makes an unresolvable icon name. It also shipped the
closed status vocabulary the spec has now adopted verbatim, because a
panel that must tell a reader *why* a layer is not there cannot invent
the reason in the UI.

**Map Studio (`cng-map-studio`) — an editor pulls on different threads
than a viewer.** A viewer resolves a document; an editor must produce
one, and that is where `style` being `href` XOR `layers` hurt most: the
moment a user changes one colour on a cataloged layer, the editor has to
fetch the publisher's stylesheet, inline every layer, and throw away the
reference and all its future updates. (0.1.0 fixed that with the patch
rule; the open question is now *which* patch semantics — see the memo.)
It also measured the label-boundary heuristic against three real
basemaps and proposed the `text-field` test the spec adopted, and it is
the source of the observation that raster portrayal living in `source`
makes a generic style editor impossible: "change this layer's colours"
has two implementations and no shared shape.

**The interop sweep — the adoption barrier is not a missing field, it
is a missing sentence.** RustGIS, geobox, squidmaps, ArcGIS Web Map JSON
and twenty-odd portal formats were read for what they would have to do
to consume a map document. Six of the seven research files converge on
the same conclusion from different directions: an implementer at
Masterportal or EOX or QGIS reads "MapLibre style JSON is the single
style encoding" and correctly concludes the format cannot represent
their portal, so they stop. A conformance split — consumers MUST render,
exporters MAY be lossy and MUST declare what they dropped — converts a
hard no into a converter PR. That is memo item 2, and it is the one the
sweep would spend its single change on.

## What was applied

Twenty-one fixes, each confirmed by two or more tracks, in four commits.
None of them decides anything in the memo below.

- `93d552b` — **Zoom and scale conventions** (one table of every zoom
  field and its inclusivity; the resolution and scale-denominator
  formulas in the body; the sign flip; scale bounds are approximate).
  **Layer status** (a closed seven-term vocabulary). **Degraded
  placement** (`below-labels` is best-effort by architecture; three
  renderer families MUST place overlays above the whole basemap and
  report `approximated`; `cng:label-boundary` reserved). Plus: `layers`
  is bottom-to-top and switchers top-first, the exclusive tie-break, and
  map-level attribution.
- `cc7ad49` — **Source Object**: `data_type` REQUIRED on
  `pmtiles`/`tilejson`/`ogc-tiles` with header-wins precedence;
  `source.size`; `wmts` `href` is GetCapabilities plus an optional
  `template` and `format`; the `cog` required-core / optional-hints
  split, matplotlib colormap names, no parameters in the href, and
  skip-with-reason for an unreprojectable CRS; `view.bbox`; binding keys
  on the chosen delivery.
- `9ac6a22` — **Style**: optimistic binding with authoritative
  `source_layers`; the normative default portrayal as a file
  (`examples/default-portrayal.style.json`); `maplibre-style` as an
  overlay; the opacity rules; the sprite id `default` and the `:`
  collision; `thumbnail` as a reference and relative URL templates; fork
  thumbnail semantics; feature identity.
- `07af768` — **Extensions** (no `fog`; inline a source object under
  your own prefix; a basemap-changing extension does not change
  overlays, with the terrain sentence also in the maplibre extension),
  **Known gaps** pruned and extended, **CHANGELOG**.

### Where the evidence overrode the brief

Three places where what the lists said differed from the instruction, and
the lists won:

1. **Dropping `background` from an embedded overlay style.** The
   MapLibre fork's `embedStyleAsLayer` namespaces and rewires every
   layer including `background`; `cng-map-remix` drops it. The spec now
   says drop it, because a background in an overlay covers the basemap —
   which is never what a document that has a basemap means.
2. **The `:`-in-layer-id rule is reject, not escape.** Escaping is
   possible and was offered as an option. But the failure mode of
   getting it wrong is a silently missing icon, which reads to a user as
   a data problem and sends them hunting in the wrong place. Rejecting a
   document is loud and cheap; publishers control their own layer ids.
3. **`extent.zoom_range` was not renamed.** It went to the memo instead
   (item 13), not applied, because renaming a field is the one change in
   that batch that breaks documents, and 0.1 is early enough that it
   should be a decision rather than a drive-by. It was then decided and
   applied — see item 13.

## The decision memo

Each item was a question reserved for Chris. **All seventeen are now
decided**, and each item below carries its decision: applied to the spec,
shipped as a draft extension, or deferred to 0.2. The questions,
evidence, options and recommendations are left as written so the record
shows what was weighed. Citations are to the seven friction lists and to
the research notes in `scratchpad/interop/`.

### 1. QUAC's boundary, and RFC 7396 for style overrides

**Question.** Where does this spec stop and QUAC start, and do we
replace our replace-and-append patch rule?

**Evidence.** `others.md` #3 and `ecosystem.md` #17 both say adopt
QUAC's: overrides merge as **RFC 7396 merge patch, except `layers`
merges by each layer's `id`, and an override layer whose `id` the style
lacks is ignored**. QUAC *merges* where we *replace*, *ignores* where we
*append*.

**Options.** (a) Keep ours. (b) RFC 7396 with the id exception.
(c) Merge, keep append.

**Recommendation: (b).** Merge is what "change one colour, keep the
publisher's updates" needs; replacement defeats it. State the boundary:
we own `basemap`, camera, `projection`, `slot`, layer order and
lineage; QUAC owns forms and field rules.

**Decided — RFC 7396 merge patch with the `id` exception, plus the QUAC boundary sentence (applied, this commit).**

### 2. The conformance split, and a required MapLibre-style core profile

**Question.** What must a *consumer* render, and what may an *exporter*
drop?

**Evidence.** Six of seven research files converge; `ecosystem.md` #22
calls it the highest-leverage paragraph available. deck.gl is the proof:
conforming by the letter of 0.1.0 while dropping sprites, glyphs and
every renderer-state operator. Esri's published matrix bounds a profile
from outside — a style inside it needs *zero* ArcGIS translation.

**Options.** (a) Nothing. (b) The split paragraph. (c) The split plus a
named core style profile.

**Recommendation: (c).** The paragraph turns "this format cannot
represent our portal" into a converter PR; the profile makes conformance
a validator check rather than a runtime argument.

**Decided — the conformance split *and* a named core style profile; option (c) (applied, this commit).** Item 20 folds in here: the profile's expression subset is the line it asked for.

### 3. Pinning the style dialect

**Question.** Add `style_spec: {dialect: "maplibre", min_version: …}`,
and reference which package normatively?

**Evidence.** `ecosystem.md` #1: "impossible to retrofit; everything
else depends on it". `@maplibre/maplibre-gl-style-spec` is BSD-3-Clause;
`@mapbox/mapbox-gl-style-spec`'s licence is the Mapbox TOS, conditional
on an account in good standing. The dialects have diverged: Mapbox-v3's
`imports`, `fragment`, `lights` and `fog` have no MapLibre equivalent.

**Options.** (a) Prose only. (b) The field. (c) Both.

**Recommendation: (c), soon.** The prose costs a sentence and removes
the licence trap today; the field is the only way a later reader knows
which dialect a 2026 document meant. We already argue `fog` is a Mapbox
spelling, which concedes the distinction is load-bearing.

**Decided — both the normative MapLibre sentence and the `style_spec` field; option (c) (applied, this commit).**

### 4. `controls` and `interaction` in core

**Question.** Does a map document say whether zoom buttons appear and
whether the scroll wheel zooms?

**Evidence.** `squidmaps.md` #3/#4; `ecosystem.md` #24 — every portal
format carries controls in the same file as the layers (Origo's 24,
Masterportal's 30+, EOX, map0): "a `.map.json` opened in Masterportal
would have no tools at all". `scroll_zoom` alone justifies
`interaction`: scroll capture is a bug every embedder hits.

**Options.** (a) Neither. (b) `interaction` only. (c) Both in core.
(d) A named extension.

**Recommendation: (b) in core, (d) for `controls`.** `interaction` is
six booleans about how the reader moves the camera — the same subject as
`view` and `extent`. `controls` is application chrome, and that road
ends at ArcGIS's `formSignatureInput`.

**Decided — `interaction` in core, `controls` as an extension; options (b)+(d) (applied, this commit; see [extensions/controls](../extensions/controls)).**

### 5. `basemaps[]` or a single `basemap`

**Question.** One basemap slot, or a list with a selected id?

**Evidence.** `ecosystem.md` #3: every peer ships a list — map0, Terria
`baseMaps{items, defaultBaseMapId}`, MapStore `backgrounds[]`, ArcGIS
`baseMap.baseMapLayers[]`. Both editors here shipped a basemap switcher
with the list baked in, and both apologised for it in their READMEs.
eodash instead role-tags links, needing no privileged slot.

**Options.** (a) Keep one `basemap`. (b) `basemaps[]` + a selected id.
(c) Drop the slot; mark basemaps by role among `layers`.

**Recommendation: (b), 0.2.** One slot forces every editor to bake a
tile vendor into itself; (c) loses what the slot buys, a defined label
boundary. Spell it `basemaps[]` with `selected`, a lone `basemap` being
the one-element case.

**Decided — `basemaps[]` with `selected`; option (b), deferred to 0.2 (not applied).**

### 6. The CRS story

**Question.** What does a non-3857 document mean, and may a layer name
its source CRS?

**Evidence.** `ecosystem.md` #6: "the single biggest blocker to the
entire European SDI cluster, and it is not close". Tailormap carries
EPSG:28992 with WKT, proj4, bounds *and* unit; EOX promoted
`eodash:mapProjection {name, def, extent}` to STAC; geobox renders six
European CRSs **with a different basemap catalogue per projection**. In
QGIS `projection` governs display only, so scale bounds come out wrong.

**Options.** (a) Presentation-only. (b) `{code, def, extent}` plus a
per-source CRS. (c) Both, plus the `102100`→`3857` alias.

**Recommendation: (c).** (a) alone is honest and useless. The object
form costs a schema branch; per-source CRS lets a round trip restore
what it read.

**Decided — the object form, per-source CRS and the `102100` alias; option (c) (applied, this commit).**

### 7. Data filters

**Question.** A `geoparquet` layer cannot express `WHERE state = 'CA'`.
Should it?

**Evidence.** `ecosystem.md` #9 calls "filters need no field" the most
contested line in the spec: kepler's typed `visState.filters[]`, Felt
FSL, CartoSym (CQL2 selector separated from symbolizer *as a modelling
principle*), QUAC `quac:feature_filter`. deck.gl #6 is the local proof:
hyparquet can push down row-group predicates and gets none to push.

**Options.** (a) Keep the line. (b) A `filters[]` block
(`{id, field, type, value, domain?, inverted?, applies_to[]}`). (c) An
extension.

**Recommendation: (b), scoped to data filters.** Two things are
conflated: a *draw* filter, which needs no field, and a *data* filter —
which rows to fetch. On columnar sources the second is noticed on day
one.

**Decided — the `filters[]` block, as an extension rather than core; option (c) with (b)'s shape (extension, this commit; see [extensions/filters](../extensions/filters)).**

### 8. Nested groups, or flat

**Question.** `groups` is flat. Real layer trees nest.

**Evidence.** `arcgis.md` #3, `others.md` #6 and `ecosystem.md` #5 —
recursive trees in ArcGIS `GroupLayer`, GeoLibre, QGIS layer trees,
QWC2, map0, Masterportal, Tailormap, uMap: "one level will not hold a
real QGIS project". Two flat encodings exist: VC Map's dot-path `name`
(arbitrary depth, field-proven commercially) and a flat array with a
`parent` pointer.

**Options.** (a) Depth-1 is deliberate, flattens on import.
(b) `parent` on the Group Object. (c) Dot-paths.

**Recommendation: (b).** It keeps render order decoupled from tree
structure, which is what makes `layers` the one source of draw order; a
dot-path overloads one string with identity *and* position, so renaming
a group becomes a rewrite.

**Decided — `parent` on the Group Object; option (b) (applied, this commit).**

### 9. The document / delta boundary

**Question.** Where does the map document stop and session state begin?

**Evidence.** `ecosystem.md` #24: VC Map and geoadmin both drew this
line deliberately and wrote down why (read geoadmin's
`2021_03_16_url_param_structure.md`). Our clients each invented an
answer — remix gzips the document into `#doc=`, Map Studio base64s it
into the hash.

**Options.** (a) Out of scope, stated. (b) A canonical fragment
encoding of `{center, zoom, bearing, pitch}` plus per-layer visibility
and opacity. (c) A presentation profile, as CartoFile does.

**Recommendation: (b).** Packing a whole document into a URL is the
expensive version of the same need and breaks at a few hundred
kilobytes. A canonical delta is a dozen lines. (c) is a second
specification.

**Decided — the canonical fragment encoding of the delta, as an extension; option (b) shipped per (c)'s packaging (extension, this commit; see [extensions/session-delta](../extensions/session-delta)).**

### 10. Credentials, and a per-source auth hint

**Question.** May a document carry credentials, and may a source say
what it needs?

**Evidence.** `ecosystem.md` #4 frames this as a correctness gap in
"resolvable from the document alone". UNDP GeoHub's live saved styles
embed Azure SAS tokens in `pmtiles://…?sv=…&sig=…`; kepler.gl maintains
a credential-field denylist because the format had no rule; MapStore
pairs layer `security` with browser-only `credentialStorage`, "the
pattern to copy".

**Options.** (a) Nothing. (b) MUST NOT embed credentials, plus a
warn-on-credential-shaped-params SHOULD. (c) Both plus `source.auth:
{scheme: none|query-param|header|referrer-restricted|oauth}`.

**Recommendation: (c).** A shareable document makes an embedded token a
bug the format invited. (b) alone leaves every commercial basemap and
real WMTS unshareable, and implementers will invent `source.apiKey`.

**Decided — MUST NOT embed credentials plus the `source.auth` hint; option (c) (applied, this commit).**

### 11. Annotations

**Question.** Text, arrows, ink, placed images, parametric shapes.

**Evidence.** `ecosystem.md` #10 calls an annotation model "the
most-implemented thing cng-map lacks": Felt `elements` +
`element_groups`, uMap (the features *are* the map), squidmaps'
`@freehand-*`/`@arrow-*` with `@locked`/`@hidden`, JupyterGIS, ArcGIS
map notes. `squidmaps.md` #12 wants one shared `annotation:` extension
rather than three vendor prefixes.

**Options.** (a) Known gap only (done). (b) A core annotation layer: an
inline GeoJSON FeatureCollection with namespaced properties plus groups.
(c) An extension of that shape.

**Recommendation: (c) now, (b) if adopted.** Felt's shape needs no new
source type and no new style encoding. Parametric geometry — a circle
that stays a circle through editing — is unsettled and should not block
the rest.

**Decided — the Felt shape as an extension now, core if adopted; option (c) (extension, this commit; see [extensions/annotations](../extensions/annotations)).**

### 12. Reserved names: bookmarks, time, active layer

**Question.** Reserve field names now for things deferred?

**Evidence.** Bookmarks appear in 6 of 7 portal formats (`arcgis.md` #2,
`ecosystem.md` #18: ArcGIS `bookmarks`, GeoLibre, kepler
`cameraBookmarks[]`, MapStore `mapViews[]`, VC Map `viewpoints[]`, QGIS
Map Themes). `ecosystem.md` #14 separates a temporal domain from the
clock. Active layer: `quac:active_collection`, GeoLibre
`selectedLayerId`.

**Options.** (a) Nothing. (b) Reserve `bookmarks`, `time`,
`active_layer`, undefined. (c) Define bookmarks now.

**Recommendation: (b), plus (c) for bookmarks in 0.2.** Reserving is
free and stops three implementations coining incompatible spellings of
one word — exactly what reserving `dimensions` prevented. Esri's scar is
the warning: ship the view primitive, not an authored narrative.

**Decided — reserve all three; option (b), with bookmarks defined in 0.2 (reserved, this commit; definition deferred).**

### 13. Renaming one of the `maxzoom` conventions

**Question.** Three `maxzoom`s, two conventions. Rename one while 0.1 is
still cheap?

**Evidence.** Four tracks hit it. Map Studio #7: "we got it right only
because the spec says so twice in bold; anyone implementing from memory
will get it wrong." deck.gl #14 wanted the table (applied) and *no*
semantic change. `ecosystem.md` #7 found QGIS's own converter
subtracting 1 from `maxzoom` in shipping code.

**Options.** (a) The table only. (b) `extent.zoom_range: [min, max]`,
both inclusive. (c) Rename the Layer's.

**Recommendation: (b), now or never.** The table removes the
*implementation* error, not the *reading* error: two fields spelled the
same, meaning different things. (c) is wrong — the Layer's exclusivity
is MapLibre's.

**Decided — rename to `extent.zoom_range: [min, max]`, both inclusive; option (b) (applied, this commit — breaking while 0.1).**

### 14. A local-file source placeholder

**Question.** May a document name a layer the reader must supply?

**Evidence.** QGIS #11 is sharpest: in a desktop client *most* layers
are local files, so exporting a real project writes a document holding a
fraction of what the user sees. `geobox.md` #4 proposes
`source: {type: "local", name: "rivers.shp"}`. remix marks them
`local: true` with an opaque `ref`; Map Studio warns.

**Options.** (a) Keep the editors-MUST-warn rule. (b) A `local` source
type: a name, optional media type and size. (c) Inline everything.

**Recommendation: (b).** The present rule asks a desktop client to lie
or to refuse to save its own work, and users expect save-and-reopen
before publish. Make it non-conforming for a *published* document.

**Decided — the `local` source type; option (b) (applied, this commit).**

### 15. Flipping the `slot` default

**Question.** Should `above-labels` be the default?

**Evidence.** deck.gl's slot measurement is the case: the default is a
value a whole class of conforming clients cannot implement at any level
of effort. In OpenLayers `below-labels` means "under the basemap's
polygons and lines too", which rendered demo maps invisible. MapLibre,
remix and Map Studio all honour it.

**Options.** (a) Keep it, require reporting (applied, `93d552b`).
(b) Flip. (c) Keep it; let the basemap declare the boundary.

**Recommendation: keep (a), pursue (c), do not flip.** The default
should be the authored intent, not the lowest common denominator:
flipping makes correct clients' maps worse to spare the rest a warning.
The reader is now told, which was the gap.

**Decided — keep (a), pursue (c), do not flip (already applied in `93d552b`; no change this commit).**

### 16. A `purpose` enum on `alternates`

**Question.** May an alternate say *why* it exists?

**Evidence.** remix #19: entries are ordered by author preference, but
nothing distinguishes "faster", "the only one this environment reads"
and "lower fidelity", so the client scores by source type — a guess
about intent. deck.gl #5: "serves it better" is unconstrained. `size`
(applied) answers only "faster".

**Options.** (a) `size` is enough. (b) A closed enum
(`primary`/`faster`/`fallback`/`lower-fidelity`/`rendered`). (c) A free
`note`.

**Recommendation: (b).** The cases `size` cannot reach are the ones that
changed behaviour: `rendered` is what the Zarr-via-tile-service case
needs — a *rendering* of the data, not the data — and `lower-fidelity`
stops a client preferring a cheap delivery that loses the map.

**Decided — the closed `purpose` enum; option (b) (applied, this commit).**

### 17. Legend `values`, and derive-plus-overrides

**Question.** Extend the Legend Object?

**Evidence.** deck.gl #12: a derived legend "MAY produce a legend less
informative than no legend" — a `match` has categories but no labels. It
asks for a `values` member (which data values an entry covers) so legend
clicks drive filtering. `ecosystem.md` #12 calls GeoLibre's design the
survey's best idea: store only the user's edits as `overrides` over a
derived legend, so they survive layer changes.

**Options.** (a) `values` only. (b) Both. (c) The full eodash
`colorlegend` vocabulary.

**Recommendation: (a) now, (b) in 0.2.** `values` is additive, pairs
with the `field` member already there, and completes the legend→filter
wiring `field` was added for. Derive-plus-overrides needs the
conformance split (item 2) first.

## Addendum: the RustGIS track (reported after consolidation)

An eighth implementation — a CNG Map reader inside RustGIS (local branch, not
published) rendering documents headlessly through `rustgis-cli render` — landed
after the memo above was written. Full notes: `docs/research/rustgis-frictions.md`.
It confirmed the degraded-slot rule is sufficient (slot interleaving is
unimplementable in a per-layer compositor, as predicted) and that the alternates
worked example is the right test. New decisions it adds to the pile:

18. **`cng:label-boundary` has two spellings in the spec** — a `metadata` key and
    a reserved empty `symbol` layer id. They are not interchangeable (the second
    changes the basemap's layer count). Pick one.
    *Applied — this commit (reserved empty `symbol` layer; metadata key removed).*
19. **Split alternates *choice* from alternates *failover*.** Choice is a pure
    function of the document; failover means unwinding a half-built layer. Most
    clients will implement the first only; the text should allow that.
    *Applied — this commit (choice MUST, failover SHOULD, `failed` reported either way).*
20. **The expression-profile question got its natural line:** lookup-table
    expressions (`match`/`case`/`step` over `get` with literal results) are
    portable; zoom- and state-dependent expressions are a renderer feature. In
    RustGIS the same stylesheet renders losslessly on the tiled form of a dataset
    and lossily on the file form — the sharpest version of this problem yet.
    *Decided — folded into item 2: the core style profile makes the lookup-table
    subset REQUIRED and the renderer-state operators the renderer tier (applied,
    this commit).*
21. **The scale-conversion latitude clause is wrong for desktop GIS** (a baked
    `cos(lat)` goes stale as the reader pans). Allow a fixed equatorial reference
    reported as approximated, and move the exclusive-vs-inclusive `maxzoom`
    latitude into the zoom table itself.
    *Applied — this commit (both halves).*
22. **Say that a style's meaning includes what is absent** — an outline-only
    style must not grow a default fill in one-symbol symbology models. One
    warning sentence in the Style Object section prevents a silent solid-fill bug.
    *Applied — this commit.*
23. **Map-level status**: an unenforced `extent` or ignored `projection` has no
    layer to hang a report on. The status vocabulary needs a document-level home.
    *Applied — this commit (map-level status list, same vocabulary).*
24. **`data_type` on `tilejson` is sharper than stated**: a wrong value picks the
    wrong code path before any byte arrives and draws nothing silently.
    *Applied — this commit (named in the data_type precedence text).*

Its "examples resolve to nothing" complaint was fixed the same afternoon by the
canonical corpus (13 documents, hrefs verified live).

**Decided — `values` now; option (a), with derive-plus-overrides deferred to 0.2 (applied, this commit).**

## Authoring frictions from the flagship samples

The eight flagship samples were the first documents written as *maps*
rather than as spec tests: real datasets, surveyed from the Portolan
registry and the wider ecosystem, every href live and link-checked.
Authoring them surfaced five more frictions. All are flagged for 0.2
except item 25, which is decided and fixed now.

### 25. Extension identity vs hosting

**Question.** Which URL *names* an extension (and the core schema)?

**Evidence.** The schemas' `$id` said `cholmes.github.io` while that
site 404'd (Pages was never enabled), so the documents that actually
shipped cite `raw.githubusercontent.com` in `extensions[]` — the
declared identifier and the only URL that resolved contradicted each
other, and the link checker enforced the contradiction: a sample citing
the canonical identifier failed CI.

**Decided — fixed (this commit).** GitHub Pages is now live on the
repo. The canonical identifiers are the
`https://cholmes.github.io/cng-map-spec/...` URLs, applied across the
schemas' `$id`, the samples' `extensions[]` arrays, and the
describedby/derived_from links that had fallen back to raw URLs.
`raw.githubusercontent.com` stays out of normative identity.

### 26. No per-layer time-slice field

**Question.** How does a layer say *which time* of a time-varying
dataset it shows?

**Evidence.** The Hurricane Melissa NHC cone dataset carries 80
advisories; the sample pins the final one only by hard-coding a draw
filter `advisory_seq == 80` — a styling mechanism doing a data-slicing
job, invisible to any time UI. The GIBS daily sample works only because
that service accepts the literal string `default` for `{Time}`; a
dimensioned service without that convenience has no document-level home
for the value.

**Options.** (a) Leave it to draw filters and service defaults. (b)
Give the reserved `time` name (item 12) a per-layer data-slice member.
(c) A generic per-layer `dimensions` map.

**Recommendation: (b), flagged 0.2.** The reserved `time` at 0.2
should include a per-layer data slice, coordinated with the filters
extension so a slice and a `range` filter on the same field do not
fight.

### 27. `purpose: "rendered"` has no vector story

**Question.** Is a `rendered` alternate meaningful for a vector layer?

**Evidence.** A server rendering of a vector layer bakes a style into
pixels — and it is the *server's* style, not the document's. The layer's
own `style`, its legend wiring, its tooltips all describe something the
delivered pixels do not show. The enum invites implementers to try it
anyway; nothing in 0.1.x says what a client should do with the
document's style when the delivery is somebody else's rendering of the
same features.

**Options.** (a) State that `rendered` is raster-only. (b) Define the
style contract for a vector rendering (the server honours the
document's style, or declares which style it baked).

**Recommendation: (a) at 0.2, flagged 0.2** — one sentence closes the
hole; (b) is a service-coordination problem the document format cannot
enforce alone.

### 28. Raster legends can't wire values

**Question.** Does `legend.field` + `values` mean anything on a raster
layer?

**Evidence.** On a raster, `field` means a band — and a pre-colorized
RGBA COG has no class band at all. WorldCover's legend is therefore
authored colors with no `values`: correct to look at, wired to nothing.
The legend→filter interaction that `field` + `values` was added for
(item 17) is vector-only in practice.

**Options.** (a) Acknowledge the asymmetry in the Legend section. (b)
Derive `values` from a colormap/classification member when one exists.

**Recommendation: (a) at 0.2, flagged 0.2** — say legend wiring is
defined for vector layers and for rasters with a class band; (b) is a
possible later addition once render parameters carry colormaps.

### 29. An xyz alternate of a dimensioned WMTS is a snapshot

**Question.** What does an `xyz` alternate of a WMTS layer with
`dimensions` actually deliver?

**Evidence.** The GIBS sample's `xyz` fallbacks bake the dimension
value (the date) into the URL template. The WMTS primary is a
time-varying layer; its alternate is a snapshot of one slice. A client
that switches deliveries silently changes the layer's semantics from
"daily imagery" to "this one day".

**Options.** (a) One explicit sentence in the alternates or wmts
section. (b) Forbid alternates across dimensioned sources.

**Recommendation: (a) at 0.2, flagged 0.2** — the snapshot is often
exactly what the author wants (a pinned fallback); it just must be
named for what it is.

**Operational notes.** `tiles.portolan-sdi.org`'s raster tiler answered
502 throughout 2026-12-30 (the vector side stayed healthy); the
world-land-cover sample's `rendered` alternate depends on it.

