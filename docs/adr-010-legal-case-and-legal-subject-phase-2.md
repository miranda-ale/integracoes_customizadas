# ADR-010: Phase 2, wave 4 of the DocTypes: the legal case, its subject and movement tables and the legal subject catalogue renamed to the `Integ` prefix

- Status: proposed (merge needs L5, human staging, and the `rh_brasil` compatibility change merged first).
- Date: 2026-12-15
- Map and prefix approved by the owner on 2026-12-15.

## Context

[ADR-009](adr-009-legal-case-children-and-datajud-phase-2.md) (wave 3) renamed seven child tables of the legal case and
the DataJud DocTypes, and left the parent `Processo Judicial`, its children `Processo Judicial Assunto` and
`Processo Judicial Movimento` and the catalogue `Assunto Judicial` for this wave, because `rh_brasil`
(`separation_history.py`) reads them by name. The standard is the one of [naming-conventions.md](https://github.com/still-pulse/pulse_platform/blob/develop/docs/standards/naming-conventions.md) ("Domain
prefixes" and "Renaming persisted names"): `Integ` prefix, English, ASCII, singular Title Case, child tables ending in
`Item`.

## Decision

| Old DocType | New DocType | Folder | pt-BR name (`translations/pt-BR.csv`) |
| --- | --- | --- | --- |
| Processo Judicial | Integ Legal Case | `integ_legal_case` | Processo Judicial |
| Processo Judicial Assunto (child, Table MultiSelect `assuntos`) | Integ Legal Case Subject Item | `integ_legal_case_subject_item` | Processo Judicial Assunto |
| Processo Judicial Movimento (child, Table `movimentos`) | Integ Legal Case Movement Item | `integ_legal_case_movement_item` | Processo Judicial Movimento |
| Assunto Judicial | Integ Legal Subject | `integ_legal_subject` | Assunto Judicial |

After this wave every child row of the case (the two tables above and the seven of ADR-009) has
`parenttype = 'Integ Legal Case'`; `parentfield` does not change. Field labels, fieldnames (`assuntos`, `movimentos`,
`assunto`, `processo_relacionado`...), record names (the case is named by `datajud_id`, the subject by `codigo`; no
naming series), the Module Def `Juridico`, the Dashboard Chart Source `Assuntos Judiciais`, the Workspace labels
(`Processo Judicial` shortcut, `Assuntos Judiciais` link), the scheduler paths and the whitelisted module paths
(`juridico.datajud`, `juridico.party`, `juridico.dashboard`, `juridico.indicators`) keep their names.

### Patch `integracoes_customizadas.patches.s08_rename_legal_case_doctypes` (`[pre_model_sync]`)

Registered after `s07`. Same structure as `s06`/`s07`: for each pair (catalogue, the two children, then the parent)
`frappe.rename_doc("DocType", old, new, force=True)` when the old name exists exactly
(`SELECT 1 FROM tabDocType WHERE BINARY name = BINARY %s`, parameterized) and the new one does not; skip when only the
new one exists; stop with an error before any rename when both exist (manual merge) or when the old DocType exists and
a table under the new name exists without its DocType (leftover of a partial restore, the s07 guard). Developer mode is
switched off inside the patch so `rename_doc` never exports JSON under the old folder names. It also stops before any
rename when a legacy patch that reads the old names is not recorded (see "Legacy patches").

Checklist of `naming-conventions.md` ("Renaming persisted names") and of the previous waves:

| Item | Status |
| --- | --- |
| Table rename (`RENAME TABLE`), DocField/DocPerm rows | done by `rename_doc` (L3) |
| Table options of the parent (`assuntos`, `movimentos`), Link options (`processo_relacionado` self link, `assunto` of the subject child, a Custom Field linking the subject) | done by `rename_doc` and in the JSON (L3) |
| `parenttype` of the child rows | explicit pass over the nine child tables of the case plus every Table field of the parent (standard and custom); exact match in Python, so rows of another parent and case variants are kept (L3: all nine tables grouped by `parenttype`/`parentfield` equal to "before" with `Processo Judicial` mapped to `Integ Legal Case`; two control rows with `Outro Pai` kept) |
| Role permissions (DocPerm), Custom DocPerm | done by `rename_doc` (L3) |
| Link-to-DocType values: Version, Comment, File, ToDo, DocShare, Event Participants, Communication, Notification, Report `ref_doctype`, Number Card / Dashboard Chart `document_type` | done by `rename_doc` (L3) |
| Property Setters (`doc_type`), Custom Fields (`dt`, `options`) | done by `rename_doc` (L3) |
| Workspace `Integ Legal` links and shortcut (Dynamic Link) | done by `rename_doc`; the standard `integ_legal.json` uses the new `link_to` (labels unchanged) (L3) |
| Workspace `content`, saved Report `json`, Number Card / Dashboard Chart filters | done by the patch (exact-value JSON replace; block labels such as the `Processo Judicial` shortcut name never touched) (L3) |
| Standard Reports (5 `ref_doctype`), Number Cards (3), Dashboard Charts (6 `document_type`), Dashboard Chart Source `Assuntos Judiciais` (code) | JSON and code updated, `modified` bumped (L3) |
| `__UserSettings`, `List View Settings`, `__global_search`, Deleted Document, `__Auth` (guard, no Password field) | done by the patch (L3) |
| Naming series | not applicable: both named by a field |
| DocType `links` (connections) | the case dashboard (`integ_legal_case_dashboard.py`, `processo_relacionado`) and the Employee/Customer/Supplier/Contact connections (`juridico/dashboard.py`) are code, updated |
| Server/Client Scripts, Notification texts, query Reports | listed only in the migrate output (L3: the seeded Notification condition was listed); search the production site before L5 |
| Whitelisted paths | no `@frappe.whitelist` function lives in the renamed controller modules; JS calls `juridico.datajud.*`, `juridico.party.*`, unchanged: no alias module needed |

### Legacy patches

None is edited. On a fresh site Frappe 15 records every patch of the app as executed at install
(`install_app(set_as_patched=True)`), so none of them runs there. On an upgraded site they are already recorded (all
eight are recorded on `dev`). Each reads an old name and, run after `s08`, would find no old DocType:

| Patch (`[post_model_sync]`) | Old names read | If it ran after `s08` |
| --- | --- | --- |
| `normalize_processo_judicial_permissions` | `Processo Judicial` (Custom DocPerm) | no-op (`exists("DocType", ...)` guard), fix skipped |
| `enable_processo_judicial_cadastro` | `Processo Judicial` (Custom DocPerm, CNJ mask) | no-op, fix skipped |
| `backfill_assuntos_judiciais` | `Processo Judicial Assunto` | no-op, backfill skipped (L2: its test now asserts the no-op) |
| `alinhar_permissoes_processo_judicial` | `Processo Judicial` (Custom DocPerm) | permission part skipped; Role Profile part still runs |
| `backfill_parte_vinculada_processo_judicial` | `Processo Judicial` | no-op, fix skipped |
| `definir_natureza_processo_judicial` | `Processo Judicial` | no-op, fix skipped (L2: its test now asserts the no-op) |
| `migrar_parte_para_tabela_processo_judicial` | `Processo Judicial`, `Processo Judicial Parte` | no-op (already unable to run since ADR-009) |
| `remover_contencioso_orfaos` | `frappe.db.exists("Processo Judicial", ...)` | could fail on the missing table |

A real path exists only on a site that skips releases (one of them not yet recorded while the old parent exists). To
avoid a silent loss of those data fixes without editing them, `s08` checks `Patch Log` first and, in that case, stops
before any rename with the list of missing patches: such a site migrates first to the release before this wave, then
to this one (L3: rehearsed on `dev` by deleting the `backfill_assuntos_judiciais` row; the migrate stopped with the
message and no DocType was renamed).

## Consumers

- `rh_brasil` `separation_history.py` (`origin/develop`): `_assunto_nomes` reads `Assunto Judicial` (line 341),
  `processos_judiciais` reads `Processo Judicial` (349, 371, 379, 384), `Processo Judicial Assunto` (368) and
  `Processo Judicial Movimento` (374) and filters `parenttype = 'Processo Judicial'` (369, 375). A separate
  compatibility PR (branch `claude/phase2-integ-w4-compat` in `rh_brasil`) **must merge first**; then this PR.
- `pulse_platform/tools/dev-data` (tool, not an app): `seeders/integracoes_customizadas.py` lines 8, 203, 312, 433, 507,
  577, 606, 663, 1129 and `tests/test_seeder_integracoes_customizadas.py` lines 357, 381, 385, 387, 430, 587; and
  `BENCH_CHECKLIST.md` line 88: follow-up there, not edited here.
- No other repository of the set (`origin/develop` of assinatura_eletronica, bhcl_site, busca_cnpj, clm, pdf_ocr,
  pulse_finance, pulse_gestor, pulse_process, theme_bhcl_erp_next) nor `pulse_mobile` (HEAD) cites the four names in
  code; `busca_cnpj` cites the old folder path `juridico/doctype/processo_judicial/` in its README/dependencies prose
  (history), and `clm` only in its standardization ledger.

## Verification ladder

Evidence (2026-12-15, local `dev` site, Frappe 15); numbers and the L5 SQL list are in the PR.

- [x] L0: ruff check/format, compileall, JSON parse (63 files), grep of old literals (left only in the legacy patches,
  `s03`/`s07`/`s08` and their tests, the pt-BR values in `translations/pt-BR.csv`, Workspace labels, CHANGELOG/ADR
  history and the "renamed from" sentences), semgrep (frappe rules + `r/python.lang.correctness`) 0 findings;
  `nosemgrep` count unchanged (4).
- [x] L1/L2 on `dev` (not on an empty CI site; the CI preparation `tests.site_setup.criar_doctypes_stub` was run):
  on the clean `origin/develop` DB migrated to this branch, 292 tests, 1 failure, 1 skipped; the control on
  `origin/develop` code has the same failure (280 tests): `test_access_policy` (DocTypes of `pulse_gestor`/`payments`
  without a workspace shortcut, site data). With the L3 seed loaded, 292 tests, 5 failures, the same 5 as the control
  on `origin/develop` (280): the 4 extra are caused by the seeded Custom DocPerm on the case (it replaces the JSON
  permissions). The 12 tests of `test_s08_rename_legal_case_doctypes` and the 11 of `test_s07` pass. Skipped:
  `test_migracao_da_parte_atual_e_idempotente` (ADR-009).
- [x] L3: seeded on `origin/develop` code (4 cases with rows in all 9 child tables, 7 subject and 7 movement rows; 4
  legal subjects, one deleted; control rows with `parenttype` `Outro Pai` in the movement and party tables; Comment x2,
  File, Version x2, ToDo, DocShare, 2 Property Setters, 2 Custom Fields (one on the case, one Link to the subject on the
  party child), Custom DocPerm, Number Card, Dashboard Chart, Notification, saved Report, `__UserSettings` x2, List View
  Settings, Deleted Document, Workspace with shortcut/link/content). After `migrate`, compared with the same "before"
  dump migrated by `origin/develop` code (control: its `after_migrate` fills `doctype_parte` and the movement
  `descricao` of the seeded rows in both runs): only comparator artifacts (sort order of mapped names, and the comparator
  also mapping the `Processo Judicial` labels that the patch correctly keeps). No old DocType or table remains; the
  9 child tables grouped by `parenttype`/`parentfield` all `Integ Legal Case` (the control rows keep `Outro Pai`);
  all external references moved; 1063 tables before and after; the seeded Notification condition was listed.
- [x] Post-migrate check (rolled back): the case loads its 9 tables under the new names; list count 4; the cases
  list report filters by subject (4); the `Assuntos Judiciais` chart source and the indicators read the new names;
  `_registrar_assunto` creates an `Integ Legal Subject`; `alertar_prazos` sends 2 alerts.
- [x] L4: second `migrate` identical (0 differing sections); restore of the "before" dump identical to "before" (0);
  a migrate after the restore identical to the first (0).
- [x] Legacy-patch guard: on the "before" dump with the `backfill_assuntos_judiciais` row removed from `Patch Log`, the
  migrate stopped in `s08` with the message and the four old DocTypes were still there.
- [x] The `dev` site was left on the clean `origin/develop` dump taken in this task (1063 tables) and the main checkout
  detached at `origin/develop`.
- [ ] L5: **pending** (human staging), after the `rh_brasil` compatibility PR. Before it, search the production site for
  Server Scripts, Client Scripts, Notifications and query Reports that cite the old names (the patch prints them),
  check that the eight legacy patches are in `Patch Log`, and run the SQL list of the PR.

## Rollback

Restore the pre-migrate backup and deploy the previous release (with the previous `rh_brasil`, or the compatibility
change, which reads both names). There is no reverse patch.
