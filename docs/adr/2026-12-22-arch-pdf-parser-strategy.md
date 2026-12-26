---
status: accepted
date: 2026-12-22
decided: 2026-12-22
topic: arch
supersedes: []
superseded_by:
revisit_when: "no available parser passes the checks below, or extraction needs parsing quality that none of them reaches"
tags: [pdf, parsing, docling]
---

# Should Extralit build its own PDF parsing, or keep parsers swappable?

## Summary

In the context of an extraction product that needs text, tables, links and positions from PDFs, facing several third-party parsers that each fail on some papers, we chose swappable third-party parsers behind one interface, each judged by the same checks, over investing in our own parsing quality or standardising on one parser, to achieve usable parser output without spending our engineering time on parsing, accepting that table quality depends on upstream projects.

**Not decided:** replacing any current parser, or adding Docling as one. That depends on the checks below, which have not been run against Docling.

## Background

- The server has one interface, [`PageParser`][iface]: PDF bytes and page numbers in, a list of `LayoutBlock`s per page out. A shared builder turns the blocks into a `DoclingDocument` and assigns the item refs (#240, #253).
- `ParserService` picks a parser per page. A request can force one parser with `layout_parser`.

| Parser | Licence | Used for |
|---|---|---|
| liteparse | Apache-2.0 | pages that need OCR; all other pages too when pymupdf is not installed |
| pymupdf | AGPL-3.0 or commercial | pages with a text layer, when the optional extra is installed. The server Dockerfile does not install it |
| pdf-inspector | MIT | detecting which pages need OCR; as a parser, only when named |

- Docling's parser has never been integrated. Only its document format (`docling-core`) is used.
- Table scores on 19 papers with 86 human-corrected tables (local benchmark, 2026-11, each parser forced on every page):

| Parser | GriTS-Con (cell content) | GriTS-Top (structure) | Value F1 | Perfect tables |
|---|---|---|---|---|
| liteparse | 0.573 | 0.619 | 0.525 | 3.5% |
| pymupdf | 0.569 | 0.649 | 0.393 | 0% |
| pdf-inspector | 0 | 0 | 0 | 0% (found no tables) |

- Links are lost today. A born-digital gold paper (adageba2022) has 185 link annotations; liteparse and pdf-inspector output through our adapters kept none (local run, liteparse 2.17.0, pdf-inspector 1.25.2, 2026-12). The pymupdf adapter has no code that reads links.
- Heading levels are stored and used for the section path on each search chunk, but detection varies: on the same paper liteparse found 20 of 21 headings (#336), while the pymupdf output had 3 (#337).
- Known problem: liteparse can lose headings, captions and table headers on scanned pages (#337).
- An optional parser can disappear unnoticed. A dependency bump to an empty `pymupdf4llm` package removed pymupdf, and the server fell back to another parser (#343).

## Goals

- G1 (must): every text, table and picture item in the stored `DoclingDocument` has a page number and a bounding box. Citations and PDF highlighting need both.
- G2 (must): adding or removing a parser changes only its adapter and the registry, not the job, storage or API.
- G3 (must): the default Apache-2.0 server install requires no copyleft parser.
- G4 (must): for born-digital PDFs, in-text hyperlinks (e.g. reference citations, DOIs, URLs) are kept in the `DoclingDocument`, with the link text and its target.
- G5 (must): the hierarchy of titles and section headings is kept, with each heading at its correct level.
- G6: we do no parsing work beyond adapters: no model training, no table-detection code of our own.
- G7: table scores on the 19 benchmark papers are at least equal to Docling's on the same papers.

## Non-goals

- Changing the `DoclingDocument` format.

## Approaches

### A. Status quo: current three parsers, no shared checks

- G1 (must): + each adapter sets page and box
- G2 (must): + the interface exists
- G3 (must): + pymupdf is an optional extra
- G4 (must): − links are dropped, so this approach is out
- G5 (must): 0 levels are stored, but headings are missed on some papers and on scans
- G6: 0 adapters already contain some repair code, e.g. rebuilding stripped table headers (#336)
- G7: 0 Docling has not been scored; the best current parser gets 3.5% of tables fully right
- Reversible: yes

### B. Invest in our own parsing quality

- G1 (must): + we control the output
- G2 (must): + can sit behind the same interface
- G3 (must): + our own code
- G4 (must): + we can build it
- G5 (must): 0 we can build it, but accuracy is unknown
- G6: − this is the parsing work we want to avoid
- G7: 0 unknown
- Reversible: partly, the time spent is not recovered

### C. Swappable parsers, each judged by the same checks (chosen)

- G1 (must): + already true of the current adapters; required of any new one
- G2 (must): + the interface exists
- G3 (must): + copyleft parsers stay optional
- G4 (must): 0 not met yet, but reachable in adapters: liteparse can return link annotations ([docs][liteparse]), and `DoclingDocument` text items have a hyperlink field
- G5 (must): 0 depends on the parser; measured by check 3
- G6: + the work is adapters and benchmark runs
- G7: 0 unknown until Docling is scored
- Reversible: yes, delete an adapter

`LayoutBlock` has no field for links, so it needs one before any adapter can pass them on. `DoclingDocument` allows one hyperlink per text item, so a paragraph with several citations must be split into inline items or stored another way. That design is open.

### D. Standardise on one parser, e.g. Docling

- G1 (must): + Docling produces `DoclingDocument` directly
- G2 (must): − removes the ability to swap, so this approach is out
- G3 (must): + Docling is MIT
- G4 (must): 0 Docling reads PDF links, but an open issue reports it drops short links and cannot keep several in one paragraph ([docling#5972](https://github.com/docling-project/docling/issues/5972), 2026-12)
- G5 (must): 0 not measured on our papers
- G6: + no parsing work
- G7: + equal by definition if the parser is Docling
- Reversible: partly, other adapters would have to be rebuilt
- Cost: the standard install requires PyTorch (521 MB Linux wheel, PyPI, 2026-12)

## Decision

C. A fails G4, D fails G2, and B fails G6. C does not meet G4 yet, so keeping links is required work under this decision. If no adapter can meet G4 or G5, this decision must be reopened.

Checks for every parser, current or new, with Docling as the baseline on the same benchmark papers and machine:

1. **Tables:** GriTS-Con, GriTS-Top and value F1, reported separately for scanned papers and merged headers. A new parser must beat the best current scores (0.573, 0.649, 0.525). Allowed gap to Docling: `TBD`.
2. **Links:** share of link annotations in born-digital papers that reach the `DoclingDocument` with the right text and target. Current: 0 of 185 on adageba2022. Minimum: `TBD`.
3. **Headings:** share of gold headings found, and share at the correct level. Minimum: `TBD`. The benchmark papers have no heading gold, so it must be made first.
4. **Positions:** 100% of text, table and picture items have a page and a box (G1), and boxes land on the right text in the viewer, including rotated pages, cropped pages and scans. Tolerance: `TBD`.
5. **Mapping:** captions, lists, table spans and header cells survive conversion to `DoclingDocument`; every item gets a unique ref; parsing the same file twice gives the same refs.
6. **Size and speed:** installed size including models, peak memory, and seconds per page. Limits: `TBD`.

Consequences accepted:

- Table errors limit extraction quality. Current scores are low, and this decision does not raise them by itself.
- We depend on upstream projects for parsing fixes, so parsing and extraction cannot be improved together.
- Changing the parser for a document changes its item refs, so stored citations must be rebuilt after a re-parse.

## References

- Parser PRs: [#240](https://github.com/Extralit/extralit/pull/240) document format and licence rule, [#253](https://github.com/Extralit/extralit/pull/253) routing, [#336](https://github.com/Extralit/extralit/pull/336) liteparse, [#337](https://github.com/Extralit/extralit/pull/337) layout job and Checkpoint 1, [#343](https://github.com/Extralit/extralit/pull/343) pymupdf restored
- Licences: [liteparse](https://github.com/run-llama/liteparse/blob/1b17ff470e878ca619e708ec0e34a7384ab644fb/LICENSE), [pymupdf](https://pypi.org/project/pymupdf/2.3/), [pdf-inspector](https://pypi.org/project/pdf-inspector/1.27.2/), [Docling](https://pypi.org/project/docling/2.159.1/)

[iface]: https://github.com/Extralit/extralit/blob/4b8e5db440f427b26a0d3bf8affe3663403c21b8/extralit-server/src/extralit_server/contexts/ocr/parsers/service.py#L43
[liteparse]: https://github.com/run-llama/liteparse/blob/1b17ff470e878ca619e708ec0e34a7384ab644fb/packages/python/README.md
