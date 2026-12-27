# Architecture decision records

One file per technical decision that shapes Extralit. Records are long-lived: the reasoning should still make sense to someone reading it two years later.

These rules apply to humans and agents alike. Agents also follow [For agents](#for-agents).

## Index

| Record | Decision | Status |
|---|---|---|
| [2026-07-20-data-extraction-projection](2026-07-20-data-extraction-projection.md) | Build the extraction table on the server and show it in a read-only Perspective grid | accepted |
| [2026-07-26-data-extraction-data-model](2026-07-26-data-extraction-data-model.md) | An extraction project is a `Dataset` with versioned schema bodies | accepted |
| [2026-07-26-data-record-search-engine](2026-07-26-data-record-search-engine.md) | Search records with Elasticsearch/OpenSearch, not a separate LanceDB index | accepted |
| [2026-08-05-infra-release-and-deployment](2026-08-05-infra-release-and-deployment.md) | Trunk-based development, with releases made by one workflow | accepted |
| [2026-08-19-arch-openapi-contract](2026-08-19-arch-openapi-contract.md) | Commit the OpenAPI file, generate types, write repositories by hand | accepted |
| [2026-08-19-infra-object-storage-root](2026-08-19-infra-object-storage-root.md) | One storage root with a directory per workspace, no S3 versioning | accepted |
| [2026-11-08-data-document-retrieval](2026-11-08-data-document-retrieval.md) | Derive search chunks from a stored `DoclingDocument`, in Lance, searched through DuckDB | accepted |
| [2026-12-22-arch-pdf-parser-strategy](2026-12-22-arch-pdf-parser-strategy.md) | Keep PDF parsers swappable, and judge each by the same checks | accepted |
| [2026-12-22-data-external-corpus-integration](2026-12-22-data-external-corpus-integration.md) | How an instance searches an external Lance corpus next to its own tables | proposed |
| [2026-12-27-arch-schema-record-orchestration](2026-12-27-arch-schema-record-orchestration.md) | Create records with a scheduled check that works out what is due from the database | accepted |

Records dated before 2026-12 were written in 2026-12 from older design docs and merged PRs. They describe what the code did then, and say so where a reason was not recorded.

## When to write one

Write a record when the decision is hard to reverse, costs money or time every month, or will be questioned later. Skip routine choices that a PR description covers.

## File name

`docs/adr/YYYY-MM-DD-{topic}-{slug}.md`

- Date: when the decision was proposed. It never changes.
- Topic, one of: `arch`, `data`, `infra`.
- Slug: 2–5 words, kebab-case, naming the question (e.g. `record-search-engine`, not `use-lancedb`).

Copy [_template.md](_template.md) to start one, and add it to the [index](#index).

## Frontmatter

```yaml
status: proposed          # proposed | accepted | rejected | superseded | deprecated
date: 2026-12-20          # proposed
decided: 2026-12-22       # set when accepted or rejected
topic: arch
supersedes: []            # file names of records this replaces
superseded_by:            # file name, set when replaced
revisit_when: ""          # a condition, not a date: "a workspace exceeds 1M chunks"
tags: []
```

`revisit_when` says which change would reopen the decision.

## Sections

Required sections are marked ✱. A small decision can be just the required ones, about 15 lines in total. Add the optional sections when the decision is hard to reverse or expensive.

1. **Summary** ✱: one Y-statement: *In the context of X, facing Y, we chose Z over W, to achieve G, accepting C.* Leave the "we chose" part as `TBD` while `proposed`.
2. **Background**: the situation and constraints that led to the decision.
3. **Goals** ✱: numbered `G1`, `G2`, …, each one testable. Mark a goal `(must)` if failing it rules an approach out.
4. **Non-goals**: what the decision deliberately leaves out.
5. **Approaches** ✱: 2–4 options, one of which is the status quo ("do nothing"). Score each one against the goals (see [Scoring](#scoring)).
6. **Decision** ✱: the option chosen, why, and the consequences you accept. Empty while `proposed`, apart from a current leaning marked as such.
7. **References**: links to evidence (see [Evidence](#evidence)).

## Scoring

Score each approach against every goal with `+` (helps), `0` (neutral or unknown) or `−` (hurts), followed by one line of reason. Every approach has a `Reversible` line. Add a `Cost` line only when cost isn't already a goal and matters to the choice.

The scored bullets are the approach's header. After them, describe the approach in free prose: how it would work, what it rules out, what else comes with it. Use as much prose as the approach needs, or none.

```markdown
### B. Cache search results in Redis

- G1 (must) no stale results after an edit: 0 every write path must clear the right keys
- G2 repeated queries under 100 ms: + served from memory
- G3 no new service to run: + Redis already runs for the job queue
- Reversible: yes, delete the cache layer

Keys are the workspace plus a hash of the query. Any write to the workspace
clears all of its keys, which is simple but makes the cache useless during bulk
imports.
```

Rules:

- An approach that scores `−` on a `(must)` goal is out. Keep it in the record with the reason.
- Don't add scores up. Compare approaches by their `−` scores and how much each one matters, and do it in the Decision section.
- Each score needs a reason. If the reason is a guess, write `(guess)`.
- Use `0` for unknown. If an unknown could change the outcome, say so in the Decision.

## Evidence

Point to things that stay valid. Prefer URLs (issues, PRs, vendor pages) and component names ("the layout job") over file paths, because files move. If a file path is needed, use a commit-pinned permalink, never `main`. For numbers that can change (limits, sizes, benchmark results), write the value inline with its source and month, e.g. `521 MB Linux wheel (PyPI, 2026-12)`.

This repository is public. Leave out anything that is not, such as private links, customer details and business plans.

## Rules

- Keep a record short: one screen if possible. Detail goes in linked issues or PRs.
- Once `accepted`, don't rewrite the reasoning. Fix typos and add links only.
- Changed decisions: write a new record, list the old one under `supersedes`, and set the old one's `status: superseded` and `superseded_by`. History stays readable.
- `rejected` records stay too. They stop the same question being re-argued without new facts.
- Write the Background as of the decision date. Don't update it with hindsight.
- State facts with sources. Mark guesses as guesses.

## For agents

1. Search `docs/adr/` for the same question first, including `rejected` and `superseded` records. If one exists, link it, and say what new fact reopens it.
2. Draft the Summary, Goals, Approaches and scores. Ask the user for goals or constraints you can't find in the repo; don't invent them.
3. Leave the Decision section empty and `status: proposed`. Only a maintainer decides. When they do, fill in the Decision, finish the Summary, and set `status` and `decided`.
4. Never edit the reasoning of an `accepted` record. Propose a superseding record.
5. Research findings go in the record as dated inline facts with their source URL, not as summaries of pages that may change.
