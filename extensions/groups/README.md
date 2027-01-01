# Groups extension

- **Title:** Groups
- **Identifier:** `https://cholmes.github.io/cng-map-spec/extensions/groups/schema.json`
- **Field prefix:** none (defines the reserved `groups` (Map) and `group` (Layer) fields)
- **Scope:** Map Object, Layer Object
- **Status:** `official extension`, draft
- **JSON Schema:** [schema.json](schema.json)

Groups structure the layer switcher: nesting, and exclusive visibility
(a radio group of layers). They never change what is drawn or in what
order (render order is always the core `layers` array), which is
exactly why they can be an extension: a client without it shows a flat
switcher and the same map.

## Map Object

| Field  | Type                              | Description |
| ------ | --------------------------------- | ----------- |
| groups | \[[Group Object](#group-object)] | Layer groups, for layer-switcher structure and exclusive visibility. Switcher order follows this array. |

## Layer Object

| Field | Type   | Description |
| ----- | ------ | ----------- |
| group | string | `id` of a [Group Object](#group-object). A value matching no Group Object is ignored (the layer is ungrouped). Ignored on the basemap. |

## Group Object

| Field           | Type   | Description |
| --------------- | ------ | ----------- |
| id              | string | **REQUIRED.** Referenced by Layer `group`. |
| title           | string | Title for the layer switcher. |
| parent          | string | `id` of another Group Object, making this group its child. Absent means the group sits at the top level. A value matching no Group Object is ignored (the group is top-level). |
| visibility_mode | string | `"independent"` (default): layers toggle freely. `"exclusive"`: at most one layer in the group is visible. If more than one member is `visible` when the map loads, clients MUST show only the **last in `layers` order**. An exclusive group MAY have no visible layer (the user can turn the last one off). |

## Rules

- **Groups nest, through `parent`.** `groups` stays a flat array; the
  tree is the `parent` pointers read over it. Depth is unbounded. A
  cycle (a group reachable from itself through `parent`) makes the
  document **invalid**; clients MUST NOT follow one, and a client that
  finds one SHOULD treat the groups in it as top-level and report at map
  level rather than hang.
- **Depth changes nothing about drawing.** `layers` remains the single
  source of draw order at any tree depth: a group is switcher structure,
  never a render unit, and a group's members need not be contiguous in
  `layers`.
- The exclusive tie-break reads the same way the array does: last in
  `layers` order is **top-most on the map**, and therefore the **first
  row** of a top-first switcher. "The last one wins" and "the one the
  reader sees first" are the same layer.
- Toggling within an exclusive group is plain visibility. Whether a
  client expresses the result as `visible: false` on the members that
  are off or as group state of its own, the reader-visible state is
  identical, and a document re-saved either way is the same map. Clients
  MUST NOT treat group membership as a second, independent visibility
  axis.
- A layer hidden because an exclusive group gave the slot to another
  member reports the core status **`hidden-by-group`**, and SHOULD name
  that member. (The core defines the term; only documents with this
  extension produce it.)
- Clients build the switcher from `groups` order, then ungrouped layers
  in `layers` order.

The `parent` pointer was chosen over a dot-path name because a dot-path
overloads one string with both identity and position, so renaming a
group rewrites every descendant; the nesting itself is there because one
level does not hold a real layer tree (see the
[rationale](../../docs/rationale.md)).
