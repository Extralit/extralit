---
status: accepted
date: 2026-07-26
decided: 2026-08-05
topic: data
supersedes: []
superseded_by:
revisit_when: "LanceDB is implemented as a `SearchEngine` and can replace Elasticsearch/OpenSearch for records"
tags: [search, elasticsearch, lancedb]
---

# Which engine searches records?

## Summary

In the context of records that must be searchable by content, response status and suggestion, facing a second LanceDB index that could drift from Postgres without a signal, we chose the existing Elasticsearch/OpenSearch engine over a separate LanceDB search path, to achieve exact totals and one search path, accepting that Elasticsearch or OpenSearch stays a required service.

## Background

- #228 added a LanceDB index for v2 records, updated after each write on a best-effort basis: sync errors were logged and swallowed.
- Ids that no longer existed in Postgres were skipped when results were loaded, so totals were approximate.
- Responses and suggestions never reached that index.
- The original aim was for LanceDB to replace Elasticsearch.

## Goals

- G1: search totals are exact.
- G2: records can be filtered by response status and suggestion.
- G3: an index that has drifted can be repaired.
- G4: one search path in the API.

## Approaches

### A. Separate LanceDB index for extraction records

- G1: − totals were approximate
- G2: − responses and suggestions were not indexed
- G3: 0 an index rebuild existed, but drift gave no signal
- G4: − a second path beside v1 search
- Reversible: yes

### B. The v1 search engine (chosen)

- G1: + the engine returns the total
- G2: + v1 already indexes both
- G3: + the `search-engine reindex` command
- G4: + the same endpoints as annotation datasets
- Reversible: yes

## Decision

B, in #236. Schema columns are mapped to Elasticsearch types and indexed with the rest of the record.

The LanceDB engine stays in the server's `index` package but nothing calls it. It is kept so that LanceDB can later be registered as another `SearchEngine`. Do not delete it as dead code, and do not build a second search path beside the first. `EXTRALIT_LANCEDB_URI` is read only by this unused engine.

Search over PDF text is separate: see [2026-11-08-data-document-retrieval](2026-11-08-data-document-retrieval.md).

## References

- [#228](https://github.com/Extralit/extralit/pull/228) LanceDB index, [#236](https://github.com/Extralit/extralit/pull/236) return to the v1 engine
