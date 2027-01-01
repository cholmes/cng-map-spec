# Rationale

This document holds the why behind the
[Cloud-Native Map spec](../README.md) and its
[official extensions](../README.md#extensions). The spec states rules;
this states what they cost, what was tried, and what broke. Nothing
here is normative.

## How the spec was made

The method was build-then-consolidate. A 0.1.0 strawman was drafted
from a survey of existing map formats and the
[stac-extensions/maps](https://github.com/stac-extensions/maps)
discussion (issues #8, #9, #11). Eight implementation tracks were then
built against it, each in a different renderer family, and their
frictions were collected into one memo
([2026-12-30-consolidation.md](2026-12-30-consolidation.md)) that drove
a revision of the spec. Where this document says "measured", it means a
behaviour observed in one of those implementations, not a prediction.

The live demos of the implementations are at
[cholmes.github.io/cng-map-spec-demos](https://cholmes.github.io/cng-map-spec-demos/).
The [appendix](#appendix-the-implementations) describes each one and
the lesson it forced.

**Formats studied** before and during drafting:

- OGC OWS Context (and Web Map Context before it): the closest prior
  standard, and the main anti-lesson. Its offering URNs put a registry
  between the document and the first pixel.
- ArcGIS Web Map JSON: the commercially successful design, and the
  source of several shapes here (one layer model for basemap and
  overlays, `GroupLayer` visibility modes, bookmarks).
- MapLibre / Mapbox style JSON: the style encoding, and the reference
  for zoom semantics.
- TileJSON, PMTiles, COG, GeoParquet, FlatGeobuf: the cloud-native
  delivery formats the source union is built from.
- The STAC maps extension, web-map-links and render extensions: the
  STAC-side vocabulary this spec composes with.
- GeoNode maps (clone_of/uses provenance), Felt, kepler.gl
  (credential denylist), squidmaps (authored legends, extent vs view),
  uMap, UNDP GeoHub (SAS-token leak), QGIS projects.
- GeoLibre `.geolibre.json` and QUAC: the two live sibling efforts;
  the boundary with QUAC is described below.
- The European portal cluster: Masterportal, Origo, QWC2, Tailormap,
  MapStore, VC Map, geobox, EOX. These drove the projections and
  controls extensions and the reserved names.

## Why a standalone document

The opening promise ("resolvable from the document alone: every
reference is a direct URL") is the one-sentence verdict on OWS Context.
OWC routed every layer through an offerings registry, so implementing
it meant implementing a second specification per service profile, and
almost nobody did. The promise also decides what can sit in the core:
`wms` and `wmts` moved to the [ogc-services
extension](../extensions/ogc-services) precisely because WMTS needs its
capabilities document unless the publisher supplies a template. With
them out, the promise holds in the core without exception.

The STAC-only alternative (grow the existing extension) was rejected
as the whole answer because inline references are confined to one
catalog object: they cannot express cross-catalog maps, a maps tree, or
forks. It is kept as the inline profile, and the intended end state is
one object model with two reference modes. The full discussion is in
[2026-12-30-cng-map-design.md](2026-12-30-cng-map-design.md).

## Why a small core and many extensions

The first public draft was one README defining everything: styling,
legends, popups, groups, projections, lineage, alternates, OGC
services. Reviewers met a 1,600-line wall for what claims to be a
simple idea. The restructure follows STAC's model deliberately: STAC's
core is a handful of fields and its ecosystem lives in extensions, and
that is what made it easy to adopt and hard to outgrow. The test used
for each candidate: if a client ignores this feature entirely, is the
result still the same map, more plainly dressed? Styling (default
portrayal instead), legends (none), popups (none), groups (flat
switcher), projections (Mercator), provenance (no lineage), alternates
(canonical source only) and interaction (the client's own gestures) all
pass. Sources, order, camera and the loss-reporting rules do not, so
they are the core.

Official extensions own unprefixed names (`style`, not `styles:style`)
because these fields were designed together and the prefixes would
decorate every real document; the core reserving the names keeps
documents unambiguous even without the declaration.

## The boundary with QUAC

QUAC is the sibling STAC profile for interactive catalog clients, and
the two are meant to compose rather than overlap. This spec owns the
**map**: `basemap`, the camera, layer order, `slot`, and lineage. QUAC
owns **forms and field rules**: how a client collects input about a
dataset and what it does with it. Where both could plausibly define a
field, the one that decides a picture is this spec's and the one that
decides a control is QUAC's. The styles extension's merge semantics are
QUAC's on purpose, so a patched style round-trips between the two.

## Core decisions

### Reserved names

`bookmarks`, `time` and `active_layer` are reserved because each is a
thing six or seven peer formats already carry under a different
spelling (ArcGIS `bookmarks`, kepler `cameraBookmarks[]`, MapStore
`mapViews[]`, VC Map `viewpoints[]`, QGIS Map Themes; QUAC
`quac:active_collection`, GeoLibre `selectedLayerId`), and reserving
one word now is cheaper than reconciling three later. `bookmarks` will
be a list of named views: the view primitive, not an authored narrative
tour.

### `bbox` wins over `center`+`zoom`

`bbox` is the viewport-independent spelling and the one an editor can
write without knowing the reader's window. A document carrying both is
one an editor re-saved, and the box is the authored intent.

### `extent.zoom_range` and the zoom table

The 0.1.0 draft spelled the reader's ceiling `extent.minzoom`/
`extent.maxzoom`, exactly like a Layer's pair while meaning something
different: the extent's `maxzoom` is inclusive, the Layer's exclusive.
Four implementation tracks hit it, and QGIS's own converter was found
subtracting 1 from a `maxzoom` in shipping code. The conventions table
removes the implementation error; it cannot remove the reading error,
which is two fields spelled the same meaning different things. One
differently spelled field can, so the field was renamed. The bug this
table exists for appears at exactly one zoom level.

### Layers bottom to top, stated twice

Two implementations read the `layers` array in opposite directions
before the spec said plainly that render order is as written and
switcher order is its reverse. The redundancy in the spec text is the
fix.

### Closed source union

OWS Context's open "offerings" registry is the anti-pattern: it put a
dispatch table between the document and the first pixel. New source
types arrive by spec revision or official extension, so every reader
knows the complete set its version can meet.

### `local`

Without `local`, exporting a real QGIS project writes a document
holding a fraction of the map the user is looking at, or the client
refuses to save its own work, because in a desktop client most layers
are local files. 0.1.0's editors-MUST-warn rule asked a desktop client
to lie or to lose the layer. The working/published split keeps the
resolvability promise where it matters (publication) without making
save-and-reopen a conformance violation.

### `data_type` is REQUIRED

It was RECOMMENDED in 0.1.0 and every implementation asked for more:
without it a client cannot know whether a style applies, and on
`tilejson` the field selects the decoding path before any byte arrives,
so a wrong value typically draws nothing, silently. The asymmetry is
deliberate: the schema enforces the field's presence, because presence
is something a publisher controls and a validator can check, while the
field's truth is not checkable without the network, which is why the
archive's own header wins at runtime.

### `size`

A 2 GB GeoParquet file and a 2 kB GeoJSON file are the same shape in a
document until fetched, and every client that reads whole files had
invented a ceiling instead (50,000 features in one implementation,
120,000 in another). On alternates it does second duty as the one
machine-readable cost model a client has for preferring a later
delivery.

### Credentials

The rule exists because the leak is real, not hypothetical: UNDP
GeoHub's saved styles embed live Azure SAS tokens in
`pmtiles://…?sv=…&sig=…` today, and kepler.gl maintains a
credential-field denylist precisely because its format never said this.
`auth` is what keeps the rule usable: without it, every commercial
basemap and most real WMTS services are unshareable, and implementers
invent `source.apiKey`, which puts the secret back in the document.
With it, "this map needs a MapTiler key" is a sentence a reader can act
on; a 401 is not.

### Feature identity

RFC 7946 does not require a GeoJSON Feature to have an `id`, and most
published data has none. But a stable per-feature id is what makes
hover and selection work (MapLibre's `feature-state` needs one), what
`["id"]` reads in an expression, and what lets a selection survive a
round-trip through another client.

### Opacity compositing

Whole-layer and per-feature compositing were both measured: a renderer
that composites the layer once shows one translucent shape where two
features overlap; one that folds opacity into per-feature colour shows
two stacked shapes, and the overlap reads darker. Neither is wrong,
which is why the spec reports the difference rather than banning one.
The set of opacity-bearing paint properties cannot be a closed list:
`hillshade` has no `*-opacity` property at all, `color-relief` spells
its own differently, and new layer types arrive with the style spec.

### The label boundary and degraded placement

The `text-field` test in the rendering algorithm matters on real
basemaps: OpenFreeMap Liberty's first `symbol` layer is a road arrow at
index 61, while its first label is at index 88. The heuristic held on
every basemap tried across the implementations, but a one-off
`text-field` on a shield layer would silently push every overlay to the
bottom of the stack, which is why `cng:label-boundary` exists.

The three renderer families that cannot interleave at any level of
care, measured: deck.gl composites its overlays in its own canvas above
the basemap's, so every overlay covers every basemap label
(cng-map-deckgl); a desktop GIS has one layer object per source and one
symbol per layer, so there is no style layer to insert between
(RustGIS); and OpenLayers via `ol-mapbox-style` merges runs of style
layers sharing a source, collapsing OpenFreeMap Liberty's 111 style
layers to 3 OpenLayers layers with run sizes 1/1/109 and the label
boundary buried inside the 109. The "report, don't splice" rule comes
from the last case: splicing at the only available boundary puts
overlays under buildings and casings, which reads as data loss.

The no-basemap carve-out exists because, read literally, "report each
affected layer" fires on every overlay of every basemap-less map, which
trains readers to ignore the report.

### The status vocabulary

The vocabulary is taken from the clients that independently invented
one: cng-map-remix's `packages/map-doc/src/status.ts` uses exactly
these seven terms, and RustGIS reports per-layer loss as a `Report` of
`approximated(layer, reason)` notes, proposing `skipped` /
`approximated` / `ignored` as the three words a spec should define.
(`ignored`, unknown fields with a count, is a property of the document,
not of a layer, and is left to validators.) Where every implementation
ships its own words for "the server said 404" versus "its group gave
the slot away", two maps cannot be compared. `skipped` versus
`approximated` for default portrayal turns on renderer architecture: a
client that decides symbology after construction already has tiles on
screen, and calling that `skipped` would describe something the reader
can plainly see.

### The conformance split

0.1.0 defined conformance in neither direction, and collapsing reader
and writer is what made "MapLibre style JSON, unmodified" read as a
wall: an implementer at a portal, a desktop GIS or a tile renderer
correctly concluded their system could not represent a map document,
and stopped. Split, the same sentence is an invitation to write a
converter. The exporter's "declare what it carried" rule has the same
origin: a field stashed on open and written back byte for byte is
neither dropped nor represented, and the user spent a session looking
at a map whose legend the client never drew. A converter from ArcGIS
Web Map JSON that drops `popupInfo` formatting and says so is
conforming; one that drops it quietly is not, because the next reader
has no way to know the map they are looking at is partial.

## Extension decisions

### Styles

The merge-patch semantics replaced 0.1.0's replace-and-append, which
defeated the thing the patch is for: "change one colour, keep the
publisher's stylesheet and its future updates" is the case every editor
hit, and replacing the whole layer object means the editor must fetch
the publisher's style, inline it entire, and throw away the reference,
which is how a cataloged layer stops tracking its catalog. Ignoring
(not appending) an override whose id the style lacks follows from the
same logic: an override is a statement about something that exists.

"Bind optimistically" exists because both readings of "restrict binding
to `source_layers`" were implemented, one binding everything and one
binding nothing, and the unbound layer is the one that loses the map.
The unstyled-geometry rule ("an outline-only style over polygons MUST
NOT gain a fill") is aimed at single-symbol symbology models that
otherwise helpfully complete the symbol.

The MapLibre-not-Mapbox choice is both technical and legal: Mapbox v3's
`imports`, `fragment`, `lights` and `fog` have no MapLibre equivalent,
and `@mapbox/mapbox-gl-style-spec` is published under the Mapbox Terms
of Service, conditional on an account in good standing, which no
specification can require of its implementers.

The core style profile's lookup-table subset is the measured portable
core: pure functions of a feature's properties and the zoom, which
every renderer family surveyed can evaluate, and which reach Esri's
published capability matrix with zero translation. `["zoom"]` read as a
bare value (outside `interpolate`/`step`) is the one structural loss
measured across the families, because it is a function of the frame
rather than of the feature.

The default portrayal file exists because 0.1.0 said only "clients use
a default portrayal", so two conforming clients rendered the same
style-less layer in different colours, for exactly the documents most
likely to be machine-generated.

### Legends

Authored, not derived, because derivation cannot recover intent: a
`match` expression has categories but no labels. `values` is what makes
a legend clickable, closing the other half of the same gap. The known
direction (derive-plus-overrides) is GeoLibre's design, adopted as the
target for the next revision because stored overrides survive a layer
restyle where a fully authored legend goes stale.

### Popups

`popup.trigger` was removed in favour of two fields (`popup`,
`tooltip`) because its only job was choosing between the two
behaviours, and a field per behaviour replaces a mode switch. The
attributes list is the base and the rich fields live behind the
`popups:` prefix so a consumer without the extension still shows
something true. The standalone framing (a publisher attaches a Popup
Object to a dataset as a hint) is aimed at catalog publishers, Portolan
first.

### Groups

One level does not hold a real layer tree: ArcGIS `GroupLayer`
recurses, and so do QGIS layer trees, QWC2, Masterportal, Tailormap,
GeoLibre and uMap. A `parent` pointer was chosen over a dot-path name
(VC Map's spelling) because a dot-path overloads one string with both
identity and position, so renaming a group rewrites every descendant.
Groups never affect draw order because a group is switcher structure;
making it a render unit would re-open the layer-order question every
format answers differently.

### Projections

Non-3857 documents are the single biggest blocker to the European SDI
cluster. A bare authority code does not clear it: Tailormap ships
EPSG:28992 with WKT, proj4, bounds and unit, and geobox renders six
European CRSs with a different basemap catalogue per projection, which
is what `def` and `extent` answer. The `102100` alias rule exists
because the Esri code appears throughout ArcGIS Web Map JSON and a
converter that passes it through produces a document no other client
resolves. It is an extension, not core, because the web-renderer
ecosystem the core targets is Mercator-native.

### Provenance

GeoNode's model (clone_of/uses), spelled as STAC-style link relations.
Forks drop the thumbnail because a fork's inherited card shows a map
that no longer exists; forks record `derived_from` at fork time because
lineage is cheap to write in that moment and unrecoverable afterwards.

### Alternates

Choice and failover are split because they are different machines:
choice is a pure function of document and capabilities (no byte
fetched), failover unwinds a partly-built layer on a load error, and a
client can honestly implement the first without the second. `purpose`
exists because order alone cannot distinguish "faster", "the only one
this environment reads" and "a cheaper thing that loses the map", so
clients were left scoring by source type, a guess about intent. The
out-of-band discovery text records how `tiles.portolan-sdi.org`'s
lookup shards are actually used, with the write-back rule making
re-verification on edit necessary.

### OGC services

0.1.0 left the WMTS `href` undefined and implementations variously
appended `SERVICE=WMTS&REQUEST=GetCapabilities`, assumed a tile
template, or skipped the type entirely; the GetCapabilities definition
plus the `template` escape hatch is what the desktop clients need (QGIS
builds its WMTS provider from capabilities, and so does OpenLayers's
`optionsFromCapabilities`). The pair moved out of the core because WMTS
is the one source type that breaks "resolvable from the document
alone", and acknowledging an exception in the core's opening promise
cost more than the types were worth there.

### Controls and interaction

`interaction` exists for one field's sake: scroll capture is the bug
every embedder of a map hits, and the author of an embedded map is the
one who knows whether the page scrolls or the map does. Chrome stays a
stub because controls describe the application around the document, and
the road that starts with "a toggle for the scale bar" ends at ArcGIS's
`formSignatureInput`.

### The maplibre vendor extension

There is no `fog` field: MapLibre has no top-level fog object (fog
lives inside `sky`), and naming a field after another renderer's
spelling is how a vendor extension goes wrong. `maplibre:terrain`
inlines a whole `raster-dem` source rather than adding an arm to the
core union because a DEM is not a layer anyone draws. Terrain's
interaction with overlays is renderer-defined because it was measured
both ways: in one renderer, enabling terrain makes every overlay
vanish; in another, overlays draw flat and visibly offset from the
draped basemap.

## Zoom, scale and the 6%

MapLibre's zoom maths assumes a 512 px tile at 96 dpi (≈ 0.2646 mm per
pixel); the OGC standardized rendering pixel is 0.28 mm, which is what
WMS, WMTS, SLD and QGIS's own service code assume. The same zoom
therefore lands about 6% apart in apparent scale between a browser and
a desktop GIS. The spec picks the OGC pixel for conversions and forbids
correcting for the difference because a correction would be invisible,
unverifiable and different per client.

Camera-derived-scale clients get their own latitude rule because a
`cos(latitude)` baked into a layer's bound goes stale as the reader
moves, which is worse than the error it corrects; the `view.center`
evaluation is for clients that convert once.

## In-document sign-offs that did not make it

- An open offerings registry (OWS Context). Rejected; see above.
- "Just use MapLibre styles + metadata" (Protomaps ships bare styles
  today): a style lacks layer identity, titles, groups, a
  basemap/overlay split, legends, per-layer attribution, document
  metadata and provenance, and stuffing those into `metadata` makes an
  unversioned folk spec. The spec instead sits above style JSON and
  uses it unmodified.
- Replace-and-append style overrides (0.1.0). Replaced by the merge
  patch; see Styles above.
- `popup.trigger`, `extent.minzoom`/`maxzoom` (0.1.0 spellings):
  removed, with legacy-alias reading permitted.
## Appendix: the implementations

Eight implementation tracks were built against the spec, deliberately across
renderer families rather than within one. Each kept a friction list, and the
lists were consolidated into spec changes (see
`docs/2026-12-30-consolidation.md` in the spec repo). Live demos for the web
tracks are at <https://cholmes.github.io/cng-map-spec-demos/>.

### cng-map-remix

The flagship web client and editor: a remixable gallery of map documents where
a user can open a map, change it, fork it, and share the result. It is built on
the `@cngeo` widget packages (`@cngeo/spec`, `@cngeo/maplibre`, `@cngeo/stac`)
over MapLibre GL JS, with a framework-free `packages/map-doc` library holding
the spec logic: parse and validate, the rendering algorithm, style merge,
fork and lineage, STAC Item export. It exercises nearly all of the spec,
including thumbnails, alternates with client-side delivery scoring, per-layer
status, both slots, and catalog import.

It was written clean-room, from the spec text alone, with no other
implementation read during the build, so every place two readings diverge is a
spec bug rather than a shared assumption. That method produced twenty-one
findings, and the ones that mattered were exactly where the words were:
relative references inside a referenced stylesheet were unspecified, "all style
layers that can draw the data apply" was not decidable from the document, and
the basemap's sprite had no defined name (its guess, `default`, is now the
rule). It also supplied the closed layer-status vocabulary the spec adopted
verbatim, because a panel that must tell a reader why a layer is absent cannot
invent the reason in the UI.

### cng-map-maplibre plugin

A MapLibre GL JS plugin: `applyMapDocument(map, doc)` over the published
`maplibre-gl` package, extracted from a MapLibre fork
(`cholmes/maplibre-gl-js`, branch `cng-map`) that remains as the exhibit of
native integration; the plugin and the fork carry the same test suite. It
covers the style merge patch, alternates weighed by `purpose`, the label
boundary, exclusive groups, `interaction`, `extent`, the default portrayal, and
the `maplibre:` vendor extension.

Because MapLibre is the style language, it is the track that separates
mechanics from policy: the entire merge contract cost one pure function from
JSON to a `StyleSpecification` and nothing in the renderer. What it could not
do was more informative. Vector tiles with no style were skipped because a
style is built before any tile is fetched, COG render parameters were ignored
because no in-the-wild protocol takes them, and map-level `attribution` had
nowhere to go because MapLibre's attribution control collects from sources.
Three "limitations" that were really spec gaps, each now written down.

### qgis-cng-map

A QGIS plugin in Python that opens a `.map.json` as QGIS project state and
exports a project back out as one, with a per-layer report of everything a
conversion loses. It reads most core source types through QGIS's own providers
(XYZ, WMS, WMTS, COG over `/vsicurl`, GeoJSON, FlatGeobuf, GeoParquet,
PMTiles, `maplibre-style` via `QgsMapBoxGlStyleConverter`), grades alternate
deliveries as native, degraded, or unsupported, and uses the spec-sanctioned
out-of-band tile-service lookup when no delivery reads well.

Its lesson is that the spec spoke a language desktop GIS does not. Every bound
in a document is a WebMercatorQuad zoom; QGIS layers and canvases are scale
denominators, and the only conversion formula in 0.1.0 lived in someone else's
extension profile. The plugin had to derive the bridge, pick a pixel size, and
then accept that a scale range fixed at one latitude cannot honour a zoom bound
exactly once the reader pans north. The spec now states that a non-tiled client
cannot be exact and says what it must do instead, rather than leaving it a
guess.

### cng-map-deckgl

A reader in which MapLibre draws the basemap and nothing else; every overlay
layer is drawn by deck.gl, with the document's MapLibre style JSON translated
into deck.gl layer props. The build is a stress test of one sentence, that
drawing rules are "MapLibre style JSON, unmodified", asked of a renderer with
no expression language, no glyph pipeline, and no sprite atlas. The answer is
mostly, with a measured translation-loss table as the main deliverable, and
every loss surfaced at runtime as a diagnostic in the spec's status
vocabulary.

Two findings changed the spec. The exceptions are not arbitrary: `["zoom"]` is
the structural loss, because every other construct is a pure function of the
feature and that one is a function of the frame, which fed the core style
profile's line between lookup-table expressions and renderer-state operators.
And `slot` is binary per architecture, not best-effort by degree: one canvas or
two, counted in the DOM, with screenshots of the same view either honouring
`below-labels` or covering every basemap label. That measurement is why
degraded placement is a defined, reportable mode rather than a quality scale.

### cng-map-openlayers

An OpenLayers reader: one function, `applyMapDocument(olMap, doc)`, plus
export with a conformance report. The track exists because OpenLayers speaks
WMS, WMTS, XYZ, OGC API Tiles, and COG natively with no tiling proxy, so it
exercises the service diversity a MapLibre client works around; it is also the
only client in the sweep that decodes a COG client-side with no tiling service
in between.

The renderer that speaks every service natively still could not honour the
flagship field. `ol-mapbox-style` merges consecutive runs of style layers that
share a source, so a 111-layer basemap collapses to 3 OL layers with the label
boundary buried inside a run of 109, and demo maps written with `below-labels`
rendered invisible under the basemap. The quieter second lesson: most OL
sources are lazy, so `alternates` failover only works for source types that
eagerly fetch something, and a fallback that succeeds is still worth
reporting. Both fed the degraded-placement and alternates-reporting rules.

### RustGIS reader

A reader inside RustGIS, a Rust/wasm GIS (local branch `cng-map`), exposed as
`project.importCngMap` and rendered headlessly through `rustgis-cli render`.
RustGIS renders MapLibre style JSON without being MapLibre and also has a
symbology model of its own that a document must survive translation into, so
where the two disagree the disagreement is a fact about the spec. Fixtures
covered PMTiles by byte range, a UTM COG reprojected client-side, the
alternates chain, and exclusive groups.

It confirmed that `slot` is unimplementable in a per-layer compositor and that
the degraded-placement rule is sufficient there, and it refuted the prediction
that UTM COGs were out of reach, vindicating the conditional CRS clause. It
also caught the spec saying two different things about `cng:label-boundary` (a
metadata key and a reserved empty layer id; the reserved layer won), got the
alternates text split into choice (MUST) and failover (SHOULD), and produced
the sharpest version of the expression-profile problem: the same stylesheet
rendered losslessly on the tiled form of a dataset and lossily on the file
form, which fixed where the core profile's line had to go.

### GeoLibre fork

A fork of GeoLibre, the mature web GIS behind geolibre.app by the RustGIS
author (branch `feat/cng-map-interop`): a two-way converter between a map
document and a GeoLibre project, packaged as a built-in plugin in
`packages/plugins`. Import walks `alternates` and maps each core source arm
onto the records GeoLibre's renderer gates on; export writes GeoLibre's own
symbology and project sections the core has no field for under a `geolibre:`
vendor prefix, and a project's style survives the round trip verbatim.

This is the first consumer of the exporter conformance language, and building
it showed the reporting requirement has to be a user-facing surface. The
plugin's report panel declares the three fates the spec asks an exporter to
name, dropped, carried, and represented, because a console warning satisfies
neither the consumer rule (surface every degraded layer) nor the exporter rule
(declare what was dropped). It also tested whether a host's existing plugin
API can carry the spec at all; the gaps it found landed as new host API
(partial style merge, a detached project snapshot) rather than as spec text.

### cng-map-studio

The v1 reference client, a compose, style, fork, and share app with no server
behind it, built directly on MapLibre before the `@cngeo` packages existed. It
is superseded by cng-map-remix, but its README holds the first
implementation-feedback list, and several of its findings set the pattern the
later tracks followed.

An editor pulls on different threads than a viewer: a viewer resolves a
document, an editor must produce one. That is where `style` being `href` XOR
`layers` hurt most, since changing one colour on a cataloged layer meant
fetching the publisher's stylesheet, inlining every layer, and throwing away
the reference and its future updates; the merge-patch rule exists because of
this. It also measured the label-boundary heuristic against three real
basemaps (27 layers off on one of them) and proposed the `text-field` test the
spec adopted, and it is the source of the observation that raster portrayal
living in `source` makes a generic style editor impossible.
