# Popups extension

- **Title:** Popups
- **Identifier:** `https://cholmes.github.io/cng-map-spec/extensions/popups/v0.1.0/schema.json`
- **Field prefix:** `popups:`
- **Scope:** Popup Object, Map
- **Status:** `draft extension`
- **JSON Schema:** not yet published

The core Popup Object says *what* to show — an attributes list — and
which gesture shows it (`popup` on click, `tooltip` on hover), and
deliberately nothing else. Everything a real popup designer reaches for
next lives here: computed content, presentation, behavior. Every field
is additive — the core `attributes` list stays REQUIRED and is what a
consumer without this extension shows — so a document using it degrades
to a plain attribute popup, never to nothing.

Add the identifier to the document's `extensions` array when any
`popups:` field is present.

## Fields

### Popup Object (`popup` and `tooltip` alike)

| Field             | Type       | Description |
| ----------------- | ---------- | ----------- |
| popups:content    | expression | The content, as a MapLibre [`format`](https://maplibre.org/maplibre-style-spec/expressions/#format) expression (or any core-profile expression returning a string), evaluated over the feature's properties — computed labels, units, concatenation. A consumer with this extension renders it *instead of* `attributes`; it lives beside `attributes` so everyone else still shows those. |
| popups:media      | string     | A property name whose value is an image URL to show in the popup. |
| popups:link       | string     | A property name whose value is a URL the popup offers as the feature's link. |
| popups:panel      | string     | `"floating"` (default): anchored at the feature. `"docked"`: a fixed panel beside the map. |
| popups:anchor     | string     | For floating: where the popup sits relative to the feature, as a MapLibre popup anchor (`"top"`, `"bottom-left"`, …). Default: client's choice. |
| popups:max_width  | number     | Maximum width in CSS pixels. |
| popups:max_height | number     | Maximum height in CSS pixels; content scrolls past it. |
| popups:trigger    | string     | On `popup` only: `"click"` (default), `"contextmenu"`, or `"none"` (opened only through the client's own UI or API — a selection panel, a search result). The core pair is the vocabulary; this is the escape hatch past it. |

### Map object

| Field        | Type   | Description |
| ------------ | ------ | ----------- |
| popups:order | string | When one gesture hits features in several layers: `"topmost"` (default) shows one popup from the topmost layer that has one; `"stack"` shows one popup with a section per layer, in draw order top-first. |

A client that cannot honour a `popups:` field falls back to the core
behavior for that field and reports the layer `approximated`; it MUST
NOT drop the popup.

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
