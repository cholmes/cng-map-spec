# Legends extension

- **Title:** Legends
- **Identifier:** `https://cholmes.github.io/cng-map-spec/extensions/legends/schema.json`
- **Field prefix:** none (defines the reserved `legend` (Map and Layer) field)
- **Scope:** Map Object, Layer Object
- **Status:** `official extension`, draft
- **JSON Schema:** [schema.json](schema.json)

An authored legend: the publisher states exactly the entries readers
should see. The Legend Object is written to stand alone, so a catalog
publisher can attach one to a dataset independently of any map; the
same object is proposed to Portolan as a standalone mini-spec
([portolan-sdi/portolan-spec#340](https://github.com/portolan-sdi/portolan-spec/pull/340)),
and the two definitions are intended to stay identical.

## Fields

| Field  | On         | Type                              | Description |
| ------ | ---------- | --------------------------------- | ----------- |
| legend | Map Object | [Legend Object](#legend-object)   | An authored map-level legend. If both this and per-layer legends are present, clients show this first, then the legends of visible layers. |
| legend | Layer Object | [Legend Object](#legend-object) | An authored legend for this layer. |

## Authored, not derived

Legends are **authored content**, not derived from styles: the
publisher states exactly the entries readers should see. Clients MAY
additionally derive entries from styles, but a provided legend takes
precedence, including where the client drew something else. A client
that derives its legend from its own symbology and cannot reconcile the
two SHOULD show the authored legend anyway, or report the layer
`approximated` saying the legend describes a portrayal it did not draw;
silently substituting a derived legend for an authored one is the one
thing it MUST NOT do.

## Legend Object

| Field   | Type       | Description |
| ------- | ---------- | ----------- |
| title   | string     | Legend title (often the unit). |
| field   | string     | The attribute (vector) or band (raster) the entries classify; lets clients wire the legend to filtering without parsing expressions. |
| entries | \[[Legend Entry](#legend-entry)] | **REQUIRED,** at least one. |

### Legend Entry

| Field  | Type   | Description |
| ------ | ------ | ----------- |
| label  | string | **REQUIRED.** |
| symbol | object | **REQUIRED.** Tagged union on `type`, below. |
| values | \[any] | Which data values of the Legend's `field` this entry covers: discrete values (`["CA", "OR"]`), or `[min, max]` pairs for ranges (`[[0, 100], [100, 500]]`). |

`values` is what makes a legend clickable. `field` already names the
attribute an entry classifies; `values` says which of its values the
entry stands for, which is the other half a client needs to turn a
legend row into a filter without parsing the style's expressions. It
closes the gap a derived legend cannot: a `match` expression has
categories but no labels, so a legend derived from it may be less
informative than no legend, while an authored entry with both a label
and its values is wired to the data. Give `field` whenever `values` is
present; an entry with `values` and no `field` names values of nothing.

### Symbols

Tagged union on `type`. Colors are CSS color strings; lengths are CSS
pixels.

| `type`     | Required fields | Optional fields |
| ---------- | --------------- | ---------------- |
| `fill`     | `color`         | `opacity` (0–1), `outline` (color), `outline_width` |
| `line`     | `color`         | `width` (number, default 2), `dash` (\[number], as MapLibre `line-dasharray`), `opacity` |
| `circle`   | `color`         | `radius` (number, default 5), `outline` (color), `outline_width`, `opacity` |
| `gradient` | `stops` (\[{`color`, `value`?}], ≥ 2, in order) | — (`value` labels the stop; give it on all stops or none) |
| `image`    | `href`          | — |

A relative `image` `href` resolves like any other reference (core
general rules).

## Known direction

Authored-only is a 0.1 simplification. GeoLibre's derive-plus-overrides
(store the user's edits as overrides over a legend derived from the
style, so they survive a layer change) is the better design and is the
candidate shape for the next revision.
