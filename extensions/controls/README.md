# Controls extension

- **Title:** Controls
- **Identifier:** `https://cholmes.github.io/cng-map-spec/extensions/controls/schema.json`
- **Field prefix:** `controls:` for chrome; also defines the reserved `interaction` (Map) field
- **Scope:** Map Object
- **Status:** `official extension`, draft (the chrome part is a stub and non-normative)
- **JSON Schema:** [schema.json](schema.json)

How the reader's input moves the camera, and which UI controls a viewer
puts around the map. The first half is normative; the second is a stub.

## Interaction

### Map Object

| Field       | Type                                        | Description |
| ----------- | ------------------------------------------- | ----------- |
| interaction | [Interaction Object](#interaction-object) | Which input gestures move the camera. |

### Interaction Object

Every field is a boolean and every default is `true`.

| Field        | Description |
| ------------ | ----------- |
| scroll_zoom  | The scroll wheel (or trackpad) zooms. |
| drag_pan     | Dragging pans. |
| drag_rotate  | Dragging with the secondary button (or modifier) changes `bearing` and `pitch`. |
| touch_zoom   | Pinch zooms. |
| touch_rotate | Two-finger twist rotates. |
| keyboard     | Arrow and `+`/`-` keys move the camera. |

`scroll_zoom` is the field that earns the object: scroll capture is the
bug every embedder of a map hits, and the author of an embedded map is
the one who knows whether the page scrolls or the map does. A client
honouring embedding SHOULD respect these fields; one that cannot MAY
ignore them, reporting `approximated` at map level. A client without
this extension ignores `interaction` entirely (the unknown-fields rule)
and offers its own gestures, which is the same map with different
manners.

## Chrome (stub)

This part will cover application chrome: which UI controls a viewer
puts around the map, such as zoom buttons, scale bar, north arrow,
geolocate, fullscreen, attribution placement, a layer switcher, a
legend panel, export and measurement tools.

It exists as an extension because every portal format carries controls
in the same file as the layers (Origo's 24, Masterportal's 30-plus,
EOX, map0), so a `.map.json` opened in Masterportal would have no tools
at all, and that is a real cost. It is nonetheless out of the core
because controls are chrome, not map: they describe the application
around the document rather than what is drawn, they differ per client in
ways no enum survives, and the road that starts with "a toggle for the
scale bar" ends at ArcGIS's `formSignatureInput`. A document should
reopen as the same map in a viewer that offers an entirely different set
of buttons. A gesture is not a button, which is why `interaction` above
is normative while this part waits.

Sketch only, to show the intended shape (**non-normative**, field names
not fixed):

```json
"controls:controls": { "zoom": true, "scale_bar": true, "geolocate": false }
```

Open questions before anything is defined: whether the value is a
boolean map, a list of control ids, or per-control objects with
placement; whether placement belongs in a document at all; and whether a
client SHOULD be permitted to ignore a `false` when the control is
non-optional in its own UI.
