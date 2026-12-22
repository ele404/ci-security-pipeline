# Pinning GitHub Actions to a commit SHA

## Why

When a workflow says `uses: some/action@v2`, the `v2` tag is a label that the action's owner can move. If their account is compromised, an attacker can force-push `v2` to a malicious commit, and every workflow using `@v2` runs the attacker's code with your repository's secrets.

This is not theoretical. In March 2026 `aquasecurity/trivy-action` was compromised (CVE-2026-33634): almost all of its version tags were force-pushed to malicious commits that stole CI secrets. A workflow pinned to `@master` or `@v0.xx` would have run the malicious code; one pinned to a specific commit SHA would not.

## The rule

Pin third-party actions to a full 40-character commit SHA, with the version in a comment:

```yaml
# bad: the tag can be moved under you
- uses: aquasecurity/trivy-action@master

# good: a specific commit that cannot change
- uses: aquasecurity/trivy-action@57a97c7e7821a5776cebc9bb87c984fa69cba8f1  # v0.35.0
```

A SHA is immutable: it always points at the same code. The comment tells you (and Dependabot) which version it is.

## How to find the SHA

For a version you trust, on the action's GitHub page open the tag or release, and copy the full commit SHA it points to. Or with the API:

```
gh api repos/OWNER/ACTION/git/refs/tags/VERSION
```

Verify it against the project's release notes or an advisory before trusting it.

## In this repository

- `aquasecurity/trivy-action` is pinned to `57a97c7e7821a5776cebc9bb87c984fa69cba8f1`, the commit the Aqua advisory published as safe (v0.35.0) after the incident. Do not change it to a floating tag.
- `actions/checkout`, `actions/setup-python`, `hashicorp/setup-terraform` and `gitleaks/gitleaks-action` are shown with version tags (`@v5`, `@v6`, `@v4`, `@v3`) for readability. In a real repository, pin these to SHAs too. GitHub's own `actions/*` are lower risk than small third-party actions, but the safest policy is to pin everything.

## Keeping pinned actions current

Pinning to a SHA freezes the version, so you must update it deliberately. The `dependabot.yml` template in `examples/` has a `github-actions` ecosystem entry: Dependabot opens a pull request when a newer version exists, updating the SHA and the comment, and you review and merge it. That gives you both safety (nothing moves on its own) and freshness (you are told when to update).
