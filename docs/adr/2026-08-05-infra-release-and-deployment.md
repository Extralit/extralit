---
status: accepted
date: 2026-08-05
decided: 2026-08-06
topic: infra
supersedes: []
superseded_by:
revisit_when: "several PR previews are needed at the same time, or a release must be patched without shipping the rest of `main`"
tags: [ci, release, huggingface, vercel]
---

# How do changes reach the demo, PyPI and previews?

## Summary

In the context of a monorepo that ships a server image, two PyPI packages and a demo Space, facing gitflow branches and a release of about 15 manual steps, we chose trunk-based development with a `release` branch moved only by one workflow over long-lived `develop` and `releases/**` branches, to achieve releases by one command, accepting that every merge to `main` deploys to the dev Space.

## Background

- A push to a `releases/**` branch was treated as a PR preview, so that route to production was already broken (#237).
- Publishing to PyPI ran on each push to `main`. With trunk-based development that would publish on every merge.
- The Hugging Face Space is built in a separate repository, `extralit-hf-space`. Why it is separate is not recorded.

## Goals

- G1 (must): production changes only when someone runs the release workflow or moves `release` on purpose.
- G2 (must): `main`, `release` and the version tag never disagree after a release.
- G3: a release can be rehearsed.
- G4: a PR can be tried in a running deployment.

## Approaches

### A. Status quo: gitflow with manual releases

- G1 (must): 0 production followed branch names
- G2 (must): − versions, tags and branches were updated by hand, so this approach is out
- G3: − each manual step took effect at once
- G4: + a Space per PR
- Reversible: yes

### B. Trunk, a `release` pointer and one release workflow (chosen)

- G1 (must): + only a build of `release` is marked as a release
- G2 (must): + one atomic push moves all three
- G3: + the workflow is a dry run by default
- G4: + previews when a draft PR is marked ready, or started by hand
- Reversible: yes

## Decision

B, in #237.

| Ref | Images | Goes to |
|---|---|---|
| `main` | `extralitdev/*:main`, amd64 | dev Space |
| `release` | `extralit/*:vX.Y.Z`, amd64 and arm64 | public demo |
| `vX.Y.Z` tag | none | PyPI, versioned docs, GitHub Release |
| PR marked ready | `extralitdev/*:pr-N`, amd64 | shared preview Space |

- **`release` is a pointer, not a branch for work.** It can move backwards for a rollback without blocking the next release.
- **`is_release` in the message to the Space repository is the only production signal.** Branch names are ignored for this, so a wrong name cannot reach production.
- **The release workflow starts the production build itself.** For v0.7.0 the push alone started nothing, because the commit was already on `main` and no files had changed.
- **Each commit on `main` has its own CI group**, so a later push does not cancel an image build that nothing would repeat.
- **Deploying to a Space uses Hugging Face Trusted Publishers** (#238): a credential for one Space that lasts about an hour, in place of a stored token.
- **The Space is built from an image digest, not a tag.** With a tag, Hugging Face reused the old image.
- **Previews share one Space**, and the newest replaces the last. Hugging Face no longer lets an organization without a Team plan create Docker Spaces. This replaced one Space per PR (extralit-hf-space#30 and #436, 2026-12). To bring back a replaced preview, run the preview workflow by hand with the PR number.
- **PRs from forks get no automatic preview**, because they have no access to the needed secrets. A maintainer can start one by hand after reading the code.
- **Vercel serves the frontend** (#216) and forwards `/api` to a server, so the browser sees one origin and needs no CORS. The server image also contains a copy of the frontend, taken from the latest build on `main`.

Why arm64 images are built only for releases, and why previews do not rebuild on each push, is not recorded.

Consequences accepted:

- A frontend-only change reaches the Spaces only with the next server image.
- A deployed PR's Vercel preview keeps pointing at the shared Space after another PR takes it. Its requests, sign-in included, then go to the newer PR's server. A new preview likewise talks to the previous PR's server until its own build is live.
- Running `ci.yaml` by hand deploys whatever branch it runs on: `release` goes to production, `main` to the dev Space, and any other branch to the shared Space, replacing the current preview.

Steps for releasing and rolling back are in the [release guide](../../extralit/docs/community/release_guide.md).

## References

- [#216](https://github.com/Extralit/extralit/pull/216) Vercel, [#237](https://github.com/Extralit/extralit/pull/237) trunk and release workflow, [#238](https://github.com/Extralit/extralit/pull/238) Trusted Publishers, [#430](https://github.com/Extralit/extralit/pull/430) single CI entry point, [#436](https://github.com/Extralit/extralit/pull/436) shared preview
- [extralit-hf-space#7](https://github.com/Extralit/extralit-hf-space/pull/7) `is_release`, [#8](https://github.com/Extralit/extralit-hf-space/pull/8) keyless deploy, [#9](https://github.com/Extralit/extralit-hf-space/pull/9) image digest, [#30](https://github.com/Extralit/extralit-hf-space/pull/30) fixed Spaces
