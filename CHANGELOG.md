# Changelog

## Unreleased

- `source.alternates`: promoted from Known gaps into the core Source
  Object — other deliveries of the same data, ordered by preference
  (driven by three independent clients needing the tile-service
  fallback, QGIS most of all: it has no PMTiles vector path).
- `thumbnail` on the Map Object: optional preview image (URL or data
  URI); was previously only a link rel mention.
- Legend Object aligned with the Portolan legends proposal
  (portolan-spec#340): `field`, symbol `opacity`/`outline_width`.

## 0.1.0 — 2026-12-30

Initial prototype: Map/Layer/Source/Style/Group/Legend/Popup objects,
JSON Schema, examples, maps-catalog best practice, STAC inline profile
sketch. Drafted from the stac-extensions/maps discussion (#8, #9, #11)
and a prior-art survey (see docs/).
