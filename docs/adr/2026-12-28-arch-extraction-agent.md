---
status: proposed
date: 2026-12-28
decided:
topic: arch
supersedes: []
superseded_by:
revisit_when: "reviewers need a citation for each table cell, or most records reach the model call limit"
tags: [extraction, agent, llm, suggestions, citations]
---

# How does the extraction agent fill in a record from a paper?

## Summary

In the context of records that wait for values from a paper, facing no job that reads the paper and proposes them, we chose TBD (leaning: one agent run per record, which can search the paper several times) over one fixed search and model call per question, or one agent run per question, to achieve suggestions that a reviewer can trace to a page, accepting that one run must handle all of a record's questions.

## Background

- [#440](https://github.com/Extralit/extralit/pull/440) (open on 2026-12-28) proposes what comes before: a scheduled check creates records and queues one job per record. It also sets the agent's contract: given record ids, read the chunks of each record's reference, write suggestions with citations, and report `written`, `nothing_found` or `failed`.
- Chunks can be searched by reference, and each search result names its document, pages and layout items ([document retrieval](2026-11-08-data-document-retrieval.md)).
- A suggestion has a value, a score and an agent name, but no place for a citation. There is one suggestion per record and question, and a new one replaces the old one.
- The server checks a suggestion's value against the question's settings, except the column names of a table.
- The only model setting is for embeddings. The server installs pydantic-ai with its OpenAI extra only.

**Settled before this record:**

- The job calls server code directly. The server gets no dependency on the SDK.
- Getting questions, searching chunks and writing suggestions sit behind one small interface, so the same agent can run outside the server through the SDK later.
- The job returns its result. The scheduler's wrapper stores the outcome, and retries only `failed`.
- The agent skips `selected`, which a person answers. It can fill in the other questions of the entry schema.
- The model is the instance's own choice, with its own key, through pydantic-ai.

## Goals

- G1 (must): every suggestion the agent writes cites the chunks and pages it came from, and only chunks the agent was shown.
- G2 (must): running twice on a record creates no duplicates, and a failure is never reported as `nothing_found`.
- G3: the agent can find a value that its first search misses.
- G4: model calls per record have a fixed upper limit.
- G5: the agent can run outside the server without changes to its own code.
- G6: a problem with one question does not lose the answers to the others.

## Non-goals

- What creates records, and when the job runs: see [#440](https://github.com/Extralit/extralit/pull/440).
- Caching model calls. Not needed for the first version.
- Span questions. They mark text in a record's field, not in the paper.
- Showing citations in the UI, beyond choosing a format it can use.

## Approaches

### A. Status quo: outside scripts write suggestions through the API

- G1 (must): − a suggestion has nowhere to put a citation, so this approach is out
- G2 (must): 0 suggestions are replaced, not duplicated, but each script reports failures its own way
- G3: 0 depends on the script
- G4: 0 depends on the script
- G5: + already outside the server
- G6: 0 depends on the script
- Reversible: yes

### B. One search and one model call per question

- G1 (must): + the call sees only the search results, so citations can be checked against them
- G2 (must): + a question that has a suggestion is skipped, and errors are caught per question
- G3: − there is no second search
- G4: 0 one call per question, plus a fixed number of retries for an invalid answer, so the total grows with the number of questions
- G5: + through the interface
- G6: + each question is separate
- Reversible: yes

The question's title and description become the search query. This is the simplest to build and test.

### C. One agent run per record (leaning)

- G1 (must): + the code keeps the chunks returned in the run and rejects a citation to any other
- G2 (must): + a question that has a suggestion is skipped, and a run that stops early is `failed`
- G3: + the model can search again with other words, or look only at tables
- G4: + one limit covers the whole record
- G5: + through the interface
- G6: 0 answers already written are kept, but a run that stops early leaves the rest unanswered
- Reversible: yes

The model gets all of the record's questions and two tools:

- **Search** takes a query and optional chunk types and pages. The code sets the reference, so the model cannot read another paper.
- **Answer** takes a question, a value and the chunks that support it. The code checks the value and the citation, then writes the suggestion at once. If a check fails, the model gets the error and can try again.

### D. One agent run per question

- G1 (must): + as in C
- G2 (must): + as in C
- G3: + as in C
- G4: 0 each run has a limit, so the total grows with the number of questions
- G5: + through the interface
- G6: + each question is separate
- Reversible: yes

Questions about the same table would repeat the same searches, and related answers could disagree.

Dropped before scoring: putting the whole paper in the prompt. Every record of a paper would send the full text again, and a paper with supplements may not fit (guess).

## Proposed design

This holds for B, C and D, apart from the limit on model calls per record. B limits the retries per question instead.

**Citations.** Add a nullable text column, `comment`, to suggestions: in the model, the migration, the API and the SDK. It must also be one of the columns an upsert updates, or replacing a suggestion through the API would keep the old citation. The agent writes markdown links into it:

```markdown
[p. 4](#document=<document_id>&page=4&chunk=<chunk_id>)
```

- The code builds the link from the search result. The model only picks chunks.
- A chunk has no page number when the parser gave no position for it. The agent's search leaves these chunks out, because a citation to them could not name a page.
- The link names the document because a reference can have several.
- Chunk ids can change when a paper is parsed again. The document and page still lead a reader to the source.
- A table is one suggestion, so its citations cover the whole table. Labels per row can be added to the text later without a migration.

**Outcome of each record.**

| Status | When |
|---|---|
| `written` | the run finished, and this or an earlier try wrote at least one suggestion |
| `nothing_found` | the run finished and looked for at least one value, and no try wrote any |
| `skipped` | no question was left for the agent, and no try wrote any |
| `failed` | the record has no reference or no chunks with a page number, the provider failed, or the run reached its limit |

#440 has no `skipped`. It would count as finished there, so the record is not queued again. Without it, a record whose questions all have imported suggestions would be reported as `nothing_found`, although nobody searched the paper.

The job first checks whether any question is left. A record with none is `written` or `skipped`, even if it also has no reference, because a retry would have nothing to do.

The result also has the record id, the ids of the suggestions written, and the reason for a failure. A `failed` record keeps the suggestions already written. A retry asks only the questions that still have none, so its limit goes to what is left, and the record is `written` if any try wrote a suggestion. The job knows this from the suggestions themselves: the agent saves each one under its own fixed agent name, which imports must not use. This also works after a job was interrupted. The job sets no RQ retries of its own, because the scheduler counts the tries.

**Which questions it answers.** All except `selected`, spans, questions a person has already answered in a submitted response, and questions that already have a suggestion. The last rule lets a retry continue where the failed run stopped. It also protects imported suggestions, because #440 also queues records that existed before the check was turned on.

Checking this at the start is not enough, because another source can add a suggestion during the run. So the agent writes with one statement that inserts a suggestion only if the question has none. The unique constraint on record and question makes this safe. Today's upsert would replace the other suggestion.

**Model and queue.** One new setting holds a pydantic-ai model string, like the embedding model's. It is empty by default, which leaves the agent off. A second setting limits model calls per record, using pydantic-ai's [`request_limit`][limits]. Its default is TBD, from the comparison described under Decision. The jobs use their own queue, so the number of workers on it limits calls to the provider, as with embedding.

**Shared code.** Search hides the chunks of deleted documents, but that step is inside the API endpoint. It moves to the retrieval code, so the endpoint and the agent both use it.

**Consequences of this design:**

- With a hosted model, text from papers leaves the instance. An administrator has to set a model for that to happen, and can point it at a local one that has an OpenAI-compatible API.
- A paper's text could contain instructions aimed at the model. The agent can only search that reference and write suggestions, which a person reviews.
- A deployment needs a worker on the new queue, or nothing is extracted.
- Providers other than OpenAI-compatible ones need another pydantic-ai extra installed.
- A suggestion is never refreshed, for example after its paper is parsed again, unless it is deleted first.
- A value that appears only in chunks without a page number is not found.
- The citation links do nothing until the UI handles them. Today the document view takes its document and page from the record's metadata.
- The claim in #440 must last longer than the job's timeout. Otherwise a slow record runs twice and is paid for twice.

**Open questions:**

1. Should a run that answered some questions and then stopped be `failed`, as proposed, or have its own status?
2. Is one list of citations per table enough for the first version?
3. No endpoint returns a chunk by its id, so even with UI support a link can open the right page but not highlight the exact box. Should the link also carry the layout item, or should we add that endpoint?
4. Should the agent be able to replace existing suggestions, its own or from other sources, instead of leaving them?
5. Can #440 accept `skipped` as a fourth outcome?

## Decision

Not decided yet. Leaning as of 2026-12-28: C. B cannot recover from a poor first search, and D pays for the same searches several times. C's weak point is G6, which writing each answer at once reduces.

How much better C's answers are than B's has not been measured, and that could change the outcome. Before deciding, run both on a few papers that people have already reviewed, and compare correct values, correct citations and model calls.

## References

- [#440](https://github.com/Extralit/extralit/pull/440) what creates records and calls the agent
- [#61](https://github.com/Extralit/extralit/issues/61) the original request for LLM-assisted extraction
- [Data model](2026-07-26-data-extraction-data-model.md), [extraction table](2026-07-20-data-extraction-projection.md), [document retrieval](2026-11-08-data-document-retrieval.md)
- pydantic-ai [usage limits][limits], read 2026-12

[limits]: https://pydantic.dev/docs/ai/core-concepts/agent/#usage-limits
