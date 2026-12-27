# Extralit

Turns PDFs into reviewed, structured data: people define what to extract, agents and people propose values, and people confirm them.

## Extraction

**Dataset**:
A named set of **Records** and the **Questions** asked about them, inside one workspace. A dataset used for extraction holds exactly one **Schema**; a dataset without one is an annotation dataset.
_Avoid_: Extraction project

**Schema**:
The definition of what to extract from each **Reference**, as a set of **Fields**. A **Record** is to its schema what an instance is to its class.
_Avoid_: Using it as another name for the **Dataset** that holds it

**Schema version**:
A numbered state of a **Schema** that never changes.
_Avoid_: Schema body (that is only the stored definition)

**Entry schema**:
The one **Schema** in a workspace where every **Reference** starts, and where a person selects which ones to extract.
_Avoid_: Singleton schema

**Schema link**:
A parent and child pair of **Schemas**, with an optional condition on the parent's values. The child's **Record** follows the parent's.
_Avoid_: Dependency

**Field**:
One thing a **Schema** defines: a single value, a list, or a table. A single value or a list is one **Column**; a table is several.

**Column**:
A named, typed part of a **Field**.

**Reference**:
The identifier of one source, such as a paper's DOI. It has at most one **Record** in each **Dataset** that holds a **Schema**, can have several **Documents**, and can exist before any of them.
_Avoid_: Citation, document id

**Eligible**:
Said of a **Reference** that is due a **Record** in a **Schema**: every **Schema link** above it is satisfied, and the record does not exist yet.
_Avoid_: Ready (a document is ready when its **Chunks** exist)

**Extraction table**:
The workspace-wide view of every **Reference** against every **Question** in the **Datasets** that hold a **Schema**, showing one resolved value per cell.
_Avoid_: Projection, grid

## Review

**Record**:
One entry in a **Dataset**. Where the dataset holds a **Schema**, it is that schema filled in for one **Reference**; a table with several rows is still one record.
_Avoid_: Row (that is one line of a table **Field**)

**Question**:
Something a reviewer answers about a **Record**.

**Column binding**:
The link that says which **Columns** a **Question** reviews.

**Suggestion**:
A proposed answer to one **Question** on one **Record**, waiting for review.
_Avoid_: Prediction, extraction

**Response**:
One user's answers to all the **Questions** on a **Record**, kept as a single unit.
_Avoid_: Answer (that is one question's part of a response)

## Documents

**Document**:
One file belonging to a **Reference**. A paper and its supplement are two documents with the same reference.
_Avoid_: Paper (that can have several documents)

**Parser**:
A replaceable component that reads PDF pages into **Layout items**.
_Avoid_: OCR (only some parsing needs it)

**Layout item**:
One element of a **Document**, such as a paragraph, table or figure, with its position on the page.
_Avoid_: Block, segment

**Chunk**:
The searchable text of one **Layout item**, together with its caption if it has one.
_Avoid_: Passage

## Deployment

**Instance**:
One running deployment of Extralit, with its own users, workspaces and storage.
_Avoid_: Server, Space (a Space is one way to host an instance)
