# ADR-011: Phase 2, wave 5 of the DocTypes: the disability type catalogue and its child table renamed to the `Integ` prefix

- Status: proposed (merge needs L5, human staging, and the `rh_brasil` compatibility change merged first).
- Date: 2026-12-17
- Map and prefix approved by the owner on 2026-12-17.

## Context

`Tipo de Deficiencia` and `Tipo de Deficiencia Item` are shipped by this app since v4.0.0 (see the CHANGELOG: the
Employee Custom Field `custom_tipo_de_deficiencia`, a Table MultiSelect, pointed to a child DocType that only existed in
the production database, so on a new site the `custom_field.json` fixture failed with "DocType Tipo de Deficiencia Item
not found"). They are the last DocTypes of the app with Portuguese names outside the legacy WhatsApp/Bionexo set, and
their class names (`TipodeDeficiencia`) are malformed (ADR-004). The standard is the one of
[naming-conventions.md](https://github.com/still-pulse/pulse_platform/blob/develop/docs/standards/naming-conventions.md) ("Domain prefixes" and "Renaming persisted names"): `Integ` prefix, English, ASCII,
singular Title Case, child tables ending in `Item`.

## Decision

| Old DocType | New DocType | Folder | pt-BR name (`translations/pt-BR.csv`) |
| --- | --- | --- | --- |
| Tipo de Deficiencia | Integ Disability Type | `integ_disability_type` | Tipo de Deficiencia |
| Tipo de Deficiencia Item (child, Table MultiSelect `Employee.custom_tipo_de_deficiencia`) | Integ Disability Type Item | `integ_disability_type_item` | Tipo de Deficiencia Item |

Classes `IntegDisabilityType` and `IntegDisabilityTypeItem`. The child keeps its single Link field
`tipo_de_deficiencia`, now with options `Integ Disability Type`. The Employee Custom Field keeps its fieldname
`custom_tipo_de_deficiencia` (field renames are out of scope) and its label; its `options` become
`Integ Disability Type Item` in `fixtures/custom_field.json` and in the database. The child rows keep
`parenttype = 'Employee'` and `parentfield = 'custom_tipo_de_deficiencia'`: only the table name changes. Record names
(`autoname: format:{nome}`) and the fieldname `nome` are unchanged.

### Patch `integracoes_customizadas.patches.s09_rename_disability_type_doctypes` (`[pre_model_sync]`)

Registered after `s08`. Same structure as `s06`-`s08`: for each pair (catalogue, then child)
`frappe.rename_doc("DocType", old, new, force=True)` when the old name exists exactly
(`SELECT 1 FROM tabDocType WHERE BINARY name = BINARY %s`, parameterized) and the new one does not; skip when only the
new one exists; stop with an error before any rename when both exist (manual merge) or when the old DocType exists and
a table under the new name exists without its DocType (leftover of a partial restore, the s07 guard). Developer mode is
switched off inside the patch so `rename_doc` never exports JSON under the old folder names.

Checklist of `naming-conventions.md` ("Renaming persisted names") and of the previous waves:

| Item | Status |
| --- | --- |
| Table rename (`RENAME TABLE`), DocField/DocPerm rows | done by `rename_doc` (L3) |
| Link options of the child (`tipo_de_deficiencia`) | done by `rename_doc`; JSON updated (L3) |
| Employee Custom Field `custom_tipo_de_deficiencia` `options` (Table MultiSelect) | done by `rename_doc`, plus an exact-match pass in the patch (covers a site where the child is already renamed and the field is not); fixture updated, so the fixture sync (`force`) after the model sync writes the same value (L3) |
| Property Setters on `Employee.custom_tipo_de_deficiencia` | an `options` Property Setter is moved by `rename_doc` and by the same exact pass; other properties (L3: `in_standard_filter`) untouched (L3) |
| Property Setters / Custom Fields on the renamed DocTypes (`doc_type`, `dt`) | done by `rename_doc` (L3) |
| `parenttype` of the child rows | unchanged by design (`Employee`); no pass needed (L3: rows grouped by `parenttype`/`parentfield` equal to "before", the control row with `Outro Pai` kept) |
| Role permissions (DocPerm), Custom DocPerm | done by `rename_doc` (L3) |
| Link-to-DocType values: Version, Comment, File, Notification, Report `ref_doctype`, Number Card `document_type` | done by `rename_doc` (L3) |
| Workspace `Integ Integrations`, card `Cadastros` (`workspace_links.py`) | `link_to` moved by `rename_doc` (Dynamic Link); `WORKSPACES` lists the new name, so `ensure_workspaces` adds no duplicate; the link label stays `Tipo de Deficiencia` on sites that already have it (L3) |
| Workspace `content`, saved Report `json`, Number Card / Dashboard Chart filters | done by the patch (exact-value JSON replace; block labels such as `shortcut_name` never touched) (L3) |
| `__UserSettings`, `List View Settings`, `__global_search`, Deleted Document, `__Auth` (guard, no Password field) | done by the patch (L3) |
| Standard Reports, Number Cards, Dashboard Charts of the app | none references these DocTypes |
| Naming series | not applicable: named by `nome` |
| Server/Client Scripts, Notification texts, query Reports | listed only in the migrate output (L3: the seeded Notification condition was listed); search the production site before L5 |
| Whitelisted paths | none in the renamed controller modules (empty `Document` subclasses): no alias module needed |
| Version `data` of Employee | historical child-row snapshots keep the old `doctype` string inside the JSON; not rewritten (history only, as in the previous waves) |

### Fresh install and fixture order

On a new site `install_app` runs `sync_for` (every DocType of the app, including both renamed folders) before
`sync_fixtures`, so the Custom Field fixture with `options: Integ Disability Type Item` finds its child DocType; the
"DocType ... not found" failure of v4.0.0 is not reintroduced. On `migrate` the order is `[pre_model_sync]` patches
(`s09`), model sync, `[post_model_sync]` patches, fixtures. Frappe 15 marks every patch as executed at install
(`set_as_patched`), so `s09` does not run on a new site. Proven on a throwaway site (see Verification).

### Legacy patches

No patch of the app (legacy or `sNN`) other than `s09` cites these names; nothing to guard.

## Consumers

- `rh_brasil` `rh_indicadores/cadastro.py` line 98 (`origin/develop`) reads `Tipo de Deficiencia Item` by name (only
  when the Employee field exists). A separate compatibility PR (branch `claude/phase2-integ-w5-compat` in `rh_brasil`)
  **must merge first**; then this PR. Its `fixtures/custom_field.json` line 568 only uses the fieldname
  (`insert_after: custom_tipo_de_deficiencia`), unchanged.
- `pulse_platform/tools/dev-data` (tool, not an app): `seeders/integracoes_customizadas.py` line 190,
  `tests/test_seeder_integracoes_customizadas.py` line 586 and `BENCH_CHECKLIST.md` lines 88-89: follow-up there, not
  edited here.
- No other repository of the set (`origin/develop` of assinatura_eletronica, bhcl_site, busca_cnpj, clm, pdf_ocr,
  pulse_finance, pulse_gestor, pulse_process) nor `pulse_mobile` (HEAD) cites the two names in code; `rh_brasil` also
  cites them in its ADR 0008 and `docs/dependencies.md` (prose).

## Verification ladder

Evidence (2026-12-17, local `dev` site, Frappe 15); numbers and the L5 SQL list are in the PR.

- [x] L0: ruff check/format, compileall, JSON parse (63 files), grep of old literals (left only in `s09` and its test,
  the pt-BR values in `translations/pt-BR.csv`, the field labels, CHANGELOG/ADR history), semgrep (frappe rules +
  `r/python.lang.correctness`) 0 findings; `nosemgrep` count unchanged (4 in code).
- [x] L1/L2 on `dev` (not on an empty CI site; the CI preparation `tests.site_setup.criar_doctypes_stub` was run):
  on the clean `origin/develop` DB migrated to this branch, 304 tests, 1 failure, 1 skipped; the control on
  `origin/develop` code has the same failure (292 tests): `test_access_policy` (DocTypes of other apps without a
  workspace shortcut, site data). With the L3 seed loaded, 304 tests, the same 1 failure (control on `origin/develop`:
  292, the same 1). The 12 tests of `test_s09_rename_disability_type_doctypes` pass.
- [x] L3: seeded on `origin/develop` code (4 disability types and one deleted; 3 Employees with 0, 1 and 2 rows; a
  control row with `parenttype` `Outro Pai`; Comment, Version, File, 3 Property Setters (two on the Employee field, one
  `options`), Custom DocPerm, Number Card, Notification, saved Report, `__UserSettings` x2, List View Settings, Deleted
  Document, Workspace with shortcut/link/content). After `migrate`, compared with "before" mapped old -> new: only
  comparator artifacts (labels the patch correctly keeps: the Custom Field label, the workspace link label and the
  `shortcut_name`). No old DocType or table remains; Employee rows and the Custom Field options moved; the seeded
  Notification condition was listed. Post-migrate (rolled back): `getdoc("Employee")` loads 0/1/2 rows of
  `Integ Disability Type Item`; an Employee saves with a new row (`parenttype` `Employee`); the catalogue lists and
  searches.
- [x] L4: second `migrate` identical (0 differing sections); restore of the "before" dump identical to "before" (0);
  a migrate after the restore identical to the first (0).
- [x] Fresh install on a throwaway site `w5fresh` (created and dropped under the lock): `bench new-site` +
  `install-app integracoes_customizadas` (pulls erpnext, hrms, busca_cnpj, rh_brasil) in 178 s, rc 0, no "not found":
  both new DocTypes exist (the child `istable`), no old one; the fixture created `Employee-custom_tipo_de_deficiencia`
  (Table MultiSelect, options `Integ Disability Type Item`); the child links `Integ Disability Type`; `s09` recorded as
  executed.
- [x] The `dev` site was left on the clean `origin/develop` dump taken in this task and the main checkout detached at
  `origin/develop`.
- [ ] L5: **pending** (human staging), after the `rh_brasil` compatibility PR. Before it, search the production site for
  Server Scripts, Client Scripts, Notifications and query Reports that cite the old names (the patch prints them) and
  run the SQL list of the PR.

## Rollback

Restore the pre-migrate backup and deploy the previous release (with the previous `rh_brasil`, or the compatibility
change, which reads both names). There is no reverse patch.
