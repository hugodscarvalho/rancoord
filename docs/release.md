# Release process

RanCoord publishes to PyPI only via a manually triggered GitHub Actions workflow using PyPI Trusted Publishing (OIDC) — there is no stored PyPI API token, and nothing publishes automatically on push or tag.

## One-time maintainer setup (not yet done — required before the first automated release)

1. On PyPI, open the `rancoord` project → **Settings** → **Publishing**.
2. Add a new GitHub Actions trusted publisher with:
   - **Owner:** `hugodscarvalho`
   - **Repository name:** `rancoord`
   - **Workflow name:** `release.yml`
   - **Environment name:** `pypi`
3. In the GitHub repository settings, create an environment named `pypi` (**Settings → Environments**) and, optionally but recommended, add required reviewers so every release needs explicit human approval before the publish job runs.
4. Do not create a PyPI API token for this workflow.

## Normal release flow

```sh
git checkout main
git pull --ff-only

uv sync --all-groups --all-extras
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest

# Bump the version in pyproject.toml (single source of truth):
uv version <NEXT_VERSION>

# Update CHANGELOG.md with the new version's changes.
# Update CITATION.cff's `version` and `date-released` to match.
# Commit via the normal reviewed PR workflow and merge to main.
```

Then, from the GitHub Actions tab, manually trigger `release.yml` (`workflow_dispatch`) against `main`. The workflow:

1. Reads the version from `pyproject.toml` and refuses to proceed if that version is already published on PyPI or already tagged in the repository.
2. Re-runs the full quality/test gate.
3. Builds the sdist and wheel exactly once.
4. Installs the built wheel in a clean environment and runs a smoke test.
5. Passes those exact, already-tested artifacts (not a rebuild) to a separate, least-privilege publish job that runs in the `pypi` environment and authenticates to PyPI via OIDC (`id-token: write`, no other elevated permissions).

A GitHub tag and release are created by the maintainer (or a minimal-permission follow-up job) after a successful publish — the workflow does not create them before publishing succeeds, so a failed run never leaves an orphaned tag pointing at an unpublished version.

## Recovering from a partial release

- **Quality gate or build failed:** nothing was published; fix the issue and re-run `workflow_dispatch`.
- **Build/smoke-test succeeded but publish failed:** PyPI rejects re-uploading the same version/files, so it is safe to re-run after fixing the underlying issue — the version-already-published check at the start of the workflow prevents a silent double-publish of different artifacts under one version number. If the version truly needs new content, bump to a new version instead of trying to overwrite a partial upload.
- **Publish succeeded but the tag/release step failed:** create the tag and GitHub release manually against the exact commit the workflow ran from; PyPI is the source of truth for "is this version out," not the tag.
