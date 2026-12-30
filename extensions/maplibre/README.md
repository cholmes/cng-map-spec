# MapLibre extension

- **Title:** MapLibre
- **Identifier:** `https://cholmes.github.io/cng-map-spec/extensions/maplibre/v0.1.0/schema.json`
- **Field prefix:** `maplibre:`
- **Scope:** Map, Layer (including the basemap)
- **Status:** Proposal
- **JSON Schema:** [schema.json](schema.json)

A vendor extension for clients built on
[MapLibre GL](https://maplibre.org). The core specification stops at the
map document — an ordered set of layers over a basemap, with a view, an
extent and metadata — and deliberately leaves out everything a particular
renderer does with the rest of its frame: the lighting of extruded
geometry, the sky, 3D terrain, the globe. This extension is where a
MapLibre client puts those, so a map it saves reopens as the map the
author left.

Add the identifier above to the document's `extensions` array when any of
these fields is present.

## Fields

### Map object

| Field                 | Type                                                                              | Description |
| --------------------- | --------------------------------------------------------------------------------- | ----------- |
| maplibre:light        | [light](https://maplibre.org/maplibre-style-spec/light/)                           | How extruded geometry is lit. |
| maplibre:sky          | [sky](https://maplibre.org/maplibre-style-spec/sky/)                               | Sky, horizon, atmosphere — **and fog**, see below. |
| maplibre:terrain      | [Terrain Object](#terrain-object)                                                  | 3D terrain, with its own elevation source. |
| maplibre:projection   | [projection](https://maplibre.org/maplibre-style-spec/projection/)                 | The display projection, which is how a document asks for a globe. |
| maplibre:transition   | [transition](https://maplibre.org/maplibre-style-spec/transition/)                 | How paint property changes animate. |

Each takes the MapLibre style object of the same name, unchanged, so a
client writes what it already holds and reads it back without conversion.

### Layer object

| Field                      | Type   | Description |
| -------------------------- | ------ | ----------- |
| maplibre:paint-overrides   | object | MapLibre paint properties merged into **every** style layer this layer expands to, after the layer's `opacity` has been applied. |

`maplibre:paint-overrides` exists because the core forbids `style` where
a source delivers rendered imagery, which leaves a raster layer with no
way to say `raster-resampling: nearest`, `raster-hue-rotate` or
`raster-contrast`. Setting a `*-opacity` here overrides the multiplied
`opacity` rather than compounding with it.

### Terrain Object

| Field        | Type   | Description |
| ------------ | ------ | ----------- |
| source       | object | **REQUIRED.** A MapLibre [`raster-dem`](https://maplibre.org/maplibre-style-spec/sources/#raster-dem) source object, with `url` or `tiles`. |
| exaggeration | number | Default `1`. |

**Terrain affects the basemap only.** Whether, and how, overlay layers
drape over the terrain is renderer-defined and this extension does not
promise it. Measured across two implementations of the same document:
one makes every overlay *vanish* when terrain is enabled (not float —
vanish), the other draws overlays flat and visibly offset from the
draped basemap. A client applying terrain SHOULD report every overlay
layer as `approximated`. The same holds for `maplibre:projection:
globe`, which can break camera registration for a renderer compositing
overlays in its own canvas.

The elevation source is named here rather than referenced because the
core's closed source-type set has no digital-elevation member: a DEM is
not a layer anyone draws, and adding a `raster-dem` type to the core to
support one renderer's terrain would be the tail wagging the dog. If
terrain graduates into the core, the source type graduates with it.

## Notes

**There is no `maplibre:fog`.** Fog in the MapLibre style specification
is part of `sky` (`fog-color`, `fog-ground-blend`, `horizon-fog-blend`);
the standalone `fog` object is a Mapbox GL JS field with no MapLibre
equivalent. A `maplibre:fog` would have been a field named after another
renderer's spelling.

**Values may be expressions.** MapLibre style property values can be
expressions (`["interpolate", ...]`), including inside `sky` and `light`.
The schema does not constrain those property types for that reason;
validate the objects against the MapLibre style specification itself if
you need more.

**`maplibre:projection` is not the core `projection`.** The core field
is an authority code saying what CRS the map's content is in, and
defaults to `EPSG:3857`. This field is a MapLibre display projection and
is how a document asks to be shown on a globe. A document may carry
`"projection": "EPSG:3857"` and `"maplibre:projection": {"type":
"globe"}` at once, and that combination is the usual one.

**Stripping is safe.** A reader that ignores every `maplibre:` field gets
the same layers over the same basemap at the same view, drawn flat, lit
by MapLibre's defaults, with the renderer's own sky. Nothing here changes
what a core field means.

## Reference implementation

A branch of MapLibre GL JS implements the core rendering algorithm and
honours these fields: `applyMapDocument(map, documentOrUrl)`. See the
design note in that branch for what the mapping cost and what it could
not express.

## Example

[examples/maplibre-extension.map.json](../../examples/maplibre-extension.map.json)
— a globe with terrain, a styled sky, and a raster layer whose resampling
is pinned.
