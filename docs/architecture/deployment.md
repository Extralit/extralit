# Deployment & CI/CD Architecture

How a code change in any monorepo module flows through GitHub Actions to the
public demo at **<https://extralit-public-demo.hf.space>**.

This document traces the end-to-end pipeline that turns a commit into a running
Hugging Face Space. The terminal step is
[`extralit-hf-space/.github/workflows/build-hf-space.yml`](../../extralit-hf-space/.github/workflows/build-hf-space.yml),
which lives in the **separate** `extralit/extralit-hf-space` repository (vendored
here as a git submodule).

---

## 0. Branching model

Extralit is **trunk-based**. There is no `develop` branch and no `releases/**`
branches.

| Ref | Role | Images | Deploys to |
| --- | --- | --- | --- |
| `main` | trunk, default branch; every merged PR | `extralitdev/*:main` + `:latest`, amd64 | `extralit-dev/develop` |
| `release` | long-lived production pointer | `extralit/*:vX.Y.Z` + `:latest`, amd64+arm64 | `extralit/public-demo` |
| `vX.Y.Z` tag | the release itself | — | PyPI, versioned docs, GitHub Release |
| PR (`N/merge`) | preview | `extralitdev/*:pr-N`, amd64 | `extralit-dev/pr-201`, shared by all PRs |

`release` is always a tagged point on `main`'s history: the release workflow
pushes one version-stamp commit to `main`, `release`, and the tag **atomically**,
so all three land at the same SHA. Nothing else ever writes to `release`, and
production only moves when [`release.yml`](../../.github/workflows/release.yml)
is deliberately dispatched. See
[`extralit/docs/community/release_guide.md`](../../extralit/docs/community/release_guide.md).

**`is_release` is the only production signal.** Branch names are not load-bearing
in the deploy path — the HF Space repo routes on the dispatch payload's
`is_release` flag, so a payload without it can never reach production whatever
branch it names.

---

## 1. The big picture

The pipeline spans **two repositories** and is glued together by a GitHub
`repository_dispatch` event:

```mermaid
flowchart TD
    subgraph monorepo["Repo: extralit/extralit (monorepo)"]
        push["push to main / release"]
        rel[".github/workflows/release.yml (manual dispatch)"]
        prready["PR ready_for_review / manual dispatch"]
        ci[".github/workflows/ci.yaml"]
        fe["extralit-frontend.yml"]
        sdk["extralit.yml"]
        srv["extralit-server.yml"]
        prev[".github/workflows/extralit-frontend.build-push-dev.yml"]
        srvbuild["extralit-server.build-docker-images.yml"]
    end

    subgraph hub["Docker Hub"]
        srvimg["extralit(dev)/extralit-server:&lt;tag&gt;"]
        spaceimg["extralit(dev)/extralit-hf-space:&lt;tag&gt;"]
    end

    subgraph hfrepo["Repo: extralit/extralit-hf-space"]
        bhs["build-hf-space.yml"]
    end

    subgraph hf["Hugging Face"]
        demo["Space: extralit-public-demo.hf.space"]
        dev["Space: extralit-dev-develop.hf.space"]
        prspace["Shared preview Space: extralit-dev-pr-201.hf.space"]
    end

    rel -->|"atomic push: main + release + tag"| push
    push --> ci
    ci --> fe
    ci --> sdk
    ci --> srv
    prready -->|server OR frontend PR| prev
    fe -->|SPA artifact| srv
    srv -->|tests + downloads SPA + wheel| srvbuild
    prev -->|downloads SPA + wheel| srvbuild
    srvbuild -->|build & push| srvimg
    srvbuild -->|repository_dispatch: build-hf-space| bhs
    bhs -->|FROM server image + ES/Redis/OCR| spaceimg
    bhs -->|"commit digest pin (is_release=true)"| demo
    bhs -->|"commit digest pin (branch=main)"| dev
    bhs -->|"commit digest pin (any other branch)"| prspace
```

**Key insight:** the HF Space image is built **`FROM` the `extralit-server`
image**, and the server image bundles a **prebuilt frontend SPA** as its fallback
UI. So the demo is rebuilt by whichever workflow rebuilds that server image: the
**`extralit-server`** workflow drives `main` and `release`, and
**`extralit-frontend.build-push-dev.yml`** drives the shared PR preview Space (it
rebuilds the same server image — SPA baked in — so frontend-only PRs get a
preview too). Both hand off to the same `build-docker-images.yml` +
`repository_dispatch`. See [§6 Gotchas](#6-gotchas--operational-notes).

---

## 2. Module → workflow routing

[`ci.yaml`](../../.github/workflows/ci.yaml) is the entry point. Its first job works out
which modules changed, and it then calls each changed module's workflow. The pre-commit hooks
run on the changed files only when a PR is opened or marked ready for review, so a green
later push does not mean they passed. The three module workflows have no triggers of their own.

| Event | Lint | Modules run | Publishes |
| --- | --- | --- | --- |
| `pull_request` | when opened or marked ready | changed ones | nothing |
| push to `main` | no | changed ones | dev server image, if the server changed |
| push to `release`, or manual dispatch | no | all three | server image |
| `vX.Y.Z` tag | no | SDK and server | both PyPI packages |

`openapi/v1.json` and `ci.yaml` count as a change to all three modules. A module's own
workflow file, and any local workflow or action it uses, counts as a change to that module.

| Module (dir)        | Workflow                          | Triggers on path                              | Produces                                            | Reaches the demo? |
| ------------------- | --------------------------------- | --------------------------------------------- | --------------------------------------------------- | ----------------- |
| `extralit-server/`  | `extralit-server.yml`             | `extralit-server/**`                          | `extralit-server` Docker image + PyPI wheel         | **Yes** (`main` → dev Space; `release` → public demo) |
| `extralit-frontend/`| `extralit-frontend.yml`           | `extralit-frontend/**`                        | Prerendered SPA artifact (plus tests/lint)          | Indirect¹         |
| *(server **or** frontend PR)* | `extralit-frontend.build-push-dev.yml` | **Non-fork** PR `ready_for_review` on `extralit-server/**` **or** `extralit-frontend/**`; or manual `pr_number` (works for forks too) | `extralitdev/extralit-server:pr-N` image → shared preview Space | **Yes** (`extralit-dev/pr-201`) |
| `extralit/` (SDK)   | `extralit.yml`                    | `extralit/**` (excl. `docs/`, `mkdocs.yml`)   | `extralit` PyPI wheel                               | No²               |
| `extralit/docs/`    | `extralit.docs.yml`               | `extralit/docs/**`, `mkdocs.yml`              | Versioned docs via `mike` → `gh-pages`              | No                |
| *(whole repo)*      | `release.yml`                     | manual dispatch only                          | version stamp on `main` + `release` + `vX.Y.Z` tag  | **Yes** (indirectly) |
| *(none)*            | `github-release.yml`              | `vX.Y.Z` tag                                  | GitHub Release, once PyPI serves both packages      | No³ |
| `extralit-hf-space/`| `build-hf-space.yml` *(other repo)* | repository_dispatch / manual                | `extralit-hf-space` Docker image + Space deploy | **Yes** (terminal) |

¹ The frontend's own workflow tests, lints, and uploads a prerendered SPA
artifact; the **live** UI is deployed separately by Vercel's native Git
integration (configured in `extralit-frontend/vercel.ts`, not by any workflow).
The SPA the *server* ships is downloaded from this workflow's artifact (see §3).
A frontend-only change does not redeploy the public demo on its own — that needs
a release — but a frontend-only **PR** *does* get a preview (see §3a).

² The SDK is published to PyPI and is *consumed by* the demo's CI for
integration tests (it spins up `extralitdev/extralit-hf-space:latest` as a
service container), but SDK changes never rebuild the Space image.

³ [`github-release.yml`](../../.github/workflows/github-release.yml) runs **zero
project code** — no checkout, no install, no build. It holds `contents: write`
and fires on a tag, so a malicious tagged commit must have nothing there to
execute. It polls PyPI for both packages first and only then runs `gh release
create --verify-tag --generate-notes`, so a release is never announced before it
is installable and `gh` can never mint a tag of its own. Note headings come from
PR **labels** via [`.github/release.yml`](../../.github/release.yml) — the
`feat:`/`fix:` title convention is for humans and is not what GitHub reads.

---

## 3. Stage A — `extralit-server.yml` (in the monorepo)

File: [`.github/workflows/extralit-server.yml`](../../.github/workflows/extralit-server.yml)

Called by `ci.yaml`; see §2 for when. To run it by hand, dispatch `ci.yaml`, which runs all
three modules.

### Job `build`
1. Spins up service containers (Elasticsearch, Postgres, Redis, MinIO) and runs
   `pytest tests/unit` with coverage → Codecov.
2. **Downloads the prebuilt frontend SPA** via the
   [`download-frontend-artifact`](../../.github/actions/download-frontend-artifact)
   composite action, which fetches the newest `extralit-frontend` artifact uploaded by a
   push to `main`. Most `ci.yaml` runs have none, so it searches back to one that does.
   It is **always `main`**, release builds included, because the action needs an
   *earlier* run on the branch it names and `release` only ever carries a commit that
   already landed on `main`. The server does **not** run `npm`.
3. Copies `extralit-frontend/.output/public` into `src/extralit_server/static`,
   asserts `index.html` exists, then `uv build` → uploads the `extralit-server`
   wheel artifact.

> **Why prebuilt, and why `BASE_URL=/`.** Since the Nuxt 4 migration the SPA is
> prerendered by `nuxi generate` at `BASE_URL=/` and shipped as static files; the
> old Nuxt 2 `@@baseUrl@@` placeholder breaks Nuxt 4's prerender crawler.
> Parameterizable sub-path hosting is a separate follow-up. The SPA is otherwise
> env-agnostic (it calls a relative `/api`), so one artifact works wherever the
> server is deployed.

### Job `build_docker_images` → `extralit-server.build-docker-images.yml`
File: [`.github/workflows/extralit-server.build-docker-images.yml`](../../.github/workflows/extralit-server.build-docker-images.yml)

Runs on branch pushes (`main` / `release`) and `workflow_dispatch` only —
`github.ref_type == 'branch' && github.event_name != 'pull_request'`. **PRs run
tests and nothing else here;** their preview images come from
`extralit-frontend.build-push-dev.yml` (§3a), which is the only caller that
passes `pr_number`. Tag pushes are excluded too: the image is already built from
`release` at the same SHA, and a tag-triggered build would dispatch
`branch=vX.Y.Z`, which `resolve-env` would deploy over the shared preview Space.

The `release` build is started by an explicit `workflow_dispatch` from
`release.yml` as well as by the `release` push event, so it never depends on what the
push carries. Both start `ci.yaml` on `release`, where the concurrency group is per ref,
so the later run cancels the earlier one and one build survives.

On `main` each commit has its own concurrency group, so a frontend-only push can't cancel
a server image build. When two server changes land close together, their image builds run
one at a time, so the later one owns dev `:main`/`:latest`. If a third arrives, it replaces
the one still waiting. The order is the order in which their tests finish: should the
older commit's tests finish last, dev stays on it until the next server build. Dispatch
`ci.yaml` on `main` to correct that.

| Input                  | `is_release` (`release` branch) | dev (`main` / PR)               |
| ---------------------- | ------------------------------- | ------------------------------- |
| Docker org             | `extralit/extralit-server`      | `extralitdev/extralit-server`   |
| Platforms              | `linux/amd64,linux/arm64`       | `linux/amd64`                   |
| Image tag              | `v<package_version>`            | branch name (cleaned) or `pr-N` |
| Publish `:latest`      | only on `release`               | dev `:latest`, only on `main` and never for a PR preview |

The version comes from
[`scripts/bump_version.py check`](../../scripts/bump_version.py), the single
owner of the three files that carry it. The dev tag is the branch name as cleaned by
`docker/metadata-action`, or `pr-<number>` for PR previews.

After building & pushing the server image, the final step fires the
cross-repo trigger:

```yaml
- name: Trigger HF-Space build
  uses: peter-evans/repository-dispatch@v3
  with:
    token: ${{ secrets.GH_ACTIONS_REPOSITORY_DISPATCH }}
    repository: extralit/extralit-hf-space
    event-type: build-hf-space
    client-payload: '{"tag":"${{ env.IMAGE_TAG }}","is_release":${{ inputs.is_release }},"branch":"${{ env.DISPATCH_BRANCH }}"}'
```

This hands off control — with `tag`, `is_release`, and `branch` — to the HF Space
repo. `DISPATCH_BRANCH` is `github.ref_name` normally, or `<n>/merge` when the
reusable build is called with the optional `pr_number` input (PR preview),
so `resolve-env` routes to the shared preview Space.

> The `publish_release` job calls [`publish-pypi.yml`](../../.github/workflows/publish-pypi.yml),
> shared with the SDK, to publish the `extralit-server` wheel to (Test)PyPI,
> and fires **only on a `vX.Y.Z` tag push** — not on branch pushes. Under
> trunk-based development a branch-gated publish would try to release on every
> merge to `main`. Not part of the Space deploy.

---

## 3a. PR preview — `extralit-frontend.build-push-dev.yml` (in the monorepo)

File: [`.github/workflows/extralit-frontend.build-push-dev.yml`](../../.github/workflows/extralit-frontend.build-push-dev.yml)
(its `name:` is **"Deploy PR preview HF Space"**)

A single-purpose workflow that gives a server- **or** frontend-touching PR from a
branch **in this repository** a deployed preview, deliberately decoupled from
`ci.yaml` so it does **not** run on every push:

- **Auto:** `pull_request: types: [ready_for_review]` on `extralit-server/**` or
  `extralit-frontend/**`. Marking a PR ready (not each subsequent push) builds the
  preview; refresh later via the manual path. (`ready_for_review` only fires on a
  draft→ready transition — a PR opened directly as non-draft won't auto-trigger;
  re-mark it ready or use the manual path.)
- **Manual:** `workflow_dispatch` with a `pr_number` input — (re)deploy a chosen PR
  on demand, resolving `refs/pull/<n>/merge` so the run is self-contained.

All PRs share one Space, `extralit-dev/pr-201`, because Hugging Face no longer lets an
organization without a Team plan create Docker Spaces. The newest preview replaces the
previous one, and the workflow has one concurrency group, so a newer preview also cancels
an older one still building. Redeploy a replaced preview with the manual path.

> **Fork PRs get no automatic preview.** Both guarded jobs carry
> `github.event.pull_request.head.repo.fork == false` (`build` and
> `point-preview-at-pr-space`; `build_docker_images` is skipped
> transitively via `needs`), because a fork PR receives no repository secrets —
> the Docker login and cross-repo dispatch would fail. A maintainer *can* still
> produce one: the **manual** path resolves `refs/pull/<n>/merge`, which exists for
> fork PRs, and runs in this repo's context with secrets. Review a fork PR's code
> before dispatching — the preview builds that PR's merge ref.

Its `build` job downloads the prebuilt SPA and builds the wheel (no pytest), then
calls the same [`build-docker-images.yml`](../../.github/workflows/extralit-server.build-docker-images.yml)
with `is_release: false` and `pr_number`. Result: `extralitdev/extralit-server:pr-N`
is pushed and the dispatch (`branch=<n>/merge`) drives the HF Space repo's
`deploy-space` job → **`extralit-dev/pr-201`** (`extralit-dev-pr-201.hf.space`).
`main`/`release` deploys are untouched and still flow through §3.

A third job, `point-preview-at-pr-space`, best-effort points the PR's **Vercel**
preview at the shared Space by setting a branch-scoped `API_BASE_URL` preview
env var and redeploying. It never blocks the pipeline. The variable stays after another PR
takes the Space, so an older PR's Vercel preview then sends its requests,
sign-in included, to the newer PR's server. A new preview likewise talks to the previous
PR's server until its own build is live.

---

## 4. Stage B — `build-hf-space.yml` (in `extralit/extralit-hf-space`)

File: [`extralit-hf-space/.github/workflows/build-hf-space.yml`](../../extralit-hf-space/.github/workflows/build-hf-space.yml)

Entry points:
- **`repository_dispatch` / `build-hf-space`** — the automated path from Stage A.
- **`workflow_dispatch`** — manual rebuild of the current ref. Carries no
  payload, so it resolves to `staging` from `main` and `preview` from any other
  branch. Only `main` can deploy, because each Space's publisher is pinned to it (see
  `deploy-space`); from another branch the image builds but the deploy fails. A manual run **cannot** reach
  production.

### Job `resolve-env`
Pure-bash step that maps the dispatch payload to build parameters. It branches on
`is_release` **first**; branch names only distinguish trunk from preview:

| Payload                               | `env_name`   | `image_tag`          | `tag_latest` | `platforms`   |
| ------------------------------------- | ------------ | -------------------- | ------------ | ------------- |
| `is_release=true`                     | `production` | payload `tag` (`v…`) | `true`       | `amd64,arm64` |
| `branch=main`                         | `staging`    | payload `tag`        | `true`       | `amd64`       |
| any other branch (PR merge ref)       | `preview`    | payload `tag`        | `false`      | `amd64`       |
| `workflow_dispatch` from `main`       | `staging`    | `main`               | `true`       | `amd64`       |
| `workflow_dispatch`, other branch     | `preview`    | branch name          | `false`      | `amd64`       |

`env_name` selects the GitHub **Environment** (`production`, `staging` or `preview`), which
is how per-environment secrets/vars are scoped: `DOCKER_REPO`,
`EXTRALIT_SERVER_IMAGE`, `HF_SPACE_ID`,
`DOCKER_USERNAME`/`DOCKER_PASSWORD`.

Note the environments carry **no protection rules and no branch policy**, so
`environment:` here is a scoping mechanism, not an approval gate. What actually
confines production access is the per-job `permissions:` block (§3).

### Job `build`
Builds the self-contained Space image **on top of the server image**:

```yaml
build-args: |
  EXTRALIT_SERVER_IMAGE=${{ vars.EXTRALIT_SERVER_IMAGE }}
  EXTRALIT_VERSION=${{ github.event_name == 'workflow_dispatch' && 'latest' || needs.resolve-env.outputs.image_tag }}
```

The [`Dockerfile`](../../extralit-hf-space/Dockerfile) does
`FROM ${EXTRALIT_SERVER_IMAGE}:${EXTRALIT_VERSION}` and layers on **Elasticsearch
8.17**, **Redis**, the **OCR/PDF-extraction** package, and a Procfile-based
multi-process runtime (elastic + redis + RQ workers + FastAPI). Pushed to
`extralit/extralit-hf-space` (production) or `extralitdev/extralit-hf-space`
(staging and preview), tagging `:latest` when `tag_latest=true`.

### Job `deploy-space`
Deploys by **committing to the Space repo**, not by restarting it. The Space is a
thin `FROM <pushed image>` Dockerfile; the job rewrites that `FROM` line to the
**digest** `build` just pushed and commits it, and HF rebuilds on the new commit.

```yaml
permissions:
  contents: read
  id-token: write          # mint the OIDC token; see below
env:
  HF_OIDC_RESOURCE: spaces/${{ vars.HF_SPACE_ID }}
  IMAGE_DIGEST: ${{ needs.build.outputs.image_digest }}
```
```python
after = re.sub(r"^FROM\s+\S+", f"FROM {repo}@{digest}", before, count=1, flags=re.M)
api.upload_file(path_or_fileobj=after.encode(), path_in_repo="Dockerfile",
                repo_id=space, repo_type="space", commit_message=f"Deploy {pin}")
```

**Why a commit and not `restart_space()`.** The restart API answers **401** to an
OIDC token: a repo publisher grants *write access to that repo*, and restarting is
a runtime operation rather than a repo write. Committing is what the credential is
for, and is HF's own
[documented GitHub Actions pattern](https://huggingface.co/docs/hub/en/spaces-github-actions).
A 401 here is specifically the restart endpoint — a misconfigured publisher fails
earlier and differently, as `OIDCError`/`invalid_grant` from the exchange.

**Why a digest and not a tag.** When the `FROM` line was `:latest`, HF reused the
base image it had already built and never re-pulled — the job went green while the
Space served the old build. That is the v0.7.0 failure: it cycled
`RUNNING_APP_STARTING → RUNNING` and still reported 0.6.1. A digest cannot resolve
to a previously-built image, which retires the `factory_reboot=True` workaround
that used to paper over this.

Re-deploying an unchanged digest is a no-op commit and so triggers no rebuild; that
path skips the wait and asserts the Space's *current* stage is `RUNNING`, so an
earlier failed build is never reported as a green redeploy.

**This job holds no HF credential.** It authenticates with
[Trusted Publishers](https://huggingface.co/docs/hub/en/trusted-publishers):
GitHub Actions mints a short-lived OIDC id token, and HF exchanges it (RFC 8693)
for a token scoped to that one Space for ~1h. `huggingface_hub` does the whole
dance inside `get_token()` when `HF_OIDC_RESOURCE` is set, and raises `OIDCError`
rather than falling back to an ambient credential.

Each Space registers a publisher pinned to repo `Extralit/extralit-hf-space`,
branch `main`, workflow `build-hf-space.yml`. Those claims are satisfied by
*every* job in this file, so the `id-token: write` grant is deliberately scoped to
this job alone — `build` inherits only the workflow-level
`contents: read` and therefore cannot mint a token to exchange at all.

`HF_SPACE_ID` is the environment-scoped Space (see §5): the **`production`**
environment points at `extralit/public-demo` — the live public demo served at
**<https://extralit-public-demo.hf.space>** — the **`staging`**
environment points at `extralit-dev/develop`
(`extralit-dev-develop.hf.space`), and the **`preview`** environment points at
`extralit-dev/pr-201` (`extralit-dev-pr-201.hf.space`).

> **The Space `extralit-dev/develop` keeps its name.** It is a Hugging Face
> resource, not a git branch. The custom OAuth app is pinned to its
> `extralit-dev-develop.hf.space` callback, so renaming it breaks sign-in. This is
> the one place the word "develop" legitimately survives the trunk migration.

> **Sign-in on previews.** The preview address is fixed, so so sign-in can work there. The Space
> declares `hf_oauth: true`, and Hugging Face then supplies the OAuth app.

---

## 5. Environment & secret reference

The `build-hf-space.yml` jobs run with
`environment: ${{ resolve-env.outputs.env_name }}`, so `vars.*` and `secrets.*`
resolve **per environment**.

### `extralit/extralit-hf-space` — Environment **variables** (`vars.*`)

| Variable               | `production` environment      | `staging` environment           | `preview` environment           |
| ---------------------- | ----------------------------- | ------------------------------- | ------------------------------- |
| `DOCKER_REPO`          | `extralit/extralit-hf-space`  | `extralitdev/extralit-hf-space` | `extralitdev/extralit-hf-space` |
| `EXTRALIT_SERVER_IMAGE`| `extralit/extralit-server`    | `extralitdev/extralit-server`   | `extralitdev/extralit-server`   |
| `HF_SPACE_ID`          | `extralit/public-demo`        | `extralit-dev/develop`          | `extralit-dev/pr-201`           |

> `production` and `staging` were previously named `main` and `develop`. They were
> renamed so the names describe the deploy target rather than a branch, and
> survive any future branch rename.

> The `HF_SPACE_ID` values map to Space URLs `<owner>-<name>.hf.space`:
> `extralit/public-demo` → **extralit-public-demo.hf.space** (the public demo,
> deployed from `release`); `extralit-dev/develop` → extralit-dev-develop.hf.space
> (deployed from `main`); `extralit-dev/pr-201` → extralit-dev-pr-201.hf.space (deployed
> from the newest PR preview). Runtime `EXTRALIT_*` config is set in each Space's own
> settings; no workflow forwards it. There are **no** repo-level variables in this repo.

### `extralit/extralit-hf-space` — **Secrets** (names only)

| Secret            | Repo-level | `production` env | `staging` env | `preview` env |
| ----------------- | :--------: | :--------------: | :-----------: | :-----------: |
| `DOCKER_USERNAME` |     —      |        ✅        |      ✅       |      ✅       |
| `DOCKER_PASSWORD` |     —      |        ✅        |      ✅       |      ✅       |

No environment needs an `HF_TOKEN`: all three Spaces already exist, so Trusted Publishers
cover every deploy.

### `extralit/extralit` (monorepo)

- **Repo variables:** none.
- **Repo secrets:** `ANTHROPIC_API_KEY`, `GH_ACCESS_TOKEN`.
- **Environments:** `HuggingFace` (no vars/secrets of its own), `copilot`,
  `github-pages`.
- The server/SDK workflows reference secrets like `AR_DOCKER_USERNAME(_DEV)`,
  `AR_DOCKER_PASSWORD(_DEV)`, `GH_ACTIONS_REPOSITORY_DISPATCH`, `CODECOV_TOKEN`,
  `AR_PYPI_API_TOKEN`, and `HF_TOKEN_EXTRALIT_INTERNAL_TESTING`. These are **not**
  defined at the repo or `HuggingFace`-environment level — they are inherited
  from **organization-level** secrets via `secrets: inherit` (reading them
  requires the `admin:org` scope).
- `release.yml` additionally needs a token that can push to `main`, `release`, and
  tags — a GitHub App installation token or a PAT. `GITHUB_TOKEN` is **not**
  sufficient: pushes made with it emit no downstream `push` events, so the tag
  would never trigger the publish, docs, or GitHub-Release workflows. Under branch
  protection this identity also needs a push bypass.

### Workflow-internal GHA env vars (computed at run time)

Beyond the stored `vars.*`/`secrets.*` above, the deploy is driven by env vars
**computed inside the run** from the branch/event. These are what you read in
the Actions logs when debugging a deploy.

**Stage A — `extralit-server.build-docker-images.yml`** (`env:` set per
`is_release`):

| Env var                  | Release (`release` branch)       | Dev (`main` / PR)                 |
| ------------------------ | -------------------------------- | --------------------------------- |
| `IS_RELEASE`             | `true`                           | `false`                           |
| `PLATFORMS`              | `linux/amd64,linux/arm64`        | `linux/amd64`                     |
| `IMAGE_TAG`              | `v<package_version>`             | branch (cleaned) or `pr-N`        |
| `SERVER_DOCKER_IMAGE`    | `extralit/extralit-server`       | `extralitdev/extralit-server`     |
| `HF_SPACES_DOCKER_IMAGE` | `extralit/extralit-hf-space`     | `extralitdev/extralit-hf-space`   |
| `PUBLISH_LATEST`         | `inputs.publish_latest`          | `true` on `main`, else `false`    |
| `DOCKER_USERNAME/PASSWORD`| `AR_DOCKER_*` secrets            | `AR_DOCKER_*_DEV` secrets         |
| `DISPATCH_BRANCH`        | `github.ref_name`                | `github.ref_name`, or `<n>/merge` when `pr_number` set |

The optional `pr_number` input (set by `extralit-frontend.build-push-dev.yml`)
forces `IMAGE_TAG=pr-N`, `PUBLISH_LATEST=false`, and `DISPATCH_BRANCH=<n>/merge`.
The cross-repo `client-payload` carries the handoff state:
`tag` = `IMAGE_TAG`, `is_release` = `inputs.is_release`, `branch` =
`DISPATCH_BRANCH`.

**Stage B — `build-hf-space.yml`**:

| Env var / output            | Source                                    | Role in deploy                                  |
| --------------------------- | ----------------------------------------- | ----------------------------------------------- |
| `EVENT_NAME`                | `github.event_name`                       | `repository_dispatch` vs `workflow_dispatch`    |
| `PAYLOAD_TAG`               | `client_payload.tag`                      | → `image_tag`                                    |
| `PAYLOAD_BRANCH`            | `client_payload.branch`                   | trunk vs preview routing                         |
| `PAYLOAD_IS_RELEASE`        | `client_payload.is_release`               | **the** production signal; selects `production` env / multi-arch |
| `env_name` *(output)*       | resolved from payload                     | `environment:` → which `vars.*`/`secrets.*` load |
| `image_tag` *(output)*      | payload tag, or branch name (manual)      | Docker tag built & deployed                      |
| `tag_latest` *(output)*     | `true` on release/trunk                   | also tag/push `:latest`                          |
| `platforms` *(output)*      | `amd64` (staging, preview) / `amd64,arm64` (release) | buildx target platforms                        |
| `DOCKER_TAGS`               | `${DOCKER_REPO}:${IMAGE_TAG}[,:latest]`   | tags pushed by build job                          |
| `EXTRALIT_SERVER_IMAGE` *(build-arg)* | `vars.EXTRALIT_SERVER_IMAGE`    | base image the Space is built `FROM`             |
| `EXTRALIT_VERSION` *(build-arg)*      | `image_tag`, or `latest` (manual) | base image tag (→ Dockerfile `ARG`)              |

> The `extralit-hf-space` [`Dockerfile`](../../extralit-hf-space/Dockerfile)
> consumes the two build-args as `ARG EXTRALIT_SERVER_IMAGE` and
> `ARG EXTRALIT_VERSION`, resolving `FROM ${EXTRALIT_SERVER_IMAGE}:${EXTRALIT_VERSION}`.

---

## 6. Gotchas & operational notes

- **Nothing reaches production except a release.** Merging to `main` redeploys
  only `extralit-dev/develop`. `extralit/public-demo` moves when — and only when —
  `release.yml` is dispatched with `dry_run=false`.
- **Frontend changes don't auto-deploy the demo Spaces.** A commit touching only
  `extralit-frontend/**` runs `extralit-frontend.yml` (tests + SPA artifact) but
  does **not** run `extralit-server.yml` (path filter `extralit-server/**`).
  The live UI goes to Vercel via its native Git integration; the SPA baked into
  the server image only refreshes on the next server build, which picks up the
  latest successful **`main`** frontend artifact — always `main`, release builds
  included (see §3).
- **PR previews cover frontend too.** Marking a **non-fork** PR (server **or**
  frontend) **ready for review** triggers `extralit-frontend.build-push-dev.yml` →
  the shared `extralit-dev/pr-201`, replacing the previous preview. It does **not**
  rebuild on later pushes (by
  design); use **Actions → Deploy PR preview HF Space → Run workflow** with the
  `pr_number` to refresh. That manual path is also the only way to preview a
  **fork** PR (§3a). Previews are dev-org images and never touch `:latest` or
  production.
- **Two Docker orgs.** `extralit/*` = release (from `release`), `extralitdev/*` =
  dev (from `main`/PRs). The Space's `EXTRALIT_SERVER_IMAGE` env var picks which
  base it builds on.
- **A release fires `ci.yaml` three times.** The atomic push updates
  `main`, `release` and the `vX.Y.Z` tag at the same SHA. The `concurrency.group` is
  keyed on `github.sha` only for `main` and on `github.ref` otherwise, so those runs
  don't cancel each other. They do different work: `release` builds and
  ships the production image, the tag publishes to PyPI, and `main` rebuilds the
  dev Space — one extra dev-Space rebuild per release is the accepted cost.
- **Cross-repo token.** The handoff depends on
  `secrets.GH_ACTIONS_REPOSITORY_DISPATCH` (a PAT with dispatch rights on
  `extralit/extralit-hf-space`). If the Space stops updating after merges,
  check this token first.
- **Multi-arch only on release.** Trunk and PR builds are `linux/amd64` only;
  `arm64` is added only for `is_release` builds.
- **Manual recovery.** You can rebuild/redeploy the **staging** Space directly
  from the `extralit-hf-space` repo via **Actions → Build & Deploy HF Space → Run
  workflow** on `main`, bypassing the monorepo. To redeploy **production**, re-run the
  original dispatch-triggered run so its `client_payload` (and its `is_release`
  flag) is replayed — a fresh manual dispatch never resolves to production.

---

## 7. End-to-end summary

### Trunk → dev Space (`main`)

1. PR squash-merged to `main` touching `extralit-server/**`.
2. `ci.yaml` → `extralit-server.yml` → tests, downloads the prebuilt SPA, bundles it, builds wheel.
3. `build_docker_images` (`is_release=false`) → pushes
   `extralitdev/extralit-server:main` (+`:latest`), amd64.
4. `repository_dispatch(build-hf-space, {tag: main, is_release: false, branch: main})`.
5. `build-hf-space.yml` → `resolve-env` (env=`staging`) → builds
   `extralitdev/extralit-hf-space:main` `FROM` the server image.
6. `deploy-space` → commits the digest pin to `extralit-dev/develop`, which rebuilds.
7. Live at **<https://extralit-dev-develop.hf.space>**. **Production untouched.**

### Release → public demo (`release` + tag)

1. `gh workflow run release.yml -f version=X.Y.Z -f dry_run=false`.
2. `release.yml` verifies authorization and green CI on `main`, stamps the version
   via `scripts/bump_version.py set`, and pushes one commit to `main`, `release`,
   and `vX.Y.Z` **atomically**.
3. The `release` push and dispatch → `ci.yaml` → `extralit-server.yml` → `build_docker_images`
   (`is_release=true`) → `extralit/extralit-server:vX.Y.Z` (+`:latest`), amd64+arm64.
4. `repository_dispatch(build-hf-space, {tag: vX.Y.Z, is_release: true})`.
5. `build-hf-space.yml` → `resolve-env` (env=`production`) → builds
   `extralit/extralit-hf-space:vX.Y.Z` → `deploy-space` commits that image's
   digest to `extralit/public-demo`, which rebuilds.
6. In parallel, the **tag** push drives PyPI (`extralit`, `extralit-server`),
   versioned docs (`mike deploy X.Y` + `stable`), and the GitHub Release.
7. Public demo live at **<https://extralit-public-demo.hf.space>**.

### PR preview → shared Space (`pr-201`)

1. A PR touching `extralit-server/**` or `extralit-frontend/**` is marked **ready
   for review** (or run manually with `pr_number=N`).
2. `extralit-frontend.build-push-dev.yml` → downloads SPA + builds wheel (no pytest).
3. `build_docker_images` (`is_release=false`, `pr_number=N`) → pushes
   `extralitdev/extralit-server:pr-N` (amd64, no `:latest`).
4. `repository_dispatch(build-hf-space, {tag: pr-N, is_release: false, branch: N/merge})`.
5. `build-hf-space.yml` → `resolve-env` (env=`preview`) → builds
   `extralitdev/extralit-hf-space:pr-N`, then `deploy-space` commits that image's digest to
   **`extralit-dev/pr-201`**, which rebuilds.
6. Preview live at **<https://extralit-dev-pr-201.hf.space>** until the next preview
   replaces it.
