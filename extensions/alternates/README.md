# Alternates extension

- **Title:** Alternate deliveries
- **Identifier:** `https://cholmes.github.io/cng-map-spec/extensions/alternates/schema.json`
- **Field prefix:** none (defines the reserved `alternates` and `purpose` (Source) fields)
- **Scope:** Source Object
- **Status:** `official extension`, draft
- **JSON Schema:** [schema.json](schema.json)

The same data is often reachable more than one way: a PMTiles archive
on object storage and a tile service serving the same tiles as XYZ, or
a COG and a tiling service that renders it. A Layer still has exactly
one `source` (the canonical one, which provenance and catalog links
refer to), and under this extension that source MAY list `alternates`:
other deliveries of the same data, in the author's order of preference
after the containing source.

A client without this extension ignores `alternates` and reads the
canonical source, which is why the canonical one should be the delivery
the author most wants read.

## Source Object

| Field      | Type                | Description |
| ---------- | ------------------- | ----------- |
| alternates | \[Source Object]    | Other deliveries of the same data, in the author's order of preference after the containing source. Entries MUST NOT carry `alternates` of their own. |
| purpose    | string              | Why this delivery exists: `primary` \| `faster` \| `fallback` \| `lower-fidelity` \| `rendered`. On the containing source it is `primary` by definition. |

## Rules

- Every entry MUST deliver the same content as the containing source.
  For vector data: the same features and the same source-layer names,
  so the Layer's `style` and `source_layers` apply to whichever
  delivery is used. For raster data: the same pixels, **or a rendering
  of them**. A tile service drawing a Zarr store or a COG is a valid
  alternate even though it serves finished pixels rather than the
  data. Such an entry SHOULD declare `purpose: "rendered"`, which is
  what tells a client it is looking at a picture of the data rather than
  the data. A client cannot verify any of this; a stale alternate fails
  like any wrong source, so editors are the ones responsible for
  keeping entries true.
- Every entry MUST state its data class where its type has a marker: an
  `xyz` alternate of vector data MUST carry `format: "mvt"`, and
  `pmtiles`/`tilejson`/`ogc-tiles` alternates MUST carry `data_type`
  (as all sources of those types must). A client otherwise guesses, and
  a wrong guess draws nothing.
- **Style binding keys on the chosen delivery.** `data_type` and
  `source_layers` are read from the delivery the client actually renders,
  not from the canonical source: an alternate can add a `source_layers`
  the canonical source never had (a `geoparquet` with a `pmtiles`
  alternate), or flip which code path draws the layer.
- Entries SHOULD carry `size`. It is the only ground a document gives a
  client for reordering: "a later supported entry that serves it better"
  is otherwise the client's taste against the author's order, and two
  clients reorder differently. A publisher who wants a delivery
  preferred should put it first *and* make the cost visible.
- Entries MAY carry **`purpose`**, a closed enum saying *why* the entry
  exists. The containing source is `primary` by definition and need not
  spell it.

  | `purpose` | Meaning |
  | --------- | ------- |
  | `primary` | The canonical delivery. Implicit on the containing source. |
  | `faster` | The same content, cheaper or closer. Pair it with `size`. |
  | `fallback` | For environments that cannot read the ones before it. |
  | `lower-fidelity` | Less of the data: coarser tiles, dropped attributes, a decimated geometry. |
  | `rendered` | A *rendering* of the data rather than the data — a tile service drawing a Zarr store or a COG. |

  Entries are ordered by author preference, but order alone cannot
  distinguish "faster", "the only one this environment reads" and
  "a cheaper thing that loses the map", so clients were left scoring by
  source type, a guess about intent. **Choice SHOULD weigh `purpose`**:
  a client SHOULD NOT prefer a `lower-fidelity` or `rendered` entry over
  a `primary` it can read natively unless its own capabilities force it,
  and when it does take one it SHOULD report the layer `approximated`
  naming the purpose. `size` answers only "faster"; these are the cases
  that change what the reader sees.
- For raster data whose portrayal lives on the source (e.g. a `cog` with
  render parameters), an alternate SHOULD produce the same visual
  result, e.g. a tile service that applies those same parameters.
- **Choice.** Clients walk the containing source first, then
  `alternates` in order, and pick the delivery to attempt. Choice is a
  pure function of the document and the client's capabilities: no byte
  is fetched to make it. **"Support" is not binary**: a client SHOULD
  take the first delivery it renders *natively*, skipping ones it could
  only degrade. Worked example: given a vector `pmtiles` source with an
  `xyz` (`format: "mvt"`) alternate, a desktop client whose only PMTiles
  path is an untiled feature dump SHOULD take the `xyz` entry, even
  though it technically "supports" PMTiles. A client MUST render at most
  one delivery per layer, and SHOULD report when the rendered delivery
  is not the canonical source.
- **Failover.** When the chosen delivery errors at load time (404,
  CORS, a corrupt archive), a client SHOULD try the next viable
  delivery. Failover is a separate mechanism from choice (it unwinds a
  partly-built layer rather than reading a document), and a client MAY
  implement choice without it. A client that does not fail over MUST
  still report the layer `failed` with the error, and MUST NOT silently
  drop it.
- Editors that rewrite a source (e.g. a fork pointing at a copy) MUST
  drop or re-verify `alternates` rather than carry them blindly.

## Out-of-band discovery

Clients MAY *discover* additional deliveries out of band, e.g. by
looking a source's `href` up in a tile service's index (such as
`tiles.portolan-sdi.org`, whose hashed `/lookup/{prefix}.json` shards
join a tileset's `source_url` to its tile endpoints), and treat what
they find as if it were listed in `alternates`. Discovered deliveries
rank after the document's own entries; clients SHOULD look up only
layers they would otherwise skip or degrade (not turn every map into
N third-party requests) and SHOULD say when they use a discovered
delivery. The join key is the `href` as the document spells it;
services index known spellings of the same object (e.g. the
`s3://bucket/key` and gateway-URL forms), and clients MAY try the
spellings they know. A discovered *raster preset* bakes its own
rendering and so cannot promise the canonical source's render
parameters: clients SHOULD treat it as an approximation and say so.
Editors SHOULD write discovered deliveries into `alternates` on save,
so the next client gets them without the lookup; a written-back entry
is a plain Source Object, indistinguishable from an authored one,
which is why re-verification on edit is a MUST above.
