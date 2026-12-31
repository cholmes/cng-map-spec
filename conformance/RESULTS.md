# Results

Where the suite has been run, what passed, and what it found. A client is
never changed to make this suite pass: a legitimate failure is recorded
here, and a case that turns out to encode a wrong reading of the spec is
fixed in the fixture instead.

Last run: 2026-12-31, against 29 cases.

| Client | Cases | Passed | Failed | Checks skipped by tag |
| ------ | ----: | -----: | -----: | --------------------: |
| `maplibre-gl-js` (`cng-map` branch), `src/map_document/conformance.test.ts` | 29 | 29 | 0 | 4 |
| `cng-map-remix`, `packages/map-doc/test/conformance.test.ts` | 29 | 29 | 0 | 9 |

Both suites are green, and both were mutation-checked: deliberately wrong
expectations were planted in ten cases (maplibre) and seventeen (remix), and
every check that asserts something the client could get wrong failed as it
should. A green run here means the checks ran, not that they were absent.

## Tags each client claims

| Tag | maplibre-gl-js | cng-map-remix |
| --- | --- | --- |
| `gl-style-clients` | yes | yes |
| `whole-style-clients` | yes | yes (the runner splices overlays at `labelBoundary`) |
| `interleaving-clients` | yes | yes |
| `nested-stylesheet-clients` | yes | no |
| `flat-stylesheet-clients` | no | yes |
| `camera-bbox-clients` | yes | no |
| `limit-enforcing-clients` | yes | yes |
| `legacy-alias-clients` | yes | yes |
| `header-reading-clients` | no | no |
| `display-only-clients` | no | no |
| `validating-clients` | no | no |
| `non-wms-clients` | yes | yes |

## Findings

Nothing in this run was a conformance failure. Four things are worth
recording anyway, three about the clients and one about the suite.

### 1. Neither client cross-checks `data_type` against a source's own header

`source-data-type-mismatch` is the one case no client exercises. Both
declined the `header-reading-clients` tag, honestly: neither has a code path
that compares a declared `data_type` with a TileJSON's `vector_layers`.

- **maplibre-gl-js**: `mergeMapDocument` is pure and reads no source. Its
  fetching wrapper fetches stylesheets, not TileJSON documents, so there is
  nothing to compare against.
- **cng-map-remix**: `packages/map-doc` never fetches at all; the caller
  supplies an already-parsed stylesheet. There is no function to drive.

Both therefore honour the declaration unconditionally, which is the failure
mode [`data_type`](../README.md#data_type) warns about — "a wrong value
typically draws nothing, silently". The case stays in the suite as the thing
to build against; it is a capability gap, not a bug in either client.

### 2. `cng-map-remix` takes the layer outcome as input, so a runner supplies it

`layerState(plan, entry, outcome)` reports a status; it does not probe. The
decisions this suite is about — does this client read a `local` source, which
delivery can it render, is there anything to default a tiled source to — live
in the application, not in `packages/map-doc`. The runner therefore carries
about thirty lines of capability model (`outcomeFor`) that in remix proper
sits in `apps/remix`. The statuses it then asserts are the library's, but
the inputs are the runner's, and a reader of the green result should know
which half was tested.

### 3. `maplibre-style-overlay` passes on remix by the architectural route

`packages/map-doc` has no stylesheet-embedding path, so the runner declares
`flat-stylesheet-clients` and the case asserts `skipped` — which the spec
explicitly allows ("this is architectural, not a bug"). The namespacing and
background-dropping rules are therefore checked on maplibre only. remix does
embed stylesheets in `apps/remix`, outside this package's reach.

### 4. Two of the seven status terms are unreachable by a network-free suite

`loading` and `failed` are facts about a fetch in flight and a server that
answered badly. Every case here is decided as a pure function of the
document, by design — which means the suite cannot see failover, cannot see
a 404 reported as `failed` rather than `skipped`, and cannot catch a client
that collapsed the two. That distinction is one of the vocabulary's load
bearing ones ("one is a fact about the client and the other a fact about the
server"), and a second suite with a local HTTP server would be needed to
reach it. Worth saying plainly rather than letting a green run imply the
vocabulary is fully covered.

## Where a fixture is deliberately loose

- **`view-default-world`** asserts only that the camera is roughly the whole
  world, because that is all the spec says. The two clients differ inside
  that tolerance — remix opens at `0, 20` and maplibre at `0, 0` — and both
  are conforming. Pinning either centre would have made the suite enforce an
  implementation rather than the spec.

Two runner bugs were fixed during the first run, and are not findings about
any client: the
`style_layer_immediately_before` check compared style layers by object
identity, which fails for a client that builds its style layers twice, and
now compares by id.
