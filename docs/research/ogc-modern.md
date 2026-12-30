# Is there a modern OGC "map document / map context" effort? — research notes

Scope: everything after OWS Context (2014, GeoJSON encoding 14-055r2, dead) and
Web Map Context (2005/2008, WMC, dead) in the OGC API family and adjacent OGC
work, as of 2026-12-30. Primary sources only: GitHub (`gh` CLI, authenticated
as `cholmes`), docs.ogc.org, ogc.org, ICA 2023 abstracts.

---

## 1. OGC API - Maps (opengeospatial/ogcapi-maps)

**What it is:** `OGC API - Maps - Part 1: Core`, published Standard 20-058
(https://docs.ogc.org/is/20-058/20-058.html). A `GetMap`-style Web API: you
`GET .../map` (optionally `.../collections/{id}/map` or
`.../styles/{styleId}/map`) and get back a rendered image (PNG/JPEG/TIFF/SVG/
HTML) with query parameters for bbox, scale, CRS, datetime, background color/
transparency, orientation, custom projection. Editors: Joan Masó, Jérôme
Jacovella-St-Louis.

**Status:** Part 1 Core approved as an official OGC Standard (per
ogc.org/announcement/ogc-membership-approves-ogc-api-maps-part-1-core-as-an-official-ogc-standard/).
Repo still active (`pushed_at` 2026-11-06, per `gh api repos/opengeospatial/ogcapi-maps`).

**Map-document concept:** None. I searched the repo's issues for "context",
"background", "composition", "layer" — nothing describes a storable,
multi-source composed map. The closest things:
- Issue #13 "Metadata about the 'layers' needs a place" (closed) and #26
  "'map' vs 'layer'" (closed) — both about whether a single `/map` resource
  needs per-sub-layer metadata, not about a portable multi-layer document.
- Conformance class 4, "Collections Selection" (`collections=` query param,
  https://docs.ogc.org/is/20-058//20-058.html#rc_collections-selection) lets
  a client pick *which server-side collections* appear in one rendered image
  — this is the single feature closest to "layer composition," but it's a
  request parameter against collections the server already knows about, not
  a document a client can save, fork, or hand to another server. There is no
  stored resource that lists sources + styles + a view and that a different
  OGC API server could open.
- The README explicitly frames the whole standard as serving images: "OGC
  API - Maps defines a standardized way to request a map... to control e.g.,
  the dimensions, background, portions of the dataset to be included..."

**Verdict for cng-map: cite (as the thing cng-map is NOT), ignore for design.**
It answers "render me this data as an image," cng-map answers "open this
composed, stylable, re-shareable map." They're complementary, not
competing — cng-map's `basemap`/`layers` could theoretically point at an
OGC API - Maps `.../map` endpoint as an `xyz`-ish raster source, but that's
the full extent of the overlap.

---

## 2. OGC API - Styles (opengeospatial/ogcapi-styles)

**What it is:** "A Web API that enables map servers, clients as well as
visual style editors, to manage and fetch styles" — CRUD over `/styles`,
`/styles/{styleId}`, `/styles/{styleId}/metadata`, with a mix of supported
style encodings (SLD, Mapbox/MapLibre style JSON is explicitly discussed as
a candidate media type, see open issue #57 "Media type for MapLibre
styles": https://github.com/opengeospatial/ogcapi-styles/issues/57).

**Status:** Draft/candidate standard, not yet an approved OGC Standard (the
2023 ICA abstract below calls it "a candidate standard"). Repo active
(`pushed_at` 2026-12-15, 7 open issues as of the `gh api` check).

**Map-composition concept:** None — a "style" resource here is styling rules
for *one* collection/dataset, fetched by `{datasetRoot}/styles/{styleId}` or
`{datasetRoot}/collections/{collectionId}/styles/{styleId}`, consumed by
OGC API - Maps' "Styled Map" conformance class. No notion of a style
referencing *multiple* datasets, no ordered layer list, no view/camera.
Issue #43 "Anonymous Styles to address custom client styles Maps use
cases" (https://github.com/opengeospatial/ogcapi-styles/issues/43, open)
is the nearest thing to "a client submits something ephemeral and gets a
map back" (reviving a WMS SLD-POST-style workflow) — but the discussion
between Clemens Portele and Jérôme St-Louis never gets past "this is really
an authentication/private-resource question, maybe it belongs in a future
OGC API - Common - Security SWG" (quoting St-Louis, 2024-11-04: "I think we
should discuss / make sure that there's a path forward... before we close
(or better yet, **transfer**) this issue"). It stayed open, unresolved, no
map-context content.
- Relationship to the old Styles & Symbology work: OGC API - Styles is the
  *API* (how you deploy/fetch a style resource); SymCore 2.0 below is the
  *content* of that resource (what the style document itself says). They're
  explicitly designed to compose (SymCore README names ogcapi-styles as a
  consumer).

**Verdict: cite only** for the MapLibre-style-as-a-media-type precedent
(issue #57) — relevant to cng-map's choice to embed MapLibre style JSON
directly — but no map-document concept to borrow.

---

## 3. OGC SymCore 2.0 / Cartographic Symbology (opengeospatial/cartographic-symbology)

**What it is:** `OGC Styles and Symbology Model and Encodings — Part 1: Core`
("SymCore" 2.0), draft candidate standard, doc 18-067r4
(https://docs.ogc.org/DRAFTS/18-067r4.html). Defines a conceptual/logical
model (Selectors, Symbolizers, Expressions) for vector + coverage styling,
with two encodings: **CartoSym-JSON** (extends CQL2-JSON) and **CartoSym-CSS**
(a CSS-like hand-editable syntax, inspired by GeoCSS/CartoCSS/MapCSS). It's
explicitly pitched as successor to Filter Encoding + SE 1.1 + SLD 1.1, and
"an evolution of... SymCore 1.0" (per the 2023 ICA abstract, authors
Jacovella-St-Louis, Bocher, Ertz, Collombin —
https://ica-abs.copernicus.org/articles/6/103/2023/ica-abs-6-103-2023.pdf).

**Status: the most active thing found in this whole search.** `gh api
repos/opengeospatial/cartographic-symbology` shows **106 open issues**,
`pushed_at` **2026-12-13** (two weeks before this research). There's a small
ecosystem of independent implementers actively building against the draft
right now (all found via `gh search repos`, updated within the last ~6
weeks as of this writing): `ecere/libCartoSym` (FOSS lib implementing
CartoSym + CQL2 + Simple Features), `maxcollombin/pycartosym` (transcoder
between CartoSym-CSS, CS-JSON, SLD/SE, **and MapLibre Style as an
interoperability target** — directly adjacent to cng-map's own style
choice), `maxcollombin/cartosym-qgis` (CartoSym→QGIS QML writer/renderer),
`henrik716/cartosym-draft-check` (conformance-checking renders against the
draft).

**Map-document concept: confirmed none.** The README is explicit about
scope — Part 1 Core/Vector Styling/Coverage Styling/Labeling, with Parts 2–4
planned for shapes, geometry relations, and coverage extensions. Nowhere is
there a "Map" or ordered-layer-list container; a CartoSym document is a
**list of styling rules for one layer**, consumed by a renderer (explicitly
named consumers: OGC API - Maps, OGC API - Tiles, OGC API - Styles, visual
style editors, style transcoders). It is a peer to MapLibre style *layers*,
not to a MapLibre style *document* (which itself bundles sources + layers +
sprite + glyphs) — let alone to a cng-map Map document (basemap + overlay
layers + view + legend + provenance).

**Verdict: cite, maybe watch — do not adopt.** This is real, current,
heavily-engineered prior art for *styling encodings*, and it's being built
against today by multiple independent FOSS authors, including one
(`pycartosym`) explicitly bridging to MapLibre style. Worth a sentence in
cng-map's design doc acknowledging it as the "OGC-native" competitor/peer
to "use MapLibre style JSON directly" — cng-map's bet is that MapLibre
style's existing massive install base beats SymCore's cleaner abstract
model for a `0.1` spec, but this is the thing to revisit if SymCore 2.0
reaches Implementation Standard and gets wide renderer support. It has
**no bearing on the map-document/map-context question** — it doesn't
compete with cng-map's actual scope (composed, multi-source, shareable
maps), only with its choice of *style* encoding for one source.

---

## 4. OGC Portrayal DWG

**What it is:** A Domain Working Group (discussion forum, not a
standards-producing SWG) chaired by Iain Burnell (DSTL) and Keith Ryden
(Esri). Per its own charter page (ogc.org/?p=10301, fetched directly): it
"seeks to address the gap in the OGC standards baseline with regards to
portrayal," covering "the presentation of information to humans, such as
through a map," including symbol design, text label rules, zoom-level
visibility, tiled feature data, 3D tiles, metadata models, and portrayal
resource registries. **It does not itself write standards** — it feeds
direction to SWGs like Cartographic Symbology.

**GitHub footprint:** `opengeospatial/portrayal-dwg-ogc-org` is essentially
empty — just a stock README with git-init boilerplate ("publish to
https://portrayal.dwg.ogc.org"), last pushed 2024-10-02. No discussion
content lives in GitHub; it's run through OGC portal meetings/mailing list.

**The "Cartographic Context" technical paper:** Real, but not what it
sounds like. Per web search (ica-abs 6/39/2023,
https://ica-abs.copernicus.org/articles/6/39/2023/ica-abs-6-39-2023.pdf,
and the Spatial Source writeup
https://www.spatialsource.com.au/?p=41105), this is an ICA/Portrayal-DWG
collaboration (ICA members presented to the DWG in 2022–2023) to write "a
high-level synthesis of relevant cartographic research and design
recommendations for software developers" about *why map design varies by
use context* (a wall display vs. a phone in daylight) — a **design-guidance
discussion paper for cartographers**, not a machine-readable "map context"
document format. No relation to WMC/OWS Context's storable-composition
sense of "context." I could not independently verify this paper reached
final publication as an OGC Discussion Paper (no `docs.ogc.org/dp/` hit
found); flagging as **unverified** whether/when it published.

**Verdict: ignore** for map-document purposes — it's governance/vision, not
a spec, and its one "context" artifact is cartographic-design guidance, a
false-cognate hit on the word "context."

---

## 5. OGC Testbeds / Innovation Program

I looked specifically for a Testbed successor to OWS Context (searched for
"map context," "GeoDataClasses," and the Testbed-13 MapML ER's comparison
work) and for the "Common Object Container" idea referenced in GeoPackage
discussions. Two genuine, verifiable finds, both dead:

**a) Common Object Container (COMC) SWG proposal, 2016–2017.**
`opengeospatial/ideas#32` ("Proof of concept for a Common Object Container,"
https://github.com/opengeospatial/ideas/issues/32, opened 2017-09-12, **zero
comments, still open 9 years later**) describes exactly an OWS-Context-plus:
> "The group COMC is starting to develop a container that is able to take a
> OWS context document linking to several data files... and compress them
> with the OWS context file together in a lossless compression format...
> similar to geopackage BUT not limited to SQLite lossy transformation."
A contemporaneous OGC public-comment call for a "Common Object Model
Container Standards Working Group" charter exists (geoconnexion.com,
aeccafe.com writeups, 2016-era), built explicitly "using the OGC OWS
Context standard" plus OGC CIS (Coverage Implementation Schema) data
stores. **No SWG repo, no GitHub org presence, no further activity found
anywhere** — it never got past the charter-proposal stage. Treat as dead,
same vintage and same fate as OWS Context itself.

**b) GeoPackage "context"/portrayal extension attempts, 2016–2017.**
`opengeospatial/geopackage#270` ("is there a convention to store
(ows_)context in geopackage?", https://github.com/opengeospatial/geopackage/issues/270,
closed) is a long, substantive thread (pvgenuchten, pepijnve, jyutzler,
pka, mhogeweg) trying to define exactly a GeoPackage-embedded map-context —
layer order, opacity, default style, bundled into one file for round-
tripping QGIS/ArcGIS "projects." Concrete proposals discussed: (1) a
`gpkg.gpkgx#table=` style MIME fragment-identifier scheme, (2) an
`ows_context` extension to GeoPackage, (3) a bare `contexts` table holding
JSON/ATOM blobs. Quote from jyutzler mid-thread: *"Of those four things
[data/metadata/style/context], all we have standardized is the data and
the metadata."* The thread ends inconclusively (last substantive comment
2017-07-01, "We are trying to re-awaken this effort. Stay tuned!" — nothing
followed). This independently **corroborates** what you'd already
established: the GeoPackage context-extension line of work died specifically
because style/context encoding was never resolved — same root cause as OWS
Context's own stagnation.

**c) OWS Context SWG repo itself**, `opengeospatial/owscontext` — checked
directly: real commit history stops **2017-06-23** (`pushed_at` in the API
says 2021, but that's a non-code event; `gh api .../commits` shows nothing
past mid-2017). 6 of 7 issues still open, oldest from 2015, none touched
since 2022 at the latest. Confirms: dead, not maintained, exactly as you'd
already concluded.

**Verdict: cite as corroborating prior-art failure analysis, nothing to
adopt.** No live Testbed engineering report on "map context" or
"GeoDataClasses" turned up in two separate targeted searches of docs.ogc.org
— I could not find such a report and did not find anyone referencing one by
that name in testbed indexes (19, 17–20 generally). I'm treating "a Testbed
successor to OWS Context" as **not found / likely does not exist**, rather
than confirming its absence exhaustively — flagging as a gap in this
research (OGC's testbed ER index is large and not fully GitHub-searchable;
a manual docs.ogc.org/per/ crawl might still turn something up, but nothing
in two rounds of targeted search did).

---

## 6. MapML (Maps4HTML / W3C Maps for HTML Community Group)

**What it is:** `Map Markup Language`, "hypertext for Web maps, like HTML is
hypertext for Web pages" — a `<mapml-viewer>`/`<map-layer>` custom-element
suite, developed by the **W3C Maps for HTML Community Group**
(https://www.w3.org/community/maps4html/), *not* an OGC body. Extremely
active: `Maps4HTML/MapML.js` and `Maps4HTML/MapML-Specification` both show
`pushed_at` **2026-12-30** (today), with a maintained e2e test suite
(`prushforth/mapml-test`, pushed 2026-12-09).

**OGC relationship, historical:** There *was* a real OGC track item. OGC
Testbed-13 (2017) produced an Engineering Report on MapML (doc 17-019,
authored by Joan Masó) that explicitly compared/aligned MapML against
**OWS Context, WMS, and WMTS** — per search results the ER has dedicated
sections "OWS Context," "WMS to serve MapML," "WMTS to serve MapML." This
is the one place I found a direct documented OGC engagement with
"MapML vs. map-context formats." A follow-up `opengeospatial/ideas#36`
("Align MapML with other OGC standards," 2017, closed) proposed turning the
ER's recommendations into concrete GitHub issues against the MapML repo;
Peter Rushforth (MapML lead) replied inviting that, but I found no evidence
that alignment work ever happened as a standing OGC activity — MapML's
development has continued entirely inside the W3C CG since.

**Map-composition concept in MapML itself:** Yes, but HTML-flavored, not
JSON. A MapML document literally *is* a declarative composed map: an
`<mapml-viewer>` with nested `<map-layer>` elements, each pointing at a
tile/feature source, with the browser/viewer doing z-ordering, opacity,
visibility toggles, etc. — conceptually close to cng-map's `layers` array,
but expressed as markup for embedding in a web page rather than a
standalone, machine-exchangeable JSON document meant to be forked/cataloged.
No styling-rule system comparable to MapLibre style or SymCore; styling is
closer to "pick a layer type and the viewer draws it its own way," plus CSS
on the custom elements.

**Verdict: cite as a design-adjacent but differently-scoped prior art.**
MapML proves the "declarative layer list + viewer" pattern has an active,
shipping, standards-track implementation today — just not inside OGC, and
not as a portable document format (it's markup meant to live inside an
HTML page, with no independent `.mapml` file-sharing/forking/cataloging
story analogous to cng-map's STAC-sibling-catalog design). Worth a short
mention in cng-map's prior-art section as "the closest living thing to a
browser-native OWS-Context successor, from W3C not OGC, markup not JSON,
no map-as-portable-artifact story."

---

## 7. Other candidates checked

- **OGC API - Records**: a metadata/catalog API (browse/search records in a
  catalog, links from records to the resources they describe). Confirmed
  via its own overview page (https://ogcapi.ogc.org/records/overview.html)
  this is pure discovery/metadata — no map-composition or layer-list
  concept, no "service description" convention resembling a map context.
  **Ignore** — no overlap.
- **GeoPackage "portrayal" extension**: covered under Testbeds above
  (§5b) — the `ows_context`-in-GeoPackage thread *is* the GeoPackage
  portrayal-extension attempt; it's the same dead thread, not a separate
  effort.
- **3D/Scene (OGC 3D Tiles styling)**: explicitly out of scope per your
  framing (no 2D analogue found that would change the verdict above); not
  pursued further.

---

## 8. Jérôme St-Louis (Jacovella-St-Louis) positions

He's CTO of Ecere Corporation, co-editor of OGC API - Tiles, OGC API - Maps,
and active commenter across OGC API - Styles (bio confirmed via
`gh api users/jerstlouis`: "CTO @Ecere. eC Language Designer, Ecere SDK
founder, GNOSIS Geospatial Visualization Software Chief Architect"). His
visible public positions on anything "map-context"-shaped, found via GitHub
search and the ICA abstracts:

- He is **building the building blocks**, not a composed-map container: his
  co-authored standards (Tiles → Maps → Styles) are each single-purpose
  (tile scheme / render-one-image / fetch-one-style), explicitly meant to
  "combine... to implement additional capabilities" (2023 ICA abstract,
  Hobona/Simmons/Masó/Jacovella-St-Louis, quoted above) rather than one
  spec owning composition.
- In the ogcapi-styles #43 thread (2024-11-04) he's the one pushing for
  *some* mechanism for client-submitted/ephemeral style+map state (the WMS
  POST-a-style-get-a-map workflow), but frames it as an auth/private-
  resource problem for a hypothetical future "OGC API - Common - Security
  SWG," explicitly **not** as a map-context document format. No proposal
  from him for a stored, forkable, multi-source map document was found
  anywhere in this search.
- I found **no issue, PR, comment, or publication** by him proposing or
  endorsing an OWS-Context successor, a "WMC v2," or any composed-map
  document format. Flagging this as a negative result from a targeted but
  not exhaustive search (his GitHub activity spans dozens of OGC repos;
  I searched `issues`/`prs` mentioning "map context" org-wide and got zero
  hits, and checked his profile + the two ICA abstracts he co-authored).

---

## Summary (one page)

**Is there a modern (post-OWS-Context) OGC attempt at a map-document /
map-context concept? No.** Nothing found — across OGC API - Maps, OGC API -
Styles, SymCore 2.0/CartoSym, the Portrayal DWG, Testbed/Innovation Program
work, or OGC API - Records — defines a storable, machine-exchangeable
document that composes multiple data sources + styling + a view into one
shareable artifact, which is what WMC and OWS Context were for and what
cng-map is for. The OGC API family's working theory of modularity is the
opposite of a "map document": each standard owns one thin slice (render an
image; fetch/manage one style; define one symbology model) and composition
happens at *request time* via URL/parameter combination against live
servers, not as a persisted, portable object. The two places that word
"context" still surfaces in OGC repos — the COMC container proposal and the
GeoPackage `ows_context` extension thread — are not new work, they're the
*same* 2016–2017 OWS-Context-era effort, both abandoned for the identical
reason you already identified: nobody resolved the style/encoding problem.
The one living, active, "declarative composed map" artifact anywhere in
this search is **MapML**, and it's W3C, not OGC, markup not JSON, and
page-embedded not catalog-shareable.

**What cng-map's design doc should say about OGC:** The existing framing —
"WMC and OWS Context aimed at this; both are unmaintained, OWS Context's
GeoPackage extension died for lacking style encoding" — is accurate and can
be stated with more confidence after this search, plus one addition: *no
successor to that effort has appeared anywhere in the OGC API family either*
(not Maps, not Styles, not SymCore, not a Testbed ER) — the gap is still
open in 2026, nine-plus years after OWS Context went quiet. Two things
worth a sentence each, not adoption:
1. **SymCore 2.0 / CartoSym** is real, current, and has independent
   implementers today, including one bridging to MapLibre style
   (`pycartosym`). It is cng-map's nearest OGC-native alternative for
   *styling* specifically (not for composition) — worth one line
   acknowledging it as the road not taken for the style layer, revisitable
   if it reaches Implementation Standard with broad renderer support.
2. **MapML** is worth a one-line mention as the closest living thing to an
   "OWS-Context-successor feeling" artifact, explicitly noting it's a
   different standards body, a different artifact shape (markup vs. JSON),
   and a different sharing model (page-embedded vs. catalogable/forkable) —
   so a reader doesn't wonder why cng-map didn't just use it.

**Flagged as unverified / not fully resolved:**
- Whether the Portrayal-DWG "Cartographic Context" paper (ICA collaboration,
  ideas shared 2022–2023) ever published as a final OGC Discussion Paper —
  not found at docs.ogc.org/dp/, and in any case it's cartographic-design
  guidance, not a document-format spec.
- Whether any OGC Testbed (17–20) produced an engineering report literally
  framed as "map context" or "GeoDataClasses" successor work — not found in
  two rounds of targeted search; OGC's testbed ER corpus is large and only
  partly indexed outside docs.ogc.org, so absence here is suggestive, not
  conclusive.
- Current precise approval status of OGC API - Styles (draft/candidate as
  of the 2023 ICA abstract and the repo's open issues; I did not find a
  2024/2025 OGC-membership approval announcement for it, unlike Maps Part 1
  which is confirmed approved).

No repo was edited; this is a read-only research pass.
