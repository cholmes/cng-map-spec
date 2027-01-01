# Provenance extension

- **Title:** Provenance
- **Identifier:** `https://cholmes.github.io/cng-map-spec/extensions/provenance/schema.json`
- **Field prefix:** none (defines the reserved `provenance` (Layer) field and the `derived_from` and `uses` link relations)
- **Scope:** Layer Object, Link Object
- **Status:** `official extension`, draft
- **JSON Schema:** [schema.json](schema.json)

Lineage: which catalog records a map's layers came from, and which map
this map was forked from. Clients never need any of it to render; it
exists for attribution, freshness (re-resolving a moved asset), and
crawlers building a lineage graph. That is what makes it an extension: a
map stripped of provenance is the same picture.

## Layer Object

| Field      | Type                                      | Description |
| ---------- | ----------------------------------------- | ----------- |
| provenance | [Provenance Object](#provenance-object) | Catalog provenance: the STAC Item/Collection this layer's source came from. |

### Provenance Object

| Field | Type   | Description |
| ----- | ------ | ----------- |
| href  | string | **REQUIRED.** URL of a STAC Item or Collection (or another catalog record). |
| type  | string | Media type of the record, e.g. `application/geo+json`. |
| asset | string | The asset key within the record that `source.href` was taken from. |

## Link relations

These use the core Link Object (`href`, `rel`, `type`, `title`).
`derived_from` is shared with STAC; `uses` is **coined by this spec**,
not IANA-registered.

| rel            | Meaning |
| -------------- | ------- |
| `derived_from` | The map document this map was forked from. Publishers SHOULD set `type` so crawlers don't mistake the target for a STAC Item. |
| `uses`         | A dataset (STAC Item/Collection or other record) used by this map. Publishers SHOULD include one per distinct `provenance.href`, with `type` set. |

## Forks

- **Forks record the parent.** A client that forks a map SHOULD write a
  `derived_from` link to the parent document whenever the parent's URL
  is known, which it is in the ordinary case, because the document was
  opened from one. Lineage is cheap to write at the moment of the fork
  and unrecoverable afterwards.
- **Forks drop the thumbnail.** A fork inherits the core `thumbnail`
  from its parent, so until it is saved its card shows a picture of a
  map that no longer exists, including layers the forker removed. A
  client that forks a map SHOULD drop `thumbnail` or regenerate it, and
  MUST NOT carry it over as the fork's own.
- Forking also obliges re-verifying `alternates`
  ([alternates extension](../alternates)) and absolutizing relative
  references (core general rules).

## In a maps catalog

The core's maps-catalog best practice asks the STAC Item publishing a
map to mirror the map's `derived_from`/`uses` links (with `type` set),
so lineage is visible to STAC tooling without fetching the map document.
