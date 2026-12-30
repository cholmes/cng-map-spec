# Annotations extension

- **Title:** Annotations
- **Identifier:** `https://cholmes.github.io/cng-map-spec/extensions/annotations/v0.1.0/schema.json`
- **Field prefix:** `annotations:`
- **Scope:** Map, Layer
- **Status:** `draft extension`
- **JSON Schema:** [schema.json](schema.json)

Text labels, arrows, freehand ink and placed images: the
most-implemented thing cng-map lacks. Felt carries `elements` and
`element_groups`, uMap is a format where the annotations *are* the map,
squidmaps has `@freehand-*` and `@arrow-*` with `@locked`/`@hidden`, and
ArcGIS has map notes. Felt's shape is the one adopted here — an inline
GeoJSON FeatureCollection whose features carry namespaced properties,
plus groups — because it needs no new source type and no new style
encoding: the geometry is GeoJSON a client already reads, and the
appearance is properties a client already knows how to paint.

It is an extension rather than core because **parametric geometry is
deliberately out of scope and unsettled**: a circle that stays a circle
through editing, an arrow whose head stays proportional, a rectangle
that stays axis-aligned. Encoding those means either a second geometry
model beside GeoJSON or baked vertices that lose their parameters on the
next edit, and no peer format agrees. Annotations whose geometry is
fixed work today; the parametric question should not block them.

Add the identifier to the document's `extensions` array when any
`annotations:` field is present.

## Fields

| Field                     | Type   | Scope | Description |
| ------------------------- | ------ | ----- | ----------- |
| annotations:features      | object | Map, Layer | A GeoJSON `FeatureCollection`, inline. Drawn above the object it sits on: on a Map, above every layer; on a Layer, with that layer. |
| annotations:groups        | \[object] | Map | Annotation groups, each `{id, title, visible?, locked?}`, for a notes panel. Referenced by `annotations:group`. |

Feature `properties` carry the appearance, each namespaced:

| Property               | Type    | Description |
| ---------------------- | ------- | ----------- |
| annotations:kind       | string  | **REQUIRED.** One of `text`, `arrow`, `ink`, `image`, `shape`. |
| annotations:text       | string  | The label, for `kind: text`. |
| annotations:href       | string  | Image URL, for `kind: image`; the feature's geometry is a Polygon giving its placement. |
| annotations:color      | string  | CSS color for stroke and text. |
| annotations:fill       | string  | CSS color for the interior of a `shape`. |
| annotations:width      | number  | Stroke width in CSS pixels. |
| annotations:font_size  | number  | Text size in CSS pixels. |
| annotations:group      | string  | `id` of an `annotations:groups` entry. |
| annotations:locked     | boolean | Default `false`. An editor SHOULD NOT let the reader move or reshape it. |
| annotations:hidden     | boolean | Default `false`. Not drawn, but kept in the document. |

A client that ignores this extension loses the annotations and nothing
else. A client that can draw only some kinds SHOULD draw those and
report the rest, rather than dropping the collection.

## Example

```json
"annotations:features": {
  "type": "FeatureCollection",
  "features": [
    {
      "type": "Feature",
      "geometry": { "type": "Point", "coordinates": [-121.49, 38.58] },
      "properties": {
        "annotations:kind": "text",
        "annotations:text": "Evacuation staging",
        "annotations:color": "#b3261e",
        "annotations:font_size": 14
      }
    }
  ]
}
```
