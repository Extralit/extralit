---
status: accepted
date: 2026-07-20
decided: 2026-07-26
topic: data
supersedes: []
superseded_by:
revisit_when: "loading a whole workspace into the browser is too slow, or cells must be edited in the grid"
tags: [projection, duckdb, perspective, frontend]
---

# How is the workspace extraction table built and shown?

## Summary

In the context of showing every reference in a workspace against every schema, facing a review page that assembled its data in the browser from five or more endpoints, we chose one server-side projection shown in a read-only Perspective grid over client-side assembly, to achieve one place that decides each cell's value, accepting that the browser loads the whole workspace at once.

## Background

- The earlier per-reference review page combined projection, questions, records, versions, suggestions and responses in the client, repeating logic that belongs on the server.
- Expected size: hundreds of references, about 5 schemas and 30 columns.
- One table question can hold several rows for a single reference.

## Goals

- G1 (must): the server decides each cell's value, and the client only displays it.
- G2 (must): a reference's rows are never split across pages.
- G3: every reference and every question column is shown, including empty ones, so the grid also shows coverage.
- G4: every cell carries its source and record id.

## Approaches

### A. Status quo: assemble per reference in the client

- G1 (must): − the client repeated the server's logic, so this approach is out
- G2 (must): + one reference per page
- G3: − no workspace view
- G4: + available from the separate endpoints
- Reversible: yes

### B. Server-side projection and a Perspective grid (chosen)

- G1 (must): + one endpoint returns final cells
- G2 (must): + `limit` counts references, not rows
- G3: + rows are all references, columns are all questions
- G4: + each cell has a source and record id, plus agent and score for suggestions
- Reversible: yes, the result is computed on request and not stored

Other grid libraries were not compared in the docs. Perspective was chosen because it can stream Arrow IPC later.

## Decision

B, in #233 and #234. #236 moved it to `GET /api/v1/me/datasets/projection?workspace_id=…` and removed the per-reference endpoint and the review widgets.

- **Cell value:** the latest submitted response, else the suggestion, else empty. Drafts never appear, so the result is the same for every user.
- **One response per record.** The latest submitted response by any user is used as a whole. A question it does not answer falls back to the suggestion, even if an older response answered it. This is deliberate, but the reason is not recorded.
- **One record per reference and dataset:** the latest inserted.
- **Table questions** add rows. A value is one row (`dict`) or several (`list[dict]`). Two table questions on one reference are stacked side by side by position; rows that share a line are not related. Other values repeat on every row, so each row is complete on its own.
- **DuckDB in memory** does the join, fed by a fixed number of Postgres queries. It keeps the transform declarative over JSON that users define. It does not attach to Postgres, because tests run in a transaction that a second connection cannot see.
- **No user-defined name goes into a JSON path.** A quote in a column name once made the whole grid fail (#233).
- **The grid is read-only**, with no sorting or filtering. Row colour alternates by reference, because Perspective cannot merge cells.

Consequences accepted:

- The client fetches every page before it draws the grid. Arrow streaming was deferred.
- Datasets without a schema version, and records without a `reference`, do not appear.
- A table question with no `columns` setting does not appear. Other questions always get one column, named after the question, whether or not they are bound to a schema column.
- Clicking a cell to open its record is built but switched off, until the annotation page can open these datasets.
- The keys in a table answer are not checked against the question's columns. Unknown keys are stored, but the grid does not show them.

## References

- [#233](https://github.com/Extralit/extralit/pull/233) endpoint, [#234](https://github.com/Extralit/extralit/pull/234) grid and removal of the review page, [#236](https://github.com/Extralit/extralit/pull/236) move to v1
