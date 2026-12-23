# ci-security-pipeline

Reusable GitHub Actions workflows that add a baseline of security checks to a repository: linting and tests across Python versions, dependency auditing, secret scanning of the whole git history, container and filesystem scanning with Trivy, and Terraform validation. Plus templates for Dependabot and branch protection.

I built this so my other repositories share one set of CI definitions instead of copying a workflow into each. Projects that build security *in* stand out, which is the point of the whole portfolio.

## What's here

| Workflow (`.github/workflows/`) | Does |
|---|---|
| `python-ci.yml` | ruff lint, tests on several Python versions, `pip-audit` of `requirements.txt` or of the `[project]` table in `pyproject.toml` |
| `secrets-scan.yml` | gitleaks over the full git history |
| `container-scan.yml` | Trivy scan of the filesystem or a built image |
| `terraform-ci.yml` | `terraform fmt`, `validate`, and tflint (no plan/apply, no credentials) |

Each is a **reusable workflow** (`on: workflow_call`), so a repository calls it instead of copying it.

## Using it from another repository

Copy [examples/caller-python.yml](examples/caller-python.yml) into the repo as `.github/workflows/ci.yml` (in a fork, replace `ele404` with your own account):

```yaml
jobs:
  python:
    uses: ele404/ci-security-pipeline/.github/workflows/python-ci.yml@main
    with:
      python-versions: '["3.9", "3.13"]'
      test-command: 'python -m unittest discover -v'
  secrets:
    uses: ele404/ci-security-pipeline/.github/workflows/secrets-scan.yml@main
```

Two things to know about `python-ci.yml`:

- **Other manifests are not audited.** With poetry, a Pipfile or only a lock file, the job prints a warning and writes "Dependency audit NOT RUN" in the run summary. Set `require-dependency-audit: true` to make it fail instead.
- **`test-command` runs in a shell as it is.** It is code written by the maintainer of the calling repository: never build it from issue titles, branch names or other text a stranger can choose.

[examples/caller-container.yml](examples/caller-container.yml) shows building an image, scanning it, and leaving the push to a job that needs a human approval.

## Supply-chain safety is the point, not an afterthought

A security pipeline that is itself insecure is worse than none. Two decisions here:

- **Trivy is pinned to a commit SHA.** `aquasecurity/trivy-action` was compromised in March 2026 (CVE-2026-33634): almost all its tags were force-pushed to malicious commits that stole CI secrets. This repo pins it to the SHA the vendor published as safe, never a floating tag. Full explanation in [docs/pinning-actions.md](docs/pinning-actions.md).
- **Minimal permissions.** Every workflow sets `permissions: contents: read`. A workflow gets no more access to your repository than it needs.

All the actions are pinned to a SHA and the tools to an exact version. The `dependabot.yml` template keeps pinned actions current through reviewed pull requests.

## Templates

- [examples/dependabot.yml](examples/dependabot.yml) — weekly updates for pip, GitHub Actions and Docker, as reviewed pull requests.
- [docs/branch-protection.md](docs/branch-protection.md) — how to require these checks before anything reaches `main`.

## A note on testing

`tests/` checks the pins and runs the dependency-audit step against a fake `pip-audit`; the CI of this repository runs them. Every workflow here (and the example callers) passes `actionlint`, which checks the syntax, the `${{ }}` expressions and, through shellcheck, the shell in each `run:` step. Every action version used was checked to exist, and all of them run on Node 24, since GitHub is retiring Node 20. A reusable workflow can only really be exercised by a repository calling it on GitHub, so that is still the final test: if a run fails, the error in the Actions tab says what to fix.

## Why these checks

| Check | Catches |
|---|---|
| Lint (ruff E9,F) | Syntax errors and undefined names before they merge |
| Tests across versions | Code that works on 3.13 but breaks on the 3.9 found on older lab machines |
| pip-audit | Dependencies with known CVEs |
| gitleaks (full history) | Secrets committed once and "deleted" (they stay in the history) |
| Trivy | Known vulnerabilities in container images and IaC |
| terraform validate / tflint | Broken or sloppy infrastructure code before apply |

## License

MIT, see [LICENSE](LICENSE).
