# STAC Maps Extension ↔ Cloud-Native Map: a reconciliation proposal

*2026-12-30. Written by Chris Holmes against stac-extensions/maps issues
#8, #9, #11 and PR #10, and against cng-map-spec v0.1.0. This is input for
the extension's maintainers, not a demand — I own neither repo's roadmap.*

## Where this leaves the debate

Issues #8 and #11 argued the real question: should a map be defined only
inside STAC, or does a standalone document have a place? Emmanuel Mathot
conceded the standalone case in #8 — "if we get a real case for maps that
do not belong to one STAC object... the same object can become a
standalone document, with URLs in place of keys" — but deferred designing
it until a concrete cross-catalog use case existed. I think the maps
catalog / map-creator pattern (a "maps tree" beside a data
catalog, where people compose, fork, and save map documents independent
of any one STAC object) is that use case, and cng-map-spec is what it
looks like built out: **one object model, two reference modes.**

- **Inline mode** is exactly today's extension: a Layer's source is an
  `asset`/`link`/`render` key resolved against the containing document.
  Nothing about this needs to change — the whole point of keys over URLs
  (surviving copies, moves, and re-signed hrefs) is a real win and
  cng-map adopts it unchanged for this mode.
- **Standalone mode** is the same Map/Layer/Style objects with `source`
  given as a direct, resolvable URL instead, for the cases a STAC-embedded
  map structurally cannot serve: a map that isn't any one STAC object's
  default view, a maps tree with its own search/browse/fork lifecycle, a
  map spanning more than one catalog.

This proposal is the field-by-field version of that claim: where the
extension's shape survives untouched, where it needs a rename, and where
a real conversion (not just a rename) is required.

One structural note up front: cng-map-spec is now a **small core plus
official extensions**, on the STAC model — styling, legends, popups,
groups, projections, provenance, alternate deliveries and OGC services
are each their own extension document, and the core is only the map
itself (layers, sources, order, camera, loss reporting). So "reconcile
with cng-map" means reconciling with that core, which is a much smaller
surface than this proposal's first draft faced, and each extension can
be taken or left independently — the same scope discipline the
extension's own maintainers have argued for.

## Field mapping: Map Object

| Extension field | cng-map equivalent | Notes |
| --- | --- | --- |
| `maps` (dict of named maps) | — | The inline profile keeps a `maps` dict for the multi-map-per-document case; a standalone document is always exactly one map, so there's no dict to convert from/to except per-entry. |
| `title` | `title` | Same. |
| `description` | `description` | Same. |
| `roles` (`default`) | *reserved* | cng-map's README explicitly reserves `roles` for the extension's own meaning and defines nothing under that name in v0.1. |
| `proj:code` | `projection` (cng-map's projections extension) | Rename; cng-map takes a bare authority-code string (`"EPSG:3857"`) rather than going through the projection extension's field trio, and keeps the whole field in its own projections extension (the core is Web Mercator). |
| `proj:wkt2` / `proj:projjson` | — (no equivalent) | **Lossy.** A document whose projection is only expressible as WKT2/PROJJSON has nothing to convert to in cng-map v0.1; it's dropped. This is real, not an oversight — flagged in both docs. |
| `bbox` | `extent.bbox` (closest) | Not a full equivalent: the extension's `bbox` is the *only* spatial field on the Map Object, while cng-map splits `view` (opening camera: center/zoom/bearing/pitch) from `extent` (navigation bounds: bbox/minzoom/maxzoom). Converting inline → standalone with no `view` falls back to cng-map's default (fit `extent.bbox`), so nothing breaks, but `center`/`zoom`/`bearing`/`pitch` have no source to come from going the other direction. |
| `dimensions` | *reserved* | Same treatment as `roles` — reserved, not defined, pending real alignment. |
| `layers` | `layers` (+ optional `basemap`) | Same array, bottom-to-top. cng-map additionally lets the bottom layer be pulled into a dedicated `basemap` slot; the extension has no basemap concept (a basemap is just the bottom `link` layer). See "Known gaps" below — promoting the bottom layer on conversion is explicitly a heuristic, not a rule, in cng-map today. |

## Field mapping: Layer Object

| Extension field | cng-map equivalent | Notes |
| --- | --- | --- |
| `asset` / `link` / `render` | `source` (inline mode: the same 3-key union) | This *is* the inline reference mode. No change — see "The Layer Object" section below for why this should become the formal definition rather than a parallel one. |
| `style` (Style Reference Object: `link`/`asset` + `type`) | `style` (`href` / `layers`) | `style.href` is the direct-URL equivalent of a resolved style asset/link. cng-map additionally allows **inline `style.layers`** that *patch* a referenced stylesheet layer-by-layer (match by style-layer `id`) — the extension's Style Reference Object has no inline form today, only a pointer. |
| `title` | `title` | Same. |
| `opacity` | `opacity` | Same semantics (multiplies `*-opacity` paint properties). |
| `visible` | `visible` | Same. |
| `min_resolution` / `max_resolution` | `maxzoom` / `minzoom` | **Conversion, not rename** — see formula below. Note the pairing is flipped: resolution shrinks as zoom grows, so the extension's *finest* bound (`min_resolution`) maps to cng-map's *upper* zoom bound (`maxzoom`), and its *coarsest* bound (`max_resolution`) maps to the *lower* zoom bound (`minzoom`). |
| — | `id` (**REQUIRED** in cng-map) | The extension has no per-layer id — layers are positional. cng-map requires one (used for style-layer namespacing, `group`, and `popup` wiring). This is a real gap for inline-mode conversion; see Open Questions. |
| — | `attribution`, `bbox`, `slot` (core); `provenance`, `group`, `popup`, `legend` (official extensions) | Net-new in cng-map; the extension has none of these today. Only the first three live in cng-map's core — the rest are each a separate cng-map extension, so pulling one in by reference doesn't drag the others along. See "What stays extension-only" below. |

### Resolution ↔ zoom, both directions

cng-map's README already gives the forward formula:

```
resolution = 156543.03392 × cos(latitude) / 2^zoom
```

evaluated at the latitude of `view.center` (standalone) or the center of
the entity's `bbox` (inline), matching the extension's own resolution
definition exactly (same constant, same "evaluate at the center"
convention — this is not a coincidence; I checked the extension's
"Resolution ranges" section against the formula before writing this).
Inverting it:

```
zoom = log2(156543.03392 × cos(latitude) / resolution)
```

So the full, correctly-paired conversion is:

- `max_resolution` (extension, coarsest/exclusive upper bound) →
  `minzoom` (cng-map, inclusive lower bound) =
  `log2(156543.03392 × cos(lat) / max_resolution)`
- `min_resolution` (extension, finest/inclusive lower bound) →
  `maxzoom` (cng-map, exclusive upper bound) =
  `log2(156543.03392 × cos(lat) / min_resolution)`
- `minzoom` → `max_resolution` = `156543.03392 × cos(lat) / 2^minzoom`
- `maxzoom` → `min_resolution` = `156543.03392 × cos(lat) / 2^maxzoom`

One honest wrinkle: the extension's range is `min_resolution <= resolution
< max_resolution` (min inclusive, max exclusive). Because resolution is a
*decreasing* function of zoom, flipping that inequality through the
formula swaps which end is inclusive — the boundary that was inclusive on
the resolution side becomes exclusive on the zoom side, by convention
not by any real-world distinction (zoom is continuous; the boundary is a
single real number either way, so this is immaterial in practice, but
neither spec currently writes the pairing down explicitly, and it should
be — I'd fix this in cng-map-spec's own README regardless of what the
extension does).

## The Layer Object should become *the* cng-map Layer Object

Rather than the extension maintaining its own Layer Object definition in
parallel with cng-map's, I'd propose the extension define its Layer
Object as: *the cng-map Layer Object, with `source` narrowed to the
inline 3-key union (`asset`/`link`/`render`) in place of a direct URL.*
Concretely, that means:

- The extension's Layer Object gains `id`, `attribution`, `bbox`,
  `provenance`, `slot`, `group`, `popup`, `legend` **for free**, by
  cross-reference rather than re-specification — these answer the
  extension's own open issues #3 (groups), #5 (legends), #12 (popups)
  without the extension inventing its own shapes for them.
- The style-layer merge algorithm (namespaced ids, source substitution,
  glyph precedence across layers, sprite namespacing) is currently
  unspecified for the extension once more than one layer has a style —
  cng-map's "Merge rules" section already covers it and could be adopted
  by reference the same way PR #10's four-key rule already is (see next
  paragraph), rather than each spec working it out independently.
- **PR #10 and cng-map already agree, independently.** cng-map's Style
  Object section states: "From a referenced style document, only
  `layers`, `sprite`, `glyphs` and `font-faces` apply... same rule
  stac-extensions/maps PR #10 adopted." I wrote that line before re-
  reading PR #10's diff closely for this proposal, and the match is
  exact — same four fields, same list of ignored map-level properties
  (`center`, `zoom`, `projection`, `terrain`, `sky`, `light`). If PR #10
  merges, this part of the two specs needs no conversion rule at all.

What this *doesn't* mean: pulling `groups`/`legend`/`popup`/`slot`/
`alternates`/`thumbnail` into the extension's schema today. cng-map
itself now keeps groups, legends, popups and alternates out of its own
core, as official extensions, so the hold-off is structural on both
sides. See the next section for why.

## A pointer from the inline map to its standalone equivalent

The deliverable case this proposal exists for: a STAC Item/Collection
that embeds a map inline, but where the same map (or something
functionally equivalent) also exists, or could be generated, as a
standalone `.map.json` — useful for sharing a link that opens a real map
viewer instead of a STAC browser, for a maps-tree crawler, or for a map
creator that lets someone fork the Item's default view into something
that's no longer tied to that Item.

I'd propose a field on the Map Object, named **`document`**, holding the
href of the equivalent standalone document:

```json
"maps": {
  "overview": {
    "title": "True color with field boundaries",
    "document": "https://maps.example.com/overview.map.json",
    "layers": [ ... ]
  }
}
```

Why `document` and not something prefixed like `maps:document`: the
extension's own convention is "Field Name Prefix: none" precisely
because its fields already live inside the namespaced `maps` object —
nothing nested under `maps.<key>` needs its own prefix, any more than
`render`'s `rescale` or `colormap_name` do. A link relation is the other
reasonable shape (`rel: "map"` or `rel: "maps:document"` on the
containing document's `links`), and is required anyway for Catalogs,
which (per Matthias Mohr in #8) have no `assets` — so a link-relation
convention might end up doing double duty for Items/Collections too,
rather than having both an asset role and a Map Object field mean the
same thing. I lean toward the Map Object field because it's addressable
per named map (a Collection with several named maps may have a
standalone equivalent for only one of them), but I'd want maintainer
input before calling this settled — see Open Questions.

## What stays extension-only

These have no cng-map equivalent and shouldn't get one just to close the
gap — they're genuinely about *this* STAC object's own content, which is
the whole reason the extension exists:

- `dimensions` and its wiring to `cube:dimensions` names, and to WMS
  `TIME`/`ELEVATION`/`DIM_<name>` and WMTS dimension identifiers.
- `proj:wkt2` / `proj:projjson` for CRSes with no authority code.
- The `maps` dict itself and `roles: default` — picking among several
  named maps on one document has no standalone counterpart; a standalone
  document is just one map.
- `render` as a source type resolved directly against the STAC render
  extension's own keys — this is the "default visualization travels with
  the result" case Emmanuel Mathot described (openEO, TiTiler, eoAPI),
  and it's inherently about *this* document's own renders.
- Everything in the Web Map Links / Link Templates extensions that the
  maps extension leans on for `link` resolution.

## Migration notes for the existing examples

Both existing examples (`examples/item.json`, `examples/collection.json`)
convert cleanly, with two real friction points worth naming:

1. **No layer has an `id` today.** Minting one on conversion is
   mechanical (fall back to the `asset`/`link`/`render` key, or to
   position) but it's a decision the extension doesn't currently need to
   make and would have to, to round-trip through cng-map.
2. **The `vegetation` map in `item.json` has real resolution bounds** —
   worth converting as a concrete check of the formula above, using the
   Item's `bbox` center latitude (`[9, 47.7, 10.5, 48.7]` → center lat
   ≈ 48.2°, cos(48.2°) ≈ 0.6667, so the constant term
   `156543.03392 × 0.6667 ≈ 104,367`):
   - `render: "ndvi"` has `max_resolution: 1000` → `minzoom ≈
     log2(104367 / 1000) = log2(104.37) ≈ 6.71`.
   - `render: "scene-classification"` has `min_resolution: 20` →
     `maxzoom ≈ log2(104367 / 20) = log2(5218.4) ≈ 12.35`.

   These are illustrative, not exact-to-the-decimal (the formula is
   latitude-sensitive and real conversions should use the actual view or
   extent center), but they show the conversion is mechanical once a
   latitude is picked.

## Open questions, honestly

- The resolution↔zoom boundary-inclusivity flip (above) isn't written
  down precisely in either spec today; it should be, in both.
- Per-layer `id`: does the inline profile mint it from the `asset`/
  `link`/`render` key, require it explicitly, or use array position?
  This affects style-layer namespacing and any future `group`/`popup`
  wiring in the extension.
- Where should the inline→standalone pointer live — a Map Object field
  (`document`), a link relation, or both, given Catalogs have no assets
  and the Map Object field can't apply there either (Catalogs also have
  no `maps` dict context the way I've drafted it — needs checking)?
- Should `groups`/`legend`/`popup`/`slot`/`alternates`/`thumbnail` be
  pulled into the extension now, or left purely as "see cng-map-spec" for
  as long as there's no concrete STAC-embedded demand? I lean toward the
  latter — Emmanuel Mathot's own scope-discipline point about render 3.0
  removing fields that crept in applies here too — but it's the
  maintainers' call for their own extension.
- Is round-tripping `proj:wkt2`/`proj:projjson` worth adding to cng-map
  for the (rare but real) custom-CRS case, or is EPSG-code-only an
  acceptable v0.1 limitation?
- Should cng-map adopt the extension's explicit interim media-type
  convention from PR #10 (`application/vnd.mapbox.style+json` read as
  MapLibre until a dedicated media type exists) instead of silently
  assuming MapLibre with no media type named at all? I think yes, and
  I'd fix this in cng-map-spec regardless of what happens here.
- Is promoting the bottom inline layer to a standalone `basemap` slot
  worth making a rule instead of a hedge ("a heuristic, not a rule") —
  and if so, on what signal (a `maplibre-style`/`xyz` link with no
  `style`, or just "always the bottom layer")?
