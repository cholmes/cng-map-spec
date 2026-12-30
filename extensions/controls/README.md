# Controls extension (stub)

- **Title:** Controls
- **Identifier:** `https://cholmes.github.io/cng-map-spec/extensions/controls/v0.1.0/schema.json`
- **Field prefix:** `controls:`
- **Scope:** Map
- **Status:** `draft extension` — stub, nothing here is normative
- **JSON Schema:** not yet published

This extension will cover application chrome: which UI controls a viewer
puts around the map — zoom buttons, scale bar, north arrow, geolocate,
fullscreen, attribution placement, a layer switcher, a legend panel,
export and measurement tools.

It exists as an extension because every portal format carries controls
in the same file as the layers — Origo's 24, Masterportal's 30-plus,
EOX, map0 — so a `.map.json` opened in Masterportal would have no tools
at all, and that is a real cost. It is nonetheless out of the core
because controls are chrome, not map: they describe the application
around the document rather than what is drawn, they differ per client in
ways no enum survives, and the road that starts with "a toggle for the
scale bar" ends at ArcGIS's `formSignatureInput`. A document should
reopen as the same map in a viewer that offers an entirely different set
of buttons.

The sibling decision split the question. **`interaction` is in the
core** — six booleans about how the reader moves the camera (`drag_pan`,
`scroll_zoom` and the rest), which is the same subject as `view` and
`extent`, and `scroll_zoom` alone justifies the field because scroll
capture is a bug every embedder hits. **`controls` stays here**, because
a button is not a gesture.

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
