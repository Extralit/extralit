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

In the context of an agent that fills in records from papers, facing no process that creates those records, we chose a scheduled check that works out from the database which records are due over adding a task on each change, to achieve records created in order and under the schemas' conditions whatever caused the change, accepting a delay of about one interval per level of schemas, and more when a backlog exceeds one batch.

## What the extraction agent needs from this

**The agent's contract:** given a list of record ids, read the chunks of each record's reference and write suggestions with citations. It works in the order given, can safely run twice on the same record, and reports for each one: written, found nothing, skipped, or failed. Skipped means the record had no question left for the agent, so nothing was searched.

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

- **Entry schema.** A workspace that extracts data has one. It must include `reference` and `selected`. An entry record cannot be created without a reference; `selected` is answered afterwards.
- **Selection.** `selected` is a yes/no question that a person answers. The time of the answer sets the order.
- **Order.** Document jobs, then the entry record once the chunks exist, then child records. FIFO means start order, not completion order: within a schema, extraction starts in selection order among references that are ready. A slow document does not hold up the rest.
- **Links.** A table links parent and child datasets, with an optional condition. All parents must be satisfied. Links form an acyclic graph: creating or changing a link that would close a cycle is rejected.
- **Conditions.** `selected` counts only when a person submitted it. Other conditions read the response, else the suggestion. A child is never deleted when its condition stops holding; it gets no new work.
- **One record.** A database constraint enforces it. An upsert on an existing reference updates its record. Existing duplicates are reported, not merged.
- **Failures.** A step that fails, or whose worker dies, is tried up to three times in total, then shown as failed. The other outcomes are not retried.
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

- G1: + due work is worked out from the database, so a lost job or a dead worker's step is found again
- G2: + within one interval, about a minute, unless more is due than one batch holds
- G3: + the condition is part of the query
- G4: 0 the query's limit sets the batch and RQ can cap concurrent jobs, but starts per minute are not limited: a backlog can start at once
- G5: 0 jobs are queued in selection order, but start order is not guaranteed in every case (below)
- Reversible: yes, drop the outcomes table

One scheduled job loops over the schemas, parents first. For each, where the conditions hold and the reference has chunks, it does two things:

1. Creates a record for each reference that has none.
2. Queues agent jobs for records whose extraction has no finished outcome, whoever created the record.

The second query does not depend on the first. If a record is created but its job is never queued, or is lost, the next check finds it.

A small table stores claims, attempts and outcomes. A finished outcome is: written, found nothing, skipped, or failed after the third try. A finished step is not queued again. A worker claims a step before running it, and a job whose step is already claimed or finished stops. A claim expires, so a dead worker's step becomes due again. It must last longer than the job timeout, or a slow job would run twice.

**Start order.** Jobs go on one queue in selection order, and RQ starts them in that order. This holds while each job carries one record and one check runs at a time. It is not guaranteed when a job carries several records and several workers run, when checks overlap, or for a retried step.

The manual `retrieval backfill` command shows only the first part of this: it works out stale chunks from current state, then queues jobs. It is not scheduled and stores no outcomes.

### C. Each change adds a task to a table

- G1: + tasks outlive Redis
- G2: + at once, in the same transaction as the change
- G3: 0 every action that can make a condition true must add or release a task
- G4: 0 the dispatcher releases tasks in batches, with the same limits as B
- G5: 0 tasks are released by selection time, with the same limits as B
- Reversible: partly, the hooks spread through the code

Saving an answer, finishing a document, or publishing a schema each write tasks. A dispatcher queues the agent jobs.

### What separates B and C

| | B. Scheduled check | C. Task on each change |
|---|---|---|
| A path nobody hooked, such as an import | found on the next check | missed |
| Delay before work is queued | about one interval per level of schemas, more with a backlog | none, unless there is a backlog |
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

- A record waits up to one interval at each level of schemas, and longer when more is due than one batch holds.
- A strict limit on starts per minute needs a limiter in the worker. This decision does not add one.
- Every interval costs one query per schema, even when nothing is due. This was not measured.
- Checks can overlap, and running two schedulers repeats every tick. So the one-record constraint must exist before the check creates anything. Without claims, an LLM call could be paid for twice.
- A step can still run twice when a worker dies before storing the outcome. The agent's contract allows this.
- Start order is best effort in the cases listed under B.
- Records that already exist when the check is turned on are due too, if their conditions hold.
- The outcomes table must be kept in step with the work it describes.
- Creating a record before extraction needs the rule against empty records relaxed, or a starting value. Which one is not decided here.

## References

- [Data model](2026-07-26-data-extraction-data-model.md), [document retrieval](2026-11-08-data-document-retrieval.md)
- [RQ cron](https://python-rq.org/docs/cron/), [RQ job dependencies](https://python-rq.org/docs/#job-dependencies)

[rq-pool]: https://github.com/rq/rq/blob/19d46f6dcbf67cd960882f2723eb8d83eacdc5db/rq/worker_pool.py
[rq-cron]: https://github.com/rq/rq/blob/19d46f6dcbf67cd960882f2723eb8d83eacdc5db/rq/cron.py
[dbos]: https://docs.dbos.dev/python/integrating-dbos
