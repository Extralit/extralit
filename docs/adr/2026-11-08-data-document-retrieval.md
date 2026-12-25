---
status: accepted
date: 2026-11-08
decided: 2026-11-24
topic: data
supersedes: []
superseded_by:
revisit_when: "chunks are often longer than the embedding model's input, or the DuckDB Lance extension stops reading what pylance writes"
tags: [retrieval, docling, lance, duckdb, embeddings]
---

# How does an uploaded PDF become searchable text?

## Summary

In the context of searching the text of uploaded PDFs, facing parsed text that had no link back to its page, we chose one stored `DoclingDocument` per PDF as the source, with items, chunks and vectors derived from it in Lance and searched through DuckDB, over flat markdown without positions, to achieve results that point to a page region and an index that can be rebuilt, accepting that the pylance, DuckDB and extension versions must be upgraded together.

## Background

- The old pipeline produced markdown with no bounding boxes, so an extraction could not cite its source (#240).
- `DoclingDocument` provenance holds a page number, a box and a character span.
- A document's `metadata_` column is returned in full by the document list, so storing layout there would slow that endpoint.

## Goals

- G1 (must): every search hit names its page and layout items.
- G2 (must): everything except the stored `DoclingDocument` can be rebuilt from it.
- G3: parsing a document again does not embed unchanged text again.
- G4: search works without an embedding model.
- G5: filters apply before the top results are chosen.

## Approaches

### A. Status quo: markdown text

- G1 (must): − no positions, so this approach is out
- G2 (must): 0 nothing was derived from it
- G3: − no chunks
- G4: − no search over PDF text
- G5: − the same
- Reversible: yes

### B. Stored `DoclingDocument`, derived Lance tables, DuckDB search (chosen)

- G1 (must): + chunks keep page and item references
- G2 (must): + the layout and chunk jobs rebuild both tables
- G3: + chunk ids come from the text, so unchanged chunks keep their vectors
- G4: + full-text search runs alone when no model is set
- G5: + both searches filter first
- Reversible: yes, the tables can be dropped

Why DuckDB's Lance extension was chosen over the LanceDB client is not recorded.

## Decision

B, in #240 and #336 to #339.

```
analysis job  -> documents/{id}/1.pdf
layout job    -> documents/{id}/1.docling.json, then layout/items.lance
chunk job     -> layout/chunks.lance
embed job     -> fills the model's vector column (only when a model is set)
```

- **The analysis, layout and chunk jobs are queued together**, and each runs even if the one before fails. A failed analysis still leaves a usable PDF, and a job waiting on a failed one would otherwise never finish. The chunk job queues the embed job once it has stored the chunks.
- **Finding stale data:** items and chunks store the hash of the `1.docling.json` they came from. `retrieval backfill` compares the file's hash with the chunks only, and queues a chunk job where they differ. Search does not check them.
- **One chunk per layout item**, never split; the embedding model cuts off long text. The reason is not recorded.
- **Chunk ids come from the document id and text**, not the headings above. A changed heading therefore keeps the old vector.
- **One vector column per model**, empty until filled. A model whose dimensions differ from its column is rejected.
- **Search** runs a full-text and a vector query and merges the ranks in SQL. The extension's own `lance_hybrid_search` is not used: it takes one dataset and has no filter.
- **`type` must stay a plain string column.** The extension crashes on dictionary-encoded columns.
- **Embedding has its own queue**, so the number of embed workers limits calls to the provider.

Consequences accepted:

- A deployment without a worker on the `embed` queue never fills vectors. The compose files have one. On 2026-12-25 the Helm chart and the Hugging Face Space did not.
- Between a new layout and its chunk job, a chunk's item references can point at the wrong items.
- CI does not run the test that checks DuckDB can read pylance's vector index. It must be run by hand on upgrades.

Settings and the backfill command are in the [server configuration reference](../../extralit/docs/reference/extralit-server/configuration.md#document-search). Parser choice is in [2026-12-22-arch-pdf-parser-strategy](2026-12-22-arch-pdf-parser-strategy.md).

## References

- [#240](https://github.com/Extralit/extralit/pull/240) `DoclingDocument`, [#337](https://github.com/Extralit/extralit/pull/337) layout job and file names, [#338](https://github.com/Extralit/extralit/pull/338) chunks, [#339](https://github.com/Extralit/extralit/pull/339) embedding and search
