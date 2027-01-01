# Styles extension

- **Title:** Styles
- **Identifier:** `https://cholmes.github.io/cng-map-spec/extensions/styles/schema.json`
- **Field prefix:** none (defines the reserved `style` (Layer) and `style_spec` (Map) fields)
- **Scope:** Map Object, Layer Object
- **Status:** `official extension`, draft
- **JSON Schema:** [schema.json](schema.json)

Authored drawing rules for data layers. The core deliberately carries no
style machinery: a core-only client draws every data layer in the
[default portrayal](../../README.md#default-portrayal) and every tiled
source as the publisher rendered it. This extension is where a map says
how its data should look: a `style` per layer, in MapLibre style JSON,
with defined semantics for referencing, patching, binding and merging
stylesheets.

It is the most commonly used extension, since most real maps style
something, but it is an extension because it is the single largest
implementation surface in the spec, and a reader of the *map* (layers,
sources, camera, order) should not need a style evaluator to conform.

## Map Object

| Field      | Type   | Description |
| ---------- | ------ | ----------- |
| style_spec | object | Which style dialect the document's stylesheets are written in: `{dialect, min_version?}`. Absent means `{"dialect": "maplibre"}`. See [Style dialect](#style-dialect). |

## Layer Object

| Field | Type                          | Description |
| ----- | ----------------------------- | ----------- |
| style | [Style Object](#style-object) | Drawing rules. Applies only to sources that deliver **data** (vector tiles, GeoJSON, GeoParquet, FlatGeobuf). MUST NOT be given where the source delivers rendered imagery (raster tiles, WMS/WMTS images, COGs, complete styles). See `data_type` in the core. |

## Style Object

Drawing rules for a data source. At least one of `href` and `layers`.

| Field  | Type      | Description |
| ------ | --------- | ----------- |
| href   | string    | URL of a MapLibre style document. |
| layers | \[object] | Inline [MapLibre style layers](https://maplibre.org/maplibre-style-spec/layers/) (at least one). |

When both are given, the inline `layers` **patch** the referenced style.

**The patch is an [RFC 7396](https://www.rfc-editor.org/rfc/rfc7396) JSON
Merge Patch, with one exception: `layers` merges by each layer's `id`,
and an override layer whose `id` the referenced style does not contain is
ignored.** An inline layer therefore merges into the referenced layer of
the same id property by property: `{"id": "roads", "paint":
{"line-color": "#f00"}}` changes the colour and keeps every other paint
and layout property the publisher wrote. Per RFC 7396, an explicit
`null` member deletes the member it names. An inline layer naming an id
the style lacks is *ignored*, not appended: an override is a statement
about something that exists, and a publisher who has since removed a
layer has made a change the override has no standing to undo.

These merge semantics are QUAC's, deliberately, so "change one colour,
keep the publisher's stylesheet and its future updates" round-trips
between the two (see the [rationale](../../docs/rationale.md) for the
history and the boundary between the specs).

MapLibre style JSON is the single style encoding of this spec. From a
referenced style document, **only `layers`, `sprite`, `glyphs` and
`font-faces` apply**; `sources`, `center`, `zoom`, `bearing`, `pitch`,
`projection`, `terrain`, `sky` and `light` are ignored.

### Binding rules

Which style layers draw the source:

- If the source has named layers (vector tiles), only style layers whose
  `source-layer` exists in the data apply, tested against the data
  itself, further restricted by `source_layers` when given.
- If the source is a single set of features (GeoJSON, GeoParquet,
  FlatGeobuf), `source-layer` is ignored and all style layers that can
  draw the data apply.

This lets one stylesheet serve both the tiled and the file form of the
same data. Style-layer `minzoom`/`maxzoom`/`visibility` apply in addition
to the Layer Object's fields.

**A style's meaning includes the layers it does not contain**: a `line`
layer with no `fill` layer over polygons is an outline. Clients mapping
styles onto single-symbol symbology models MUST NOT synthesize drawing
rules for geometry kinds the style leaves unstyled: an outline-only
style over polygons MUST NOT gain a fill.

**Bind optimistically.** Testing `source-layer` against the data means
reading a tile, and a style is built before any tile is fetched. Clients
MAY bind every style layer before the data arrives and let the ones
naming a missing `source-layer` draw nothing: a style layer bound to
a source-layer that is not there is harmless; it is the *unbound* layer
that loses the map. `source_layers`, when present, is **authoritative**:
a client MUST restrict binding to it without fetching anything, which is
the whole reason to publish it.

**A style layer naming no `source-layer` at all is kept**, even under a
`source_layers` restriction: the restriction says which of the data's
layers are in play, not that a style layer must name one, and the
optimistic rule above governs. Clients SHOULD report how many of the
stylesheet's layers the restriction left unbound, so a reader who sees
less than they expected learns it was `source_layers` and not the style.

If no `style` is given for a data source, the core's
[default portrayal](../../README.md#default-portrayal) applies.

### Style dialect

**The style encoding of this extension is the MapLibre style
specification,
[`@maplibre/maplibre-gl-style-spec`](https://github.com/maplibre/maplibre-gl-js/tree/main/src/style-spec)
(BSD-3-Clause), and not Mapbox's.** "Mapbox style JSON" and "MapLibre
style JSON" were the same document once and are not now: Mapbox v3's
`imports`, `fragment`, `lights` and `fog` have no MapLibre equivalent.
The licence makes the choice as well as the divergence does:
`@mapbox/mapbox-gl-style-spec` is published under the Mapbox Terms of
Service, conditional on an account in good standing, which no
specification can require of its implementers.

The optional root field `style_spec` records the dialect in the
document, so a reader in 2030 does not have to date the file to know
what a stylesheet in it meant:

| Field       | Type   | Description |
| ----------- | ------ | ----------- |
| dialect     | string | **REQUIRED** when `style_spec` is present. `"maplibre"` is the only value defined in 0.1. |
| min_version | string | The lowest style-spec version that renders this document's styles as authored, e.g. `"8"` or a MapLibre release. A client older than it SHOULD report `approximated`. |

**`style_spec` absent means `{"dialect": "maplibre"}`.** It is a field
for stating what is already true, not a switch: nothing in 0.1 reads a
non-MapLibre dialect, and a document declaring one is not a conforming
0.1 document.

## Layer Style profile

A **layer style** is the recommended form for a stylesheet referenced by
`style.href`: a valid MapLibre style document that is *pure portrayal*,
publishable next to a dataset (e.g. as a STAC asset with role `style`)
and bindable to any source holding that data. A conforming layer style:

- contains only `version`, `name`, `metadata`, `layers`, and optionally
  `sprite`, `glyphs`, `font-faces`, with no `sources`, `center`, `zoom`,
  `bearing`, `pitch`, `projection`, `terrain`, `sky`, `light`;
- sets `source` on every style layer to the reserved name `data` (the
  binding source is supplied by whatever applies the style, which
  replaces the layer's source regardless of its name);
- keeps `source-layer` where the data has named layers, per the binding
  rules.

Because it is a MapLibre style minus its `sources`, not a dialect,
MapLibre tools read it once a consumer injects a `data` source (one JSON
assignment). Note that the strict MapLibre validator requires root
`sources`, so a profile file alone fails that check; validate the bound
form. Readers MUST accept full style documents too, applying the
four-key rule above; the profile just lets publishers promise there is
nothing to ignore. The inline `style.layers` form is this profile minus
the envelope.

The same profile is proposed to Portolan as the "Portolan style"
([portolan-sdi/portolan-spec#338](https://github.com/portolan-sdi/portolan-spec/pull/338));
the two definitions are intended to stay identical.

## Merge rules

How multiple layers' styles become one rendered map:

1. **Ids**: clients MUST namespace each applied style layer's `id` to a
   document-unique value; `<layer.id>:<style-layer.id>` is RECOMMENDED.
   (Two Layer Objects may reference the same stylesheet.)
2. **Sources**: a style layer's `source` is ignored and replaced by the
   Layer Object's source; stylesheets SHOULD omit `source`.
3. **Glyphs**: a MapLibre map has a single `glyphs` template. Precedence:
   the basemap's `glyphs`, else the first layer (in `layers` order) whose
   stylesheet declares one. `font-faces` entries from all stylesheets
   merge, and are the portable way to ship fonts with a style.
4. **Sprites**: clients merge sprites using MapLibre's multi-sprite form,
   assigning each stylesheet's sprite the owning `layer.id` as its sprite
   id and rewriting string-literal `icon-image`/`fill-pattern`/
   `line-pattern` values accordingly. Icon names built from expressions
   cannot be rewritten, a known limitation; stylesheet authors SHOULD
   use literal names.
   - **The basemap's sprite id is `default`**, MapLibre's reserved
     unprefixed sprite. Once any layer stylesheet contributes a named
     sprite, MapLibre requires every sprite to be named, including the
     basemap's, and the basemap's own icon names are unprefixed, so
     `default` is the only id that leaves them resolvable.
   - MapLibre separates sprite id from icon name with `:`, so a
     `layer.id` containing `:` produces an unresolvable icon name. Layer
     ids SHOULD avoid `:`. A client meeting one in a layer whose
     stylesheet declares a sprite MUST reject the document rather than
     render it with silently missing icons: a missing icon looks like a
     data problem and sends the reader hunting in the wrong place.

## maplibre-style as an overlay

A `maplibre-style` source is usually a basemap, but it is a legal
overlay, and a whole stylesheet brings its own sources, ids and ordering.
Clients MUST:

1. **Namespace its sources** under `<layer.id>:`, so every source id
   becomes `<layer.id>:<source-id>`.
2. **Namespace its layer ids** the same way, `<layer.id>:<style-layer-id>`,
   matching merge rule 1.
3. **Rewire** every style layer's `source` to the namespaced name.
4. **Drop its `background` layer.** A background covers everything below
   it, which for an overlay means the basemap.
5. Apply the Layer Object's `slot`, `visible`, `opacity` and
   `minzoom`/`maxzoom` to **all** of its layers, not just the first.

Its `center`, `zoom`, `bearing`, `pitch`, `projection`, `terrain`, `sky`
and `light` are ignored, as for a basemap; its `glyphs` and `sprite`
enter the document-wide merge above. A renderer that cannot host a second
whole stylesheet reports the layer `skipped`; this is architectural, not
a bug.

## Core style profile

The **core style profile** is the subset of MapLibre style JSON that a
consumer implementing this extension MUST evaluate. It exists so that
conformance is a check a validator can run on a document, rather than an
argument about a renderer at runtime, and so a publisher can promise a
stylesheet will render the same everywhere.

**Layer types.** `fill`, `line`, `circle`, `symbol`, `raster`. A
consumer MUST evaluate all five. Everything else the style spec defines
(`fill-extrusion`, `heatmap`, `hillshade`, `color-relief`,
`background` in an overlay) is outside the profile.

**Expressions: the lookup-table subset, REQUIRED.** These are pure
functions of a feature's properties and the zoom, which is why they
port: every renderer family surveyed can evaluate them, and a style
built from them needs *zero* translation to reach Esri's published
capability matrix.

| | Operators |
| --- | --- |
| Data access | `get`, `has`, `geometry-type` |
| Literals | `literal` |
| Comparison | `==`, `!=`, `<`, `<=`, `>`, `>=` |
| Logic | `all`, `any`, `!` |
| Branching | `case`, `match`, `step` |
| Interpolation | `interpolate` with **`["linear"]` only** |
| Null handling | `coalesce` |
| Casts | `to-number`, `to-string`, `to-boolean` |
| Zoom | `zoom`, as the input of `interpolate` or `step` |
| Strings | `concat`, `format` |

**Expressions: the renderer tier, OPTIONAL.** `feature-state`,
`heatmap-density`, `line-progress`, `accumulated`, `collator`,
`resolved-locale`, the trigonometric and arithmetic operators,
`interpolate` with `exponential` or `cubic-bezier`, `image`,
`within`, `distance`, `index-of`, `slice`, and everything else. A
consumer MAY support any of them. When a style it renders **uses** an
operator outside its own support, it MUST report the layer
`approximated` naming the operator. `zoom` outside `interpolate`/`step`
is in this tier too: `["zoom"]` read as a bare value is the one
structural loss measured across the renderer families, because it is a
function of the frame rather than of the feature.

**Membership is checkable.** A stylesheet using only the profile's layer
types and only the REQUIRED operators is a **core-profile style**;
validators can decide this from the file, and publishers SHOULD say so
where they publish stylesheets beside data. A style outside the profile
is still a valid stylesheet and still renders in MapLibre; it just
carries no promise about anywhere else.

## Conformance

A consumer that implements this extension MUST evaluate every
stylesheet in the core style profile to the letter, apply the merge
rules, and report every loss with the core status vocabulary: an
`approximated` with a reason is conforming; a silent approximation is
not.

A consumer that does not implement it ignores `style` entirely and
draws data layers in the default portrayal, which is the honest floor:
a reader sees the data, in the wrong clothes, and the client never
claims otherwise. Such a client SHOULD report affected layers
`approximated` with the extension named when the document declares this
extension.
