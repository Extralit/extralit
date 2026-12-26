---
status: accepted
date: 2026-08-19
decided: 2026-08-20
topic: arch
supersedes: []
superseded_by:
revisit_when: "hand-written repositories cost more than adapting a generated client to our axios and dependency-injection setup"
tags: [api, openapi, frontend, sdk]
---

# How do the frontend and SDK stay in step with the server API?

## Summary

In the context of a frontend and an SDK that both call the server, facing an API that each of them rebuilt by hand and found broken only at runtime, we chose a committed OpenAPI file checked in CI, with generated types and hand-written repositories, over hand-written types or a fully generated client, to achieve contract errors in CI, accepting that repositories move to the generated types one at a time.

## Background

- The API contract existed only inside a running server.
- The frontend's axios instance adds the auth header, caching and error handling. Repositories are created by `ts-injecty`.
- Generating the file for the first time showed three SDK methods calling endpoints that no longer existed (#243).

## Goals

- G1 (must): CI fails when the server API and the committed contract differ.
- G2: CI fails when the SDK calls an endpoint that does not exist.
- G3: frontend requests keep using the shared axios instance.

## Approaches

### A. Status quo: hand-written types

- G1 (must): − nothing compares them, so this approach is out
- G2: − the same
- G3: + repositories already use it
- Reversible: yes

### B. Generated types, hand-written repositories (chosen)

- G1 (must): + a server test compares the file with a fresh dump
- G2: + an SDK test checks its endpoints against the file
- G3: + only types are generated
- Reversible: yes

### C. Fully generated client

- G1 (must): + from the same file
- G2: 0 not recorded
- G3: − it brings its own HTTP layer, which bypasses our interceptors and does not fit the dependency injection
- Reversible: partly, every repository would change

## Decision

B, in #243. `openapi/v1.json` is the contract. After an API change, regenerate it with the server's `openapi-dump` command, then run `npm run api:types` in the frontend and commit both files. The contract's version is `v1`, not the package version, so a release does not change it.

Consequences accepted:

- Only `WorkspaceRepository` used the generated types when this was decided. The other 26 repositories still declare their own.
- CI does not say whether a contract change is breaking.

## References

- [#243](https://github.com/Extralit/extralit/pull/243) the contract and its checks
- [#230](https://github.com/Extralit/extralit/pull/230) the frontend work whose design first rejected a generated client
