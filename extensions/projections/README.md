# Projections extension

- **Title:** Projections
- **Identifier:** `https://cholmes.github.io/cng-map-spec/extensions/projections/schema.json`
- **Field prefix:** none (defines the reserved `projection` (Map) and `crs` (Source) fields)
- **Scope:** Map Object, Source Object
- **Status:** `official extension`, draft
- **JSON Schema:** [schema.json](schema.json)

The core is Web Mercator: coordinates are WGS 84, display is
`EPSG:3857` (clients MAY present Web Mercator content on a globe), and
every zoom is a WebMercatorQuad zoom level. This extension adds what a
document needs to ask for anything else: a display `projection` on the
map, and a `crs` hint on sources whose own data sits on another grid.

Non-3857 documents are the single biggest blocker to the European SDI
cluster, which is why this exists; it is an extension because the whole
web-renderer ecosystem the core targets is Mercator-native, and a core
that demanded reprojection of every client would lose them.

## Map Object

| Field      | Type             | Description |
| ---------- | ---------------- | ----------- |
| projection | string \| object | Display projection as an authority code, e.g. `"EPSG:28992"`, or a [Projection Object](#projection-object). Absent means `"EPSG:3857"` (the core default). `view.zoom` and all `minzoom`/`maxzoom`/`zoom_range` fields remain defined against the WebMercatorQuad tiling scheme regardless of display projection. |

### Projection Object

The object form, for the projections an authority code alone does not
deliver.

| Field  | Type      | Description |
| ------ | --------- | ----------- |
| code   | string    | **REQUIRED.** Authority code, e.g. `"EPSG:28992"`. The string form of `projection` is shorthand for this field alone. |
| def    | string    | A definition of the CRS — PROJ string or WKT2 — for clients whose reprojection library has no registry lookup. |
| extent | \[number] | Validity extent in the projected CRS's own units, 4 numbers. |

A bare code does not clear the SDI blocker: Tailormap ships EPSG:28992
with WKT, proj4, bounds *and* unit, and geobox renders six European
CRSs with a different basemap catalogue per projection. `def` and
`extent` are what a client needs to do more than name the projection.

**`102100` MUST be read as `EPSG:3857`.** It is Esri's code for Web
Mercator and appears throughout ArcGIS Web Map JSON; a converter that
passes it through unaliased produces a document no other client
resolves.

**A display-only client is conforming.** In QGIS `projection` governs
display and nothing else, so a document's scale bounds come out in the
wrong place. Such a client MUST report `approximated` at map level
naming the projection, rather than claim the document was honoured.

A client without this extension ignores `projection` (the unknown-fields
rule) and renders in Web Mercator. Publishers of non-Mercator documents
SHOULD list this extension's identifier in `extensions`, which is also
the only machine-readable warning such a client gets.

## Source Object

| Field | Type   | Description |
| ----- | ------ | ----------- |
| crs   | string | The CRS the source's own data is in, as an authority code — what the client reads, not what the map displays. |

`crs` is an authority code for the grid the source's own data sits on:
`"EPSG:28992"` on a Dutch GeoPackage-derived GeoParquet, `"EPSG:32633"`
on a UTM COG. It is independent of `projection`, which is a display
choice.

It is optional and it is a hint: the file's own header is authoritative
wherever a client can read one, exactly as with the core's `data_type`.
Two things need it. A round trip through a client that reads a
projected source, reprojects it and saves the document has nowhere to
record what it read, so the next editor loses it. And a client that
cannot reproject can decide to report the layer `skipped` *before*
fetching the file rather than after reading its header, which for a UTM
COG is the difference between a fast honest skip and a wasted range
read.
