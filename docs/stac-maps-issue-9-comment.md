This issue started as styles feedback, but PR #10 is tangled up with the bigger question from #8 and #11, so I'm putting the resolution here rather than splitting it three ways.

Where I've landed, after the #8/#11 back-and-forth: the right answer isn't "link to any external map format" (what #11 asks about) and it isn't "only ever inline in one STAC object" either. It's one object model with two reference modes — inline (what this extension already is: `asset`/`link`/`render` keys) and standalone (the same model, with direct URLs, for maps that aren't any one STAC object's own content). I built that out as a small independent spec, [cng-map-spec](https://github.com/cholmes/cng-map-spec), with this extension as its inline profile rather than a competitor.

To actually test it rather than just write it, I've put together seven prototype implementations: a MapLibre fork that renders the document directly, a QGIS plugin, two web apps, deck.gl and OpenLayers renderers (in progress), and a couple of interop studies checking the same document opens consistently across them. All prototypes, not production — load-bearing enough to show me where the spec breaks.

On the objections raised here, by name rather than by person — they're all good objections, and I'd rather answer them than argue with who raised them:

**Keys survive copies, URLs don't.** The strongest argument in #8, and I didn't have a real answer to it until I separated the two modes. Inline mode keeps exactly this — nothing changes. Standalone mode is only for the case where there's no containing STAC document to hold the keys in the first place (a maps tree, a map creator, forking across catalogs). I don't think this argues against a standalone spec existing — I think it argues against *conflating* the two, which the current "link to any external format" framing in #11 does and the two-mode model doesn't.

**Multi-format escape hatches.** The #9 discussion was already heading this way on styles — one encoding over "any stylesheet by media type." cng-map does the same at the map level: one closed source-type enum, MapLibre as the only style encoding, no "link to a map of unspecified type." Same discipline, one level up — I think it's the actual fix for #11, not an allowance for more formats.

**Resolution vs. zoom.** Unchanged — cng-map uses zoom levels, a real, acknowledged divergence from this extension's resolution ranges, not something I'm asking the extension to drop. I wrote the conversion formula both directions (in the longer proposal) because documents will cross this boundary often enough that it should be precise, including a boundary-inclusivity wrinkle neither spec states today.

**Scope discipline.** cng-map has groups, legends, popups, and a couple of other things this extension doesn't. I'm not proposing those get pulled in — the render 3.0 lesson about fields creeping in and having to come back out applies here too. They stay documented in cng-map-spec and cross-referenced, not duplicated into this schema.

One concrete point of actual convergence: PR #10's four-key rule (`layers`/`sprite`/`glyphs`/`font-faces`) is already in cng-map, independently, verbatim. If PR #10 merges, that part needs no reconciliation at all.

Suggested next steps here: merge PR #10 as-is. Treat cng-map-spec's inline profile as the answer to #11's "what format" question, so #11 can close without an any-format escape hatch. I've also written a full field-by-field mapping (current extension ↔ cng-map, the resolution/zoom conversion, migration notes for both existing examples) and I'm happy to post it as a follow-up issue or PR — pick it apart rather than take it as settled.
