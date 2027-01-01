# Behavioral conformance suite

Small map documents paired with the observable outcome a conforming client
must produce. The [JSON Schema](../json-schema/schema.json) and the
[validator](../validator/) check whether a *document* is well formed; this
suite checks whether a *client* reads one correctly.

It exists because five independent implementations of this spec shipped
green test suites and still shared four bugs — `view.bbox` precedence,
style binding done as 0.1.0's revoked replace-and-append instead of an
RFC 7396 merge patch, a default portrayal that did not match
[examples/default-portrayal.style.json](../examples/default-portrayal.style.json),
and `cng:label-boundary` ignored. Every one of them is a behaviour no
schema can see, and every one is a case below.

## Layout

```
conformance/
  index.json              every case, in order
  cases/<case-id>/
    document.map.json     the fixture document
    expected.json         the observable outcome
    assets/*.json         fixture-local referenced documents, where a case has them
```

Fixtures are self-contained. Data is inline, and **nothing is fetched over
the network**. Where a case is inherently about a URL — which delivery is
chosen, how a relative reference resolves — it uses `example.com` URLs that
are never requested: those are *choice* and *resolution* cases, decided as
pure functions of the document, not *load* cases. Where a case needs a
referenced document (a stylesheet, a TileJSON), it lives in the case's own
`assets/` directory behind a relative `href`, which makes relative
resolution part of what is tested.

## Writing a runner

A runner is about a hundred lines. It walks `cases/`, feeds each
`document.map.json` to the client with the case directory as the retrieval
base, and applies the checks in `expected.json`. It needs three things from
the client:

1. **A status report** — per layer, one of the spec's
   [seven terms](../README.md#layer-status) and a reason string; and the
   same for the map.
2. **A camera** — the opening centre, zoom, bearing and pitch, or the box
   the client fitted.
3. **Style layers per document layer**, for clients that build them — the
   ordered list of style layers a Layer Object expanded to. A client that
   produces a whole GL style document can additionally answer the checks
   tagged `whole-style-clients`.

Nothing here requires the client to be a renderer. Both reference runners
drive pure functions and never open a map canvas, except where a camera
assertion needs one.

### Capability tags

Every check carries an optional `"applies"`: a comma-separated list of
tags, defaulting to `all`. A runner declares the tags its client claims; a
check applies only when the client claims **every** tag on it, and is
skipped otherwise. Skipping is not passing — a runner SHOULD report the
count of skipped checks, and `RESULTS.md` records which cases a client
never exercised.

| Tag | A client claims it when |
| --- | --- |
| `all` | always — the default, and the great majority of checks |
| `gl-style-clients` | it builds MapLibre GL style layers (per document layer is enough) |
| `whole-style-clients` | it assembles a complete style document, so cross-layer order and source ids are observable |
| `interleaving-clients` | it can insert overlay style layers among the basemap's, per [Degraded placement](../README.md#degraded-placement) |
| `non-interleaving-clients` | it cannot, and so places overlays above the whole basemap |
| `unified-portrayal-clients` | a layer is not constructed until its portrayal is known, so an unstyleable source draws nothing |
| `separate-portrayal-clients` | layer construction and portrayal are separate steps, so a tiled source is already drawing in the client's own symbology when styling runs (a desktop GIS) |
| `nested-stylesheet-clients` | it can host a second whole stylesheet as an overlay |
| `flat-stylesheet-clients` | it cannot, and reports such a layer `skipped` |
| `camera-bbox-clients` | its camera is observable as a bounding box, not only as centre and zoom |
| `limit-enforcing-clients` | it constrains navigation from `extent` |
| `legacy-alias-clients` | it reads 0.1.0's `extent.minzoom`/`maxzoom` as a legacy alias (a MAY) |
| `header-reading-clients` | it reads a source's own header and cross-checks `data_type` |
| `display-only-clients` | `projection` governs display and nothing else, per [Projection Object](../extensions/projections/README.md#projection-object) |
| `validating-clients` | it reports document-level validity, not just render outcomes |
| `non-wms-clients` | it has no native WMS path |

`interleaving-clients` and `non-interleaving-clients` are exclusive, as are
`nested-stylesheet-clients` and `flat-stylesheet-clients`, and
`unified-portrayal-clients` and `separate-portrayal-clients`. Where a case
expects a different outcome per family, it lists one expectation per tag
and the runner applies whichever matches.

A tag is a statement about architecture, never an excuse. A client that
declares `non-interleaving-clients` still has to report `approximated` with
a reason — the spec's alternative behaviour is itself asserted.

## The expected-output schema

```json
{
  "case": "view-bbox-wins",
  "title": "bbox wins when view also carries center and zoom",
  "spec": ["View Object"],
  "document": "document.map.json",
  "notes": "why this case exists and what failing it means",
  "expect": { ... }
}
```

`expect` holds up to six sections, each optional.

### `layers`

An object keyed by the document's layer `id`. The value is one expectation,
or an array of expectations under different tags.

```json
"layers": {
  "baseline": {"status": "hidden-by-group", "reason_contains": ["projected"]},
  "projected": {"status": "loaded"}
}
```

- `status` — one of the [seven closed terms](../README.md#layer-status):
  `loading`, `loaded`, `approximated`, `hidden`, `hidden-by-group`,
  `skipped`, `failed`. The term is asserted exactly. A client with its own
  vocabulary maps onto these in its runner; a client that renamed or
  collapsed the terms — `skipped` folded into `failed`, say — has a finding,
  not a mapping.
- `reason_contains` — an array of substrings, matched **case-insensitively**
  against the layer's reason, all of which must be present. Reasons are
  prose and the spec does not fix their wording, so these pin only what the
  spec requires the reason to *name*: the file in a `local` skip, the type
  in an unsupported-source skip, the winning layer in a `hidden-by-group`,
  the `purpose` in a degraded delivery. Nothing is matched exactly.

Every layer named here must appear in the client's report. A layer the
client drops silently fails the case: the whole point of the vocabulary is
that no layer disappears without a word.

### `map_status` and `map_status_absent`

The same `{status, reason_contains}` shape, as arrays, against the
[map-level](../README.md#layer-status) report.

```json
"map_status": [{"status": "approximated", "reason_contains": ["28992"],
                "applies": "display-only-clients"}],
"map_status_absent": [{"status": "failed"},
                      {"status": "approximated", "reason_contains": ["projection"]}]
```

`map_status` asserts at least one matching entry exists. `map_status_absent`
asserts none does, and is how a case says "no complaint about this" — it is
what makes the `102100` cases testable: aliasing the code correctly means
there is nothing to report.

A client whose map-level reports are prose rather than terms maps each
message to `{status: "approximated", reason: message}` in its runner; that
is the term the spec names as the common case for map level.

### `view`

```json
"view": {"center_near": [5.0, 45.0, 0.25], "bearing_near": [45, 0.01]}
```

- `center_near`: `[lon, lat, tolerance]` in degrees.
- `zoom_near`, `bearing_near`, `pitch_near`: `[value, tolerance]`.
- `bbox_within`: `[w, s, e, n]` — the client's resulting camera, expressed
  as a box, must lie inside this one. Checked only by
  `camera-bbox-clients`; it is a generous outer bound, because fitting a
  box to a viewport shows more than the box.

Zoom is asserted only where the document states one, or where the case is
about the world fallback. The zoom that fitting a box produces depends on
viewport size, so camera cases discriminate on the **centre**, which does
not. This is why `view-bbox-wins` puts its decoy `center` a continent away
from its `bbox`.

### `limits`

```json
"limits": {"min_zoom": 4, "max_zoom": 10, "applies": "limit-enforcing-clients"}
```

The reachable zoom range, **both ends inclusive**, and `max_bounds` where a
case asserts one.

**The enforce-or-report rule.** Constraining navigation is a SHOULD. A
client that does not must report a map-level `approximated` naming the
extent, per [Interaction](../extensions/controls/README.md#interaction-object) and
[Projection](../extensions/projections/README.md#projection-object). Such a client declares no
`limit-enforcing-clients` tag, skips the `limits` block, and is held to the
`map_status` expectation instead. What is not conforming is silently
ignoring the field.

### `style`

An array of checks against the style layers a document layer expanded to.

| `check` | Fields | Asserts |
| ------- | ------ | ------- |
| `style_layer_present` | `layer`, `style_layer` | the token resolves to a style layer |
| `style_layer_absent` | `layer`, `style_layer` | it resolves to none |
| `style_layer_count` | `layer`, `count` | the layer expanded to exactly this many |
| `style_layer_value` | `layer`, `style_layer`, `pointer`, `equals` | the JSON Pointer into that style layer equals this value |
| `style_layer_pointer_absent` | `layer`, `style_layer`, `pointer` | the pointer resolves to nothing |
| `style_layer_immediately_before` | `layer`, `before` | the layer's last style layer sits directly before the style layer `before` resolves to |

`pointer` is an [RFC 6901](https://www.rfc-editor.org/rfc/rfc6901) JSON
Pointer applied to the style-layer object: `/paint/fill-color`,
`/layout/line-cap`, `/source`. Numbers compare by value, so `1` and `1.0`
are the same.

**Resolving `style_layer`.** Clients namespace style-layer ids freely — the
spec mandates a namespace for a
[`maplibre-style` overlay](../extensions/styles/README.md#maplibre-style-as-an-overlay) and
leaves the rest open. A token `T` matches a style layer whose id is `T`, or
whose id **ends with** a separator followed by `T`, where a separator is one
of `:` `/` `-` `_`. Suffix matching only: `default-fill` therefore does not
match `default-fill-outline`, while `features:default-fill` and
`features-default-fill` both match. The token must resolve to exactly one
style layer; resolving to several is a runner error, not a pass. A client
whose generated ids share nothing with the token declares an alias map in
its runner — fixtures are not edited to match a client.

### `sources`

| `check` | Fields | Asserts |
| ------- | ------ | ------- |
| `source_url_contains` | `layer`, `value` | the URL the client resolved for the delivery it chose contains this |
| `source_url_not_contains` | `layer`, `value` | it does not |

"The URL the client resolved" is the tile template or file URL the client
would request, after absolutization and after
[alternate choice](../extensions/alternates/README.md). These checks carry
the brace-preservation rule (`%7B` must not appear) and prove which delivery
was chosen without fetching anything.

## What a case is allowed to assume

- **Choice, not load.** Every assertion is reachable without a byte over the
  network. A case about failover would need a server and is out of scope.
- **No wording.** Only the parts of a reason the spec MUSTs are pinned, as
  substrings.
- **No layer counts in a basemap.** `cng:label-boundary` is located by id;
  no check keys on a style's layer count or on an index.
- **A wrong fixture is a fixture bug.** If a case turns out to encode a
  reading the spec does not support, the fixture is fixed. Clients are never
  fixed to make this suite pass — a legitimate failure is recorded in
  [RESULTS.md](RESULTS.md).

## Reference runners

Two clients run this suite today; their results and the findings they turned
up are in [RESULTS.md](RESULTS.md).

| Client | Runner |
| ------ | ------ |
| `cng-map-remix` | `packages/map-doc/test/conformance.test.ts` (`node --test`) |
| `maplibre-gl-js` (`cng-map` branch) | `src/map_document/conformance.test.ts` (vitest) |

Both are about a hundred lines of adapter plus the shared check loop, and
both drive pure functions.
