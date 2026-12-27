---
status: accepted
date: 2026-12-27
decided: 2026-12-27
topic: arch
supersedes: []
superseded_by:
revisit_when: "records must appear within seconds, or a workspace has so many references that checking them each minute is slow"
tags: [schemas, records, jobs, orchestration]
---

# What creates records from schemas, and hands them to the extraction agent?

## Summary

In the context of an agent that fills in records from papers, facing no process that creates those records, we chose a scheduled check that works out from the database which records are due over adding a task on each change, to achieve records created in order and under the schemas' conditions whatever caused the change, accepting a delay of up to one interval per level of schemas.

## What the extraction agent needs from this

**The agent's contract:** given a list of record ids, read the chunks of each record's reference and write suggestions with citations. It works in the order given, can safely run twice on the same record, and reports for each one: written, found nothing, or failed.

**It can be built now.** Nothing in this decision blocks it. Records made through the API are enough to develop against. Chunk search by reference, question settings and suggestion upserts exist. A suggestion has no place for citations yet; adding one is part of the agent's work.

**This decision covers what comes before:** what creates records, in what order, under which conditions, and what calls the agent with their ids.

## Background

- No job creates records. They come from API clients or an import.
- A document belongs to a workspace, not a dataset.
- The server stores no link between schemas.
- A reference has at most one record per schema dataset ([glossary](../../GLOSSARY.md)), but nothing enforces it.
- The server rejects a record with no field values.
- Jobs run on RQ and exist only in Redis. A job can run twice after a worker crash.

## Assumptions

The decision rests on these rules. None of them is in the code yet.

- **Entry schema.** A workspace that extracts data has one. It requires `reference` and `selected`. This changes the [data model](2026-07-26-data-extraction-data-model.md) rule that columns are never required; the rest of that record stands.
- **Selection.** `selected` is a yes/no question that a person answers. The time of the answer sets the order.
- **Order.** Document jobs, then the entry record once the chunks exist, then child records. Work starts in selection order among references that are ready; a slow document does not hold up the rest.
- **Links.** A table links parent and child datasets, with an optional condition. All parents must be satisfied.
- **Conditions.** `selected` counts only when a person submitted it. Other conditions read the response, else the suggestion. A child is never deleted when its condition stops holding; it gets no new work.
- **One record.** A database constraint enforces it. An upsert on an existing reference updates its record. Existing duplicates are reported, not merged.
- **Failures.** A step is tried three times, then shown as failed.
- **Schema changes.** Work queued under an old version is dropped and checked again.
- **Field shape** (value, list or table) is defined by the schema.

## Goals

- G1: Jobs orchestrated on queues are durable and can retry if failed
- G2: Records creation on document creation
- G3: Conditional creation of records based on schema definition
- G4: Configurable batch size and rate limit for certain queues, e.g. on-device embedding
- G5: FIFO extraction for the order of documents selected

## Non-goals

- Mapping multiple documents
- Schema editor UIs

## Approaches

### A. Status quo: records and agent runs are started by hand

- G1: 0 jobs retry, but are lost with Redis
- G2: − nothing creates records
- G3: − no links or conditions
- G4: 0 embedding batch size is a setting; there is no limit per queue
- G5: 0 the caller decides the order
- Reversible: yes

### B. A scheduled check works out what is due (chosen)

- G1: + due work is worked out from the database, so a lost job is found again
- G2: + within one interval, about a minute
- G3: + the condition is part of the query
- G4: + the query's limit sets the batch, and batch per interval sets the pace
- G5: + the query sorts by selection time
- Reversible: yes, drop the outcomes table

One scheduled job loops over the schemas, parents first. For each, it finds references whose conditions hold and that have no record, creates the records, and queues agent jobs with their ids. A small table stores attempts and outcomes, so a step that failed or found nothing is not repeated forever. `retrieval backfill` already works this way for chunks.

### C. Each change adds a task to a table

- G1: + tasks outlive Redis
- G2: + at once, in the same transaction as the change
- G3: 0 every action that can make a condition true must add or release a task
- G4: + the dispatcher releases tasks in batches
- G5: + tasks are released by selection time
- Reversible: partly, the hooks spread through the code

Saving an answer, finishing a document, or publishing a schema each write tasks. A dispatcher queues the agent jobs.

### What separates B and C

| | B. Scheduled check | C. Task on each change |
|---|---|---|
| A path nobody hooked, such as an import | found on the next check | missed |
| Delay | up to one interval per level of schemas | none |
| A schema or link changes | the next check uses the new state | waiting tasks must be found and rewritten |
| Cost when idle | one query per schema each interval | none |

Dropped before scoring:

- RQ dependencies and callbacks as the source of truth: the graph would exist only in Redis, and nothing can wait there for a person's answer.
- An RQ queue and cron entry per schema: a running worker or cron scheduler cannot gain one without a restart ([RQ 3.1 worker pool][rq-pool], [cron][rq-cron]), and schemas are created at runtime.
- A scheduled check with no stored outcomes: failed and empty steps would repeat on every check.
- DBOS: it recommends Postgres for production ([docs][dbos], 2026-12), and SQLite is our default.

## Decision

B, decided by the maintainer on 2026-12-27. It finds due work whatever caused it, and a schema or link change needs no clean-up of waiting tasks. C's one advantage is speed, and a delay of about a minute is acceptable.

Consequences accepted:

- A record can wait up to one interval for each level of schemas above it.
- Every interval costs one query per schema, even when nothing is due. This was not measured.
- Checks can overlap, and running two schedulers repeats every tick. So the one-record constraint must exist before the check creates anything, and a worker must claim a step before running it, or an LLM call could be paid for twice.
- The outcomes table must be kept in step with the work it describes.
- Creating a record before extraction needs the rule against empty records relaxed, or a starting value. Which one is not decided here.

## References

- [Data model](2026-07-26-data-extraction-data-model.md), [document retrieval](2026-11-08-data-document-retrieval.md)
- [RQ cron](https://python-rq.org/docs/cron/), [RQ job dependencies](https://python-rq.org/docs/#job-dependencies)

[rq-pool]: https://github.com/rq/rq/blob/19d46f6dcbf67cd960882f2723eb8d83eacdc5db/rq/worker_pool.py
[rq-cron]: https://github.com/rq/rq/blob/19d46f6dcbf67cd960882f2723eb8d83eacdc5db/rq/cron.py
[dbos]: https://docs.dbos.dev/python/integrating-dbos
