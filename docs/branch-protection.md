# Protecting the main branch

CI only helps if broken or unreviewed code cannot reach `main`. The workflows in this repository are the checks; branch protection is what makes them required.

On GitHub: repository **Settings → Branches → Add branch ruleset** (or "Branch protection rule") for `main`.

## Settings that matter

- **Require a pull request before merging.** No direct pushes to `main`. For a solo portfolio repo this feels heavy, but it is how real teams work, and it is what a reviewer expects to see.
- **Require status checks to pass before merging**, and select the CI jobs (lint, test, secrets scan). A pull request that fails CI then cannot be merged.
- **Require branches to be up to date before merging**, so checks run against the latest `main`.
- **Require conversation resolution** if you use review comments.
- **Do not allow bypassing the above**, including for administrators, if you want the rule to mean something.

## For a solo portfolio

You are the only author, so "require a pull request" and "require review" can slow you down. A reasonable middle ground:

- Require status checks (CI must pass).
- Require a pull request, but allow yourself to approve your own (or allow admin merge).

Even this much shows a reviewer that you know how the controls work. The commit history will show small pull requests with green checks, which is exactly the signal you want.

## What this looks like to someone reviewing your GitHub

A repository where every change came through a pull request with passing CI reads very differently from one with everything pushed straight to `main`. It is a small, free signal that you work the way a team works.
