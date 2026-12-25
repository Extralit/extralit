---
status: accepted
date: 2026-08-19
decided: 2026-08-23
topic: infra
supersedes: []
superseded_by:
revisit_when: "workspaces need separate credentials, regions or retention rules in object storage"
tags: [storage, s3, obstore]
---

# How are workspaces laid out in object storage?

## Summary

In the context of PDFs, layouts and schemas stored on disk or in S3-compatible storage, facing one bucket per workspace and S3 versioning that did not work, we chose one storage root with a directory per workspace and no S3 versioning over a bucket per workspace, to achieve the same layout on every backend without admin permissions, accepting that old buckets must be copied by hand.

## Background

- A bucket per workspace forced workspace names to follow S3 naming rules and gave the server permission to create buckets. It could not use a shared bucket or Cloudflare R2, where buckets are created separately (#246).
- The endpoint was parsed in four places, and three of them disagreed.
- The file API accepted a `version_id` and ignored it, so asking for an old version returned the current one (#244).

## Goals

- G1 (must): works on local disk, MinIO, AWS S3 and R2 with one setting.
- G2: the server needs no permission to create buckets.
- G3: a stored schema version can be identified and checked.

## Approaches

### A. Status quo: bucket per workspace, S3 versioning

- G1 (must): − cannot target R2 or a shared bucket, so this approach is out
- G2: − needs `CreateBucket`
- G3: − the S3 version id was stored but never read
- Reversible: yes

### B. One root, a prefix per workspace, no S3 versioning (chosen)

- G1 (must): + `EXTRALIT_STORAGE_URL` names endpoint, bucket and prefix
- G2: + a workspace's directory exists once its first file does
- G3: + a schema version has its own key and a checksum
- Reversible: partly, files must be moved

## Decision

B, in #244 and #246. All storage access goes through `obstore`, scoped to a workspace. The Lance datasets live under the same root. Credentials are optional: without them, the environment's AWS credentials are used.

Consequences accepted:

- The bucket must exist before the server starts.
- Workspace names are limited to lowercase letters, digits, `.`, `_` and `-`, because S3 no longer rejects bad names for us.
- Overwritten files other than schema versions cannot be recovered through Extralit.

Setup and migration steps are in the [server configuration reference](../../extralit/docs/reference/extralit-server/configuration.md#object-storage).

## References

- [#244](https://github.com/Extralit/extralit/pull/244) obstore and removal of versioning, [#246](https://github.com/Extralit/extralit/pull/246) one storage root
