# Data filters extension

- **Title:** Data filters
- **Identifier:** `https://cholmes.github.io/cng-map-spec/extensions/filters/v0.1.0/schema.json`
- **Field prefix:** `filters:`
- **Scope:** Map
- **Status:** `draft extension`
- **JSON Schema:** [schema.json](schema.json)

The core says filters need no field of their own, because a MapLibre
style layer carries `filter`. That answer conflates two things: a *draw*
filter, which decides what a renderer paints from rows it already has,
and a **data** filter, which decides which rows are fetched at all. The
first needs no new field. The second has nowhere to go, and on a
columnar source it is missed on day one — hyparquet can push row-group
predicates down into a GeoParquet source and a cng-map document gives it
none to push. This extension is scoped to data filtering only; styling
stays in the Style Object.

It is an extension rather than core because the predicate vocabulary is
not settled: the shape below is a typed-selector set, where CartoSym
separates a CQL2 selector from the symbolizer *as a modelling
principle*, and a 0.2 core field would have to pick one. Prior art for
the shape: kepler's typed `visState.filters[]`, Felt FSL, CartoSym's
CQL2 selector, QUAC `quac:feature_filter`.

Add the identifier to the document's `extensions` array when
`filters:filters` is present.

## Fields

### Map object

| Field           | Type                               | Description |
| --------------- | ---------------------------------- | ----------- |
| filters:filters | \[[Filter Object](#filter-object)] | Data filters, applied as a conjunction (every filter whose `applies_to` names a layer restricts that layer). |

### Filter Object

| Field      | Type              | Description |
| ---------- | ----------------- | ----------- |
| id         | string            | **REQUIRED.** Unique within `filters:filters`; a UI control binds to it. |
| field      | string            | **REQUIRED.** The source attribute tested. |
| type       | string            | **REQUIRED.** One of `range`, `select`, `multi_select`, `time_range`. |
| value      | any               | **REQUIRED.** The current selection: `[min, max]` for `range` and `time_range` (RFC 3339 strings for the latter), a scalar for `select`, an array for `multi_select`. |
| domain     | any               | The full range or value set the control should offer, so a client need not scan the source to draw one. Same shape as `value`. |
| inverted   | boolean           | Default `false`. `true` keeps the rows the filter would otherwise exclude. |
| applies_to | \[string]         | **REQUIRED.** `id`s of the layers this filter restricts. A value matching no layer is ignored. |

A filter MUST restrict only which rows a layer reads. Clients that cannot
push a predicate down SHOULD apply it client-side after fetch and report
the affected layers as `approximated`; they MUST NOT silently drop it.

## Example

```json
"filters:filters": [
  {
    "id": "state",
    "field": "STUSPS",
    "type": "select",
    "value": "CA",
    "applies_to": ["parcels"]
  }
]
```
