# Popups extension

- **Title:** Popups
- **Identifier:** `https://cholmes.github.io/cng-map-spec/extensions/popups/schema.json`
- **Field prefix:** `popups:` for the rich fields; also defines the reserved `popup`, `tooltip` and `highlight` (Layer) fields
- **Scope:** Layer Object, Map Object, Popup Object
- **Status:** `official extension`, draft
- **JSON Schema:** [schema.json](schema.json)

What a layer shows about a feature when the reader points at it. The
base is deliberately small, an attributes list per gesture, and the
`popups:` fields add computed content, presentation and behavior on top.

The Popup Object is written to stand alone: a catalog publisher can
attach one to a dataset's metadata as a hint of which attributes a map
should show, independently of any map document, and a map built from
that dataset carries it through. That standalone use is proposed to
Portolan alongside [legends](../legends); the definitions are intended
to stay identical.

## Base fields

### Layer Object

| Field     | Type                          | Description |
| --------- | ----------------------------- | ----------- |
| popup     | [Popup Object](#popup-object) | What to show on click (or tap). Ignored for imagery sources (clients MAY instead offer a pixel-value query for `cog`). Ignored on the basemap. |
| tooltip   | [Popup Object](#popup-object) | Same shape as `popup`, shown on hover. Touch-only clients ignore it. Ignored for imagery sources. Honoured on the basemap: a name on hover over basemap features costs nothing and is often the only interaction a basemap needs. |
| highlight | boolean                       | Default `false`. The client SHOULD indicate the feature under the cursor, in whatever way its renderer offers. The spec deliberately does not say how (there is no `feature-state` dependency), but stable feature ids are what make it reliable; see Feature identity in the core. A client that cannot indicate the feature MUST report the layer `approximated`. Ignored on the basemap. |

A layer may have both `popup` and `tooltip`; the common pattern is a
name on hover and the details on click. Clients without hover (touch)
ignore `tooltip`; the popup still works.

### Popup Object

| Field      | Type      | Description |
| ---------- | --------- | ----------- |
| attributes | \[string] | **REQUIRED.** Property names to show, in order. Clients label them with the property name unless the data's metadata (e.g. `table:columns`) provides titles/units. |

The base says *what* to show and nothing about presentation or richer
content; those are the `popups:` fields below. A consumer without this
extension shows no popups at all, which degrades nothing the map draws.

## Rich fields

### Popup Object (`popup` and `tooltip` alike)

| Field             | Type       | Description |
| ----------------- | ---------- | ----------- |
| popups:content    | expression | The content, as a MapLibre [`format`](https://maplibre.org/maplibre-style-spec/expressions/#format) expression (or any core-profile expression returning a string), evaluated over the feature's properties — computed labels, units, concatenation. A consumer that reads it renders it *instead of* `attributes`; it lives beside `attributes` so everyone else still shows those. |
| popups:media      | string     | A property name whose value is an image URL to show in the popup. |
| popups:link       | string     | A property name whose value is a URL the popup offers as the feature's link. |
| popups:panel      | string     | `"floating"` (default): anchored at the feature. `"docked"`: a fixed panel beside the map. |
| popups:anchor     | string     | For floating: where the popup sits relative to the feature, as a MapLibre popup anchor (`"top"`, `"bottom-left"`, …). Default: client's choice. |
| popups:max_width  | number     | Maximum width in CSS pixels. |
| popups:max_height | number     | Maximum height in CSS pixels; content scrolls past it. |
| popups:trigger    | string     | On `popup` only: `"click"` (default), `"contextmenu"`, or `"none"` (opened only through the client's own UI or API — a selection panel, a search result). The base pair is the vocabulary; this is the escape hatch past it. |

### Map object

| Field        | Type   | Description |
| ------------ | ------ | ----------- |
| popups:order | string | When one gesture hits features in several layers: `"topmost"` (default) shows one popup from the topmost layer that has one; `"stack"` shows one popup with a section per layer, in draw order top-first. |

A client that cannot honour a `popups:` field falls back to the base
behavior for that field and reports the layer `approximated`; it MUST
NOT drop the popup.

## Known gap

`attributes` has no "everything the data has" option, so a reader
clicking a feature with none of the named attributes gets an empty
popup. Vector-tile properties vary by tile and by zoom, which makes an
exhaustive list impossible to author.

## Example

```json
"layers": [
  {
    "id": "stations",
    "source": { "type": "geojson", "href": "https://example.com/stations.geojson" },
    "tooltip": { "attributes": ["name"] },
    "popup": {
      "attributes": ["name", "elevation_m", "operator"],
      "popups:content": [
        "format",
        ["get", "name"], { "font-scale": 1.2 },
        "\n", {},
        ["concat", ["to-string", ["get", "elevation_m"]], " m — "], {},
        ["get", "operator"], {}
      ],
      "popups:media": "photo_url",
      "popups:link": "details_url",
      "popups:panel": "docked",
      "popups:max_width": 360
    },
    "highlight": true
  }
]
```
