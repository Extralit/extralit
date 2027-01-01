---
status: accepted
date: 2026-07-26
decided: 2026-08-05
topic: data
supersedes: []
superseded_by:
revisit_when: "a published dataset must gain columns, or records must be tied to the schema version they were written under"
tags: [datasets, schemas, records, pandera]
---

# How are extraction schemas and their records stored?

## Summary

In the context of schema-driven extraction built on an annotation platform, facing a parallel `/api/v2` stack that mostly restated v1, we chose to make an extraction project a v1 `Dataset` with versioned schema bodies over keeping separate schema, record, question and response tables, to achieve one data model, one policy tree and one API, accepting that databases migrated before the change must be rebuilt.

## Background

- Five PRs (#219, #227, #228, #229, #233) built extraction as its own `/api/v2`: 6 tables and 26 endpoints, with separate policies, validators and frontend tree.
- `Schema` and `Dataset` were both workspace-scoped, uniquely named resources with a draft/published lifecycle, owning questions and records. The v2 response and suggestion tables matched v1's column for column (#236).
- v1 had no home for one thing: the versioned Pandera body in object storage.
- Records in the v2 tree could never reach `completed`, because submitting a response did not update record status.

## Goals

- G1 (must): schema bodies are versioned, and a published version never changes.
- G2: one table, policy and endpoint per concept.
- G3: submitting a response updates the record's status.

## Approaches

### A. Status quo: parallel `/api/v2` tree

- G1 (must): + `schema_versions` rows point at bodies in object storage
- G2: − every concept existed twice
- G3: − record status was never updated
- Reversible: yes

The original plan was to migrate v1 data into v2 and retire v1. No migrator was built.

### B. Fold v2 into v1 (chosen)

- G1 (must): + `schema_versions` is kept and belongs to `datasets`
- G2: + 22 of the 26 endpoints map to existing v1 endpoints; four new ones carry the rest
- G3: + v1 already did this
- Reversible: no, the migration removes four earlier revisions

## Decision

B, in #236. How it works:

- **Schema versions.** `schema_versions` holds the version number, object key, etag, checksum and parent version. `Dataset.current_schema_version_id` points at the latest. The body is stored at `schemas/{dataset_id}/v{n}-{checksum}.json` in the workspace's storage, so two publishes never write to the same file unless the content is the same. Versions published before #437 keep `v{n}.json`; always read the key from `object_key`. Why the body is in object storage and not in the database is not recorded.
- **Columns are `Field` rows** of type `column`, written when a version is published, so `fields` is the only list of columns.
- **Column values are not validated** on write, because "a column is an ingestion input, not an annotator answer" (#236). Undeclared field names are still rejected. The earlier design validated records with Pandera.
- **Review widget settings** are sent beside the body, because Pandera's `to_json` drops column metadata.
- **Every question type except span can bind to columns** through the optional `settings["columns"]`: one or more for table, exactly one for the others. #236 allowed only text and table; #438 added rating, label, multi-label and ranking (see the known gaps below).
- **`Record.reference`** is an indexed string that joins records across datasets. It is not a foreign key, because a reference may have no document row yet. It is not normalized, so two spellings of a DOI are two references.
- **Suggestions and responses stay separate from record fields.** Folding a suggestion into the record would lose its score and agent. A user has one response per record, holding all their answers.
- **Records do not store a schema version.** In v2 they did, and deleting a version deleted its records.

Lifecycle: create the dataset, publish a schema version, add questions, publish the dataset, then add records. Only `PUT /datasets/{id}/publish` makes a dataset ready and creates its search index.

A new version is rejected if it:

- reuses the name of an annotation field, which would silently stop that field being validated;
- changes a column's dtype;
- adds a column once the dataset is ready, because the search index mapping is strict and the next record write would fail.

Consequences accepted:

- A published annotation dataset cannot become schema-backed.
- A column removed in a later version keeps its `Field` row.
- The lock that allocates version numbers works on PostgreSQL only. On SQLite, when two publishes pick the same number, one fails and must be sent again.
- The UI still says "Schema" and uses `/schemas` routes. The name was chosen to avoid two things called "Dataset" while v1 and v2 coexisted. Whether to keep it is not recorded.
- `/schemas/{id}` reads records through endpoints limited to owners and workspace admins, so annotators get a 403 there. This is a known gap from #236, not a decision.
- Span questions have no `columns` setting. If a request sends one, the API accepts it and drops the binding without an error, even when the column does not exist. The v2 design let every type except span bind to one column, and span was deferred there. Before #438, rating, label, multi-label and ranking bindings were dropped the same way, and those must be sent again. Why #236 kept only text and table is not recorded.
- Deleting a column field on a draft dataset does not clear or reject question bindings to it, and publishing the dataset does not check them.

## References

- [#236](https://github.com/Extralit/extralit/pull/236) the fold, [#244](https://github.com/Extralit/extralit/pull/244) version identity without S3 versioning, [#438](https://github.com/Extralit/extralit/pull/438) column bindings for four more question types
- [#219](https://github.com/Extralit/extralit/pull/219), [#227](https://github.com/Extralit/extralit/pull/227), [#229](https://github.com/Extralit/extralit/pull/229) the replaced v2 tables
- [2026-12-27-arch-schema-record-orchestration](2026-12-27-arch-schema-record-orchestration.md) what creates records, and the entry schema they start from
