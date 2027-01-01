# OGC Services extension

- **Title:** OGC Services
- **Identifier:** `https://cholmes.github.io/cng-map-spec/extensions/ogc-services/schema.json`
- **Field prefix:** none (adds the `wms` and `wmts` source types)
- **Scope:** Source Object
- **Status:** `official extension`, draft
- **JSON Schema:** [schema.json](schema.json)

This extension adds two source types for OGC web services that deliver
rendered imagery: `wms` and `wmts`. They live outside the core because
they are the two deliveries that are not cloud-native and, in the WMTS
case, not resolvable from the document alone: a WMTS source needs its
capabilities document unless the publisher supplies a `template`. With
these two out, the core's opening promise (no catalog lookup, no
capabilities document, no second specification to implement) holds
without exception.

Documents using either type SHOULD list this extension's identifier in
their `extensions` array. A client without this extension treats the
types as unsupported source types under the core rule: skip the layer,
inform the user, never fail the map.

## Source types

Both types take the core Source Object fields (`href`, `size`, `auth`,
and under their extensions `crs` and `alternates`) plus:

| `type` | Description | Additional fields |
| ------ | ----------- | ----------------- |
| `wms`  | An OGC WMS endpoint (delivers imagery). `href` is the service endpoint; clients append their own `GetMap` parameters. | `layers` (\[string], **required** — the protocol's own name), `styles` (\[string]), `format`, `transparent`, `dimensions` (object) |
| `wmts` | An OGC WMTS service (delivers imagery). `href` is the **GetCapabilities URL**. See [wmts](#wmts) for `template`, the way to avoid fetching it. | `layer` (string, **required**), `style`, `format`, `tile_matrix_set`, `template` (string), `dimensions` (object) |

Both deliver rendered imagery: a Layer `style` MUST NOT be given on
either, per the core rule for imagery sources.

## wmts

A WMTS layer name, style and matrix set are not enough to build a tile
URL, so `href` is the **GetCapabilities URL** and a client must fetch
and parse it. That is what the desktop clients need (QGIS builds its
WMTS provider from capabilities, and so does OpenLayers's
`optionsFromCapabilities`), and pretending otherwise just moves the
guess into each client: an earlier draft left `href` undefined and
implementations variously appended
`SERVICE=WMTS&REQUEST=GetCapabilities`, assumed a tile template, or
skipped the type entirely.

The way out is `template`: a RESTful tile URL template
(`.../{TileMatrix}/{TileRow}/{TileCol}.png`, or an XYZ-shaped one) that
makes the capabilities fetch unnecessary. Publishers SHOULD supply it
where the service offers a RESTful binding. A client with a `template`
SHOULD use it and skip the capabilities document; a client without one
MUST fetch capabilities or report the layer `skipped`.

`format` is added for parity with `wms`; a client without it asks for
`image/png` and may be refused.

A relative `template` resolves like an `xyz` template: resolve as a URL,
then restore the braces (see the core's Resolving references section).

## Prefer the portable spelling

A RESTful WMTS endpoint is also expressible as a plain `xyz` source,
and the [alternates extension](../alternates) makes publishing both
trivial. That is the recommended shape for a map that wants to be
portable: core-only clients read the `xyz` delivery, and clients with
this extension can still take the service.
