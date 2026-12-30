# Session delta extension

- **Title:** Session delta
- **Identifier:** `https://cholmes.github.io/cng-map-spec/extensions/session-delta/v0.1.0/schema.json`
- **Field prefix:** none — this extension defines a URL fragment, not document fields
- **Scope:** The URL of a map document
- **Status:** `draft extension`
- **JSON Schema:** not yet published

A link should be able to say "this document, but looking here" in a dozen
characters. Both clients in this project instead packed the whole
document into the URL — cng-map-remix gzips it into `#doc=`, Map Studio
base64s it into the hash — which is the expensive version of the same
need and breaks at a few hundred kilobytes. VC Map and geoadmin each drew
the document/session line deliberately and wrote down why. This
extension draws it the same way: the document is addressed by URL, and
the reader's session is a small delta against it.

It is an extension because the delta is not part of the document — a
document never contains one — and because the key spellings below should
survive contact with a second implementation before the core blesses
them.

## Fragment

The delta is the fragment of a URL whose path resolves to a map document.
It is a set of `key=value` pairs joined by `&`. Unknown keys MUST be
ignored.

| Key | Value | Description |
| --- | ----- | ----------- |
| `m` | `zoom/lat/lon[/bearing[/pitch]]` | The camera, replacing the document's `view`. `zoom` is a number against WebMercatorQuad, `lat`/`lon` are decimal degrees, `bearing` and `pitch` degrees, default `0`. Trailing components MAY be omitted. |
| `l` | comma-separated layer deltas | Per-layer state. Each entry is `[-]<layer id>[:<opacity>]`: a leading `-` sets `visible: false`, its absence sets `visible: true`, and `:<opacity>` sets `opacity` (0–1). A layer not named keeps its document state; an id matching no layer is ignored. Percent-encode `-`, `,` and `:` inside an id. |

A delta MUST NOT alter anything but the camera and per-layer `visible`
and `opacity`. It cannot add, remove or reorder layers, change a source,
a style, a group, an extent, or any other field — a reader's session is
not an edit, and a client receiving a delta that appears to make one MUST
ignore the offending key rather than guess.

Clients apply the delta **after** resolving the document, over the state
the document specifies, including `extent` constraints: a camera outside
`extent.bbox` or `extent.zoom_range` is clamped exactly as the reader's
own navigation would be. A client writing a delta SHOULD omit keys whose
values equal the document's own, so an untouched map yields no fragment.

## Example

```
https://maps.example.org/wildfire.map.json#m=9.4/38.58/-121.49/30/45&l=-smoke,perimeters:0.6
```

The published document, opened over Sacramento at zoom 9.4 rotated 30°
and pitched 45°, with `smoke` hidden and `perimeters` at 60% opacity.
