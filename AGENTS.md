# integracoes_customizadas

## Before any change: read pulse_platform

**In every session, before changing anything in this repository (code, documentation, CI, patches), read
[pulse_platform/docs/START-HERE.md](https://github.com/still-pulse/pulse_platform/blob/develop/docs/START-HERE.md)
and what it lists.** The private repository `still-pulse/pulse_platform` is the only home of the state, schedule,
decisions, plans, name maps and common conventions of all apps.

- Read it from the remote `develop`, never from `main`, an old clone or a copy:
  `gh api -H "Accept: application/vnd.github.raw" "repos/still-pulse/pulse_platform/contents/docs/START-HERE.md?ref=develop"`
- **No access? Stop and tell the owner.** Do not continue from memory or from this repository alone.
- Record state, plans and decisions there, not here. This repository keeps only how the app works, its ADRs, its product
  specifications and its changelog.

Dependencies of this app: `CLAUDE.md`.

## Lint and pre-commit

- Run `pre-commit install` once after cloning the repository.
- CI (`.github/workflows/linter.yml`, Python 3.12 in every job) runs pre-commit, semgrep and pip-audit. Semgrep runs a
  full scan of the repository (`semgrep scan --error`) on every run of the linter job; any finding fails it. A new
  `nosemgrep` needs an owner decision and a justification on the line above (ADR-003 decision 17).
- Lint and CI standardization decisions: [docs/adr-003-lint-and-ci-standardization.md](docs/adr-003-lint-and-ci-standardization.md).

## Versions, tags and language

Common rules, the same for every app: [repository-workflow.md](https://github.com/still-pulse/pulse_platform/blob/develop/docs/standards/repository-workflow.md).

## Language and naming

Common rules: [naming-conventions.md](https://github.com/still-pulse/pulse_platform/blob/develop/docs/standards/naming-conventions.md) and [fixtures-and-migrations.md](https://github.com/still-pulse/pulse_platform/blob/develop/docs/standards/fixtures-and-migrations.md). Specific to this app:

- Prefix `Integ ` for DocTypes, roles, Reports, Print Formats and Workspaces; Custom Fields on core DocTypes are `custom_integracoes_customizadas_<meaning>`.
- New patches are `sNN_<action_in_snake_case>` in `integracoes_customizadas/patches/`; the older ones are named by subject and are never renamed.
- Cross-app imports are declared in `required_apps` or guarded; see [docs/dependencies.md](docs/dependencies.md).
