# ADR-006: Phase 2: name of the Role created by the app

Status: proposed (merge needs L5, staging).

## Context

ADR-005 renamed Reports, Print Formats, Cards and Workspaces. The only Role the app creates, `Usuário Jurídico`, stayed
in Portuguese. A Role is a persisted name: it is assigned to users (Has Role) and listed in the permissions of the Legal
DocTypes and Reports and in the Legal Workspace. No other app of the bench cites it.

## Decision

| Old | New |
|---|---|
| Usuário Jurídico | Integ Legal User |

- Patch `s04_rename_roles` (`[pre_model_sync]`): `frappe.rename_doc` rewrites the links and the `role_name` field. When
  the old and the new Role both exist the old one is merged into the new, so no user loses access.
- Hybrid rule (owner decision): the step runs when the old name exists exactly. If the new name also exists exactly, the
  old Role is merged into it (Has Role, Custom DocPerm and Workflow links move, the old Role is deleted). If only the new
  name exists under an accent-insensitive match, the step is skipped and logged (Error Log title `s04_rename_roles skipped`). If only an
  accent/case variant of the old name exists, the step is also skipped and logged (same title). Otherwise it is a plain rename.
  Why not skip when the new name exists: a Role created by hand, or a previous migrate that synced fixtures without running
  s04 (for example a failed or partial migrate), can create `Integ Legal User` before this patch runs; a plain skip would
  leave the users with the old Role and no access to the Legal module. In a normal migrate fixtures sync after all patches.
- The exact-name check uses no hand-written SQL: `frappe.get_all` plus an exact Python comparison, because
  `frappe.db.exists` ignores accents and case.
- Code, DocType and Report JSON permissions, the fixture, the export filter in `hooks.py`, tests and documentation use
  the new name.

## Consequences

- Not rewritten (outside the repository): Server Scripts, Custom Scripts, saved Reports and hand-written Notifications that
  cite the Role as free text. Search the real site before L5.
- Whoever has the old Role keeps it under the new name; no permission is added or removed.
- Rollback: restore the backup taken before `bench migrate`. There is no reverse patch.

## Open items

- The Role Profile named `Usuário Jurídico` keeps its accented name (only its Has Role rows are rewritten) and needs its
  own decision.
- Duplicate Custom DocPerm rows after a merge (owner decision, 2026-11-30): rows identical in parent, permlevel and every
  permission flag (including `if_owner`) are deduplicated, keeping the oldest row (lowest `creation`, then `name`). Rows that
  differ in any flag are NOT merged nor deleted (OR-merging permissions is a business decision); they are logged as
  `s04_rename_roles: duplicate Custom DocPerm` with the (parent, permlevel, if_owner) groups; a role may validly hold an
  `if_owner=0` and an `if_owner=1` row at the same permlevel, so `if_owner` is part of the grouping key. This answers conditions 4 and 5 of PR #27:
  identical duplicates are removed, differing ones are logged, and a variant-only old Role is logged as skipped.

## Evidence

Tests (`tests/test_role_names.py`), L3/L4 on the production baseline (users keep the role, second migrate identical,
restore identical to before). L5 (real staging) is pending.
