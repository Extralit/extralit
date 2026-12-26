---
status: proposed
date: 2026-12-22
decided:
topic: data
supersedes: []
superseded_by:
revisit_when: "a Lance namespace server cannot give clients access to the corpus storage"
tags: [corpus, lance, retrieval]
---

# How does an instance search an external Lance corpus next to its own tables?

## Summary

In the context of instances that keep PDFs, layout and chunks in their own S3 store, facing full-text corpora that could be read as Lance datasets in object storage, we chose TBD (leaning: federated read, where the instance queries the corpus directly next to its own tables) over copying corpus rows into the instance's store or sending searches to a remote service, to achieve retrieval on the instance with no user data leaving it, accepting two separate queries until one engine can search both stores.

## Background

- An instance stores each workspace's PDFs and Lance tables (layout items, chunks, embeddings) in S3 or MinIO. Hybrid search runs in the server through DuckDB's Lance extension.
- An external corpus may be updated in place rather than published as snapshots.
- A Lance namespace server can tell a client where a table lives.
- The server aims to run retrieval in the user's own deployment as much as possible, and to keep user data there.

## Goals

- G1 (must): user documents and data derived from them stay in the instance's own storage.
- G2: retrieval queries run on the instance, not on a remote service.
- G3: an instance sees corpus updates without a sync step.
- G4: one search can cover the user's papers and the corpus together.

## Non-goals

- Sending user extractions back into a corpus.
- Which embedding model a corpus uses.

## Approaches

### A. Federated read

- G1 (must): + the instance only reads from the corpus; nothing is written to it
- G2: + the worker runs the query against the corpus storage itself
- G3: + every query reads the current corpus version
- G4: 0 two separate queries at first; a combined query needs one engine session that can read both stores, and for vectors a shared embedding model
- Reversible: yes, the instance holds no corpus data

The instance registers the corpus namespace as a read-only source. A worker asks the namespace server where a corpus table lives and receives storage credentials, then reads object storage directly. Importing a paper by DOI can reuse the corpus's parsed text instead of running OCR. An instance can record the corpus version a search ran against, which makes a literature search reproducible.

### B. Copy on import

- G1 (must): + copies land in the instance's store
- G2: + all queries are local afterwards
- G3: − copies go stale as the corpus updates
- G4: + both live in one store
- Reversible: partly, copies stay in the instance's storage

### C. Remote search service

- G1 (must): + documents stay on the instance, but search terms reach the service
- G2: − the service runs every query
- G3: + the service always reads the current corpus
- G4: − the service cannot see the instance's tables
- Reversible: yes

### D. Status quo: no integration

- G1 (must): + nothing changes
- G2: + local only
- G3: − the corpus is unreachable from instances
- G4: − the user's papers only
- Reversible: yes

## Decision

Not decided yet. Leaning as of 2026-12-22: A, federated read. It is the only approach with no `−`, and it matches the aim of running retrieval on the instance.

Future direction, in place of copying (B): have the query engine search the instance's store and the corpus as one combined dataset, through LanceDB with DataFusion or DuckDB, so G4 is met without duplicating corpus rows.

Consequences to accept if A is chosen:

- A combined vector search needs the corpus and the instance to use the same embedding model. A small model that the worker can run locally (e.g. `minishlab/blink-8M`) would let an instance search the corpus without a model API.
- Two things are unverified and must be checked before building: whether the Lance namespace REST server issues storage credentials, and whether one engine session can query tables from two namespaces together. The namespace overview page does not say (lance.org/format/namespace, read 2026-12).

## References

- Lance namespace spec: https://lance.org/format/namespace
