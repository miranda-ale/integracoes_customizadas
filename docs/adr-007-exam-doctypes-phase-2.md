# ADR-007: Phase 2, wave 1 of the DocTypes: the Provas DocTypes renamed to the `Integ` prefix

- Status: proposed (merge needs L5, human staging).
- Date: 2026-12-09
- Map and prefix approved by the owner on 2026-12-09.

## Context

[ADR-004](adr-004-language-and-naming-standardization.md) left the persisted names for Phase 2;
[ADR-005](adr-005-persisted-names-phase-2-wave-2.md) renamed the Reports, Print Formats, Cards and Workspaces and
[ADR-006](adr-006-role-names-phase-2.md) the Role. The standard ([naming-conventions.md](https://github.com/still-pulse/pulse_platform/blob/develop/docs/standards/naming-conventions.md), "Domain prefixes" and
"Renaming persisted names") gives this app the `Integ` prefix: DocTypes are English, ASCII, singular Title Case, and
child tables end in `Item`. The DocTypes of the app are renamed in waves by module; this is the first one (Provas). The
Bionexo, Juridico, PcD and WhatsApp DocTypes are later waves.

## Decision

| Old DocType | New DocType | Folder | pt-BR label |
| --- | --- | --- | --- |
| Edital | Integ Notice | `integ_notice` | Edital |
| Edital Candidato Item (child) | Integ Notice Candidate Item | `integ_notice_candidate_item` | Edital Candidato Item |
| Edital Etapa Item (child) | Integ Notice Stage Item | `integ_notice_stage_item` | Edital Etapa Item |
| Prova (submittable) | Integ Exam | `integ_exam` | Prova |
| Prova Questao Item (child) | Integ Exam Question Item | `integ_exam_question_item` | Prova Questão Item |
| Questao | Integ Question | `integ_question` | Questão |
| Alternativa Questao (child) | Integ Question Option Item | `integ_question_option_item` | Alternativa Questão |
| Questao Designation Item (child) | Integ Question Position Item | `integ_question_position_item` | Questão Designation Item |
| Disciplina | Integ Discipline | `integ_discipline` | Disciplina |
| Disciplina Designation Item (child) | Integ Discipline Position Item | `integ_discipline_position_item` | Disciplina Designation Item |

Fieldnames (`edital`, `questao`, `disciplina`, `designations`...), stored values (`Rascunho`, `Objetiva`...), the naming
series (`EDI-`, `PRV-`, `QUEST-`), the Module Def `Provas`, the Custom Field fieldname `edital` on Job Applicant and
Interview and the Python function names keep their names; they are other decisions.

### Patch `integracoes_customizadas.patches.s05_rename_exam_doctypes` (`[pre_model_sync]`)

Registered after `s01`-`s04`. For each pair (children first): `frappe.rename_doc("DocType", old, new, force=True)` when
the old name exists exactly (`SELECT 1 FROM tabDocType WHERE BINARY name = BINARY %s`, parameterized) and the new one
does not; skip when only the new one exists; stop with an error before any rename when both exist (manual merge).
Developer mode is switched off inside the patch so `rename_doc` never exports JSON under the old folder names. Then
idempotent steps that move only rows still carrying an old name. Same pattern as the approved
`pulse_gestor.patches.s02/s04/s06` and `assinatura_eletronica.patches.s01_rename_sign_doctypes`.

Checklist of `naming-conventions.md` ("Renaming persisted names") and of the lessons of the previous waves:

| Item | Status |
| --- | --- |
| Table rename, DocField/DocPerm/DocType Link rows, `parent` of the DocType's own child rows | done by `rename_doc` (L3) |
| `parenttype` of child rows | done by the patch for every Table field of each renamed parent, standard and custom (L3: every child row joined to its parent under the new `parenttype`) |
| Link/Table `options` (DocField, Custom Field, Property Setter) incl. `amended_from` and the `edital` Custom Fields of Job Applicant/Interview | done by `rename_doc` (L3); `provas/setup.py` (`after_migrate`) now writes `Integ Notice`, otherwise it would reset the option |
| DocType `links` (connections `Integ Notice` -> `Integ Exam`, Job Applicant, Interview) | JSON in the repository; synced (L3) |
| Property Setters (`doc_type`) | done by `rename_doc` (L3). The record name keeps the old prefix (`Prova-titulo-...`); Frappe finds and replaces Property Setters by fields, not by name, so it is not renamed |
| Custom DocPerm | done by `rename_doc` (L3) |
| Link-to-DocType values: Version, Comment, File, ToDo, Report `ref_doctype`, Print Format `doc_type`, Number Card / Dashboard Chart `document_type`, Notification `document_type` | done by `rename_doc` (L3 for all of them) |
| Workspace links and shortcuts (Dynamic Link) | done by `rename_doc` (L3); `workspace_links.py` uses the new names, so `ensure_workspaces` adds no duplicate (L3: the Integ Exams links are identical after migrate) |
| Workspace `content`, saved Report `json`, Number Card / Dashboard Chart `filters_json` and `dynamic_filters_json` | done by the patch (exact-value JSON replace; block labels never touched) (L3) |
| `__UserSettings`, `List View Settings`, `__global_search`, Deleted Document | done by the patch (L3 for `__UserSettings`, List View Settings and Deleted Document) |
| `__Auth` | done by the patch as a guard; no Password field in these DocTypes, so nothing moves |
| Singles | not applicable: none of the ten is a Single; Link values inside Singles are rewritten by `rename_doc` |
| Submittable `Integ Exam`: docstatus, `amended_from`, naming series | checked up front (lesson of `pulse_gestor`): the DocType already has the standard `amended_from` field (options now `Integ Exam`); docstatus and the amendment chain are kept (L3); the series `PRV-.YYYY.-.#####` does not contain the DocType name, so `tabSeries` is unchanged (L3) and new exams continue it; cancel + amend after migrate gives `<name>-1` (L3 post-check and test) |
| Standard Reports (`ref_doctype`), Print Formats (`doc_type`) | JSON updated and `modified` bumped; also rewritten on the site by `rename_doc` |
| Script Reports SQL | the three provas reports stay static SQL (PR #29) with the new table names |
| Fixtures (`custom_field.json`, `custom_html_block.json`, `role.json`) | checked: none cites these DocTypes; not applicable |
| Server/Client Scripts, Notification texts, query Reports | listed only in the migrate output (L3: the seeded Notification condition was listed); search the production site before L5 |
| Standard JSON `modified` bumped | done (ten DocTypes, three Reports, three Print Formats) |

### Code

Folders and controllers moved (classes `IntegNotice`, `IntegExam`, ...); Link/Table options; the static SQL and the Link
options of the three Script Reports; form scripts (`frappe.ui.form.on`, `frappe.db.get_value`, dialog Link options,
whitelisted method paths); `provas/setup.py`; `workspace_links.py`; tests. User messages and labels in pt-BR are
unchanged; the new names are translated in `translations/pt-BR.csv`.

Compatibility: `provas/doctype/edital/edital.py` and `provas/doctype/prova/prova.py` stay as thin deprecated aliases
(folders without JSON, ignored by the model sync) re-exporting the same function objects, so the old whitelisted paths
(`importar_candidatos`, `avancar_candidatos`, `gerar_blog`, `get_candidatos_por_etapa`, `get_questoes_disponiveis`,
`gerar_questoes_automaticas`) keep the same whitelist and checks for cached form scripts. Remove them after grepping
every repository of the set and `pulse_mobile`.

### Legacy patches

No legacy patch imports a Provas module or names one of the ten DocTypes. Patches that contain one of the words:

| Patch | Section | What it names | Fresh site | Upgrade site after s05 |
| --- | --- | --- | --- | --- |
| `remove_unused_features` | post_model_sync | Custom Fields `Interview-prova` and `Interview Round-edital` (record names on Interview/Interview Round, not these DocTypes) | runs only if not recorded; `delete_doc(..., ignore_missing=True)`: no-op | already recorded; would be a no-op anyway |
| `s03_rename_reports_print_formats_cards_and_workspaces` | pre_model_sync | Print Formats `Minuta Edital`, `Prova Completa`, Workspace `Provas` (names of other objects) | exact-name checks: no old name, no-op | already recorded; runs before s05 and does not touch DocTypes |

On a fresh site Frappe 15 records every patch of the app as executed at install (`install_app(set_as_patched=True)`,
`frappe/installer.py`), so no legacy patch and not `s05` runs there; even when they do run (a site that installs with
`set_as_patched=False`), none of them depends on the old DocType names. No compat module or guard patch is needed for
the legacy patches. The deprecated alias modules above exist only for the whitelisted endpoints.

## Consumers

No repository of the set (`origin/develop` of assinatura_eletronica, bhcl_site, busca_cnpj, clm, pdf_ocr, pulse_finance,
pulse_gestor, pulse_process, rh_brasil) cites the ten names or their module paths at runtime (grep, 2026-12-09); the
"Edital" strings of `clm` are labels of its own notices. `pulse_platform/tools/dev-data/seeders/integracoes_customizadas.py`
and its test (a dev-data tool, not an app) still create records under the old names and need a follow-up there (lines in
the PR).

## Verification ladder

Evidence (2026-12-09, local `dev` site, Frappe 15); the numbers and the L5 SQL list are in the PR.

- [x] L0: ruff check/format, compileall, JSON parse (63 files), grep of old literals (left only in `s05` and its test,
  the two deprecated alias modules, `translations/pt-BR.csv` and pt-BR labels), semgrep (frappe rules +
  `r/python.lang.correctness`) 0 findings.
- [x] L1/L2 (on `dev`, not on an empty CI site): `bench run-tests --app integracoes_customizadas` 246 tests, 1 failure
  and 6 errors; the control run on `origin/develop` (same site, same "before" data) has the same 7 (233 tests): Juridico
  `test_processo_judicial` x5 and `test_bionexo_import` setUpClass (site data), `test_access_policy` (DocTypes of the
  `payments` app installed on the site). The 13 tests of `test_s05_rename_exam_doctypes` pass.
- [x] L3: seeded on `develop` code (2 notices with 4 candidates and 3 stages, 5 exams with docstatus 0/1/1/2/1 and the
  amendment `PRV-2026-00003-1` of the cancelled one, 15 exam question rows, 3 questions with 5 options and 1 position,
  2 disciplines with 2 positions, 4 Job Applicants linked through `edital`, Comment, File, Version, ToDo, Property
  Setter, Custom DocPerm, Number Card, Dashboard Chart, Notification, saved Report, `__UserSettings`, List View
  Settings, Deleted Document, Workspace with shortcut/link/content); after `migrate` every section of the snapshot
  equals "before" with old names mapped, except one: `Property Setter.doc_type` gains 6 rows
  (`<DocType>-naming_series-options/-default` for Integ Notice, Integ Exam and Integ Question, values equal to the
  JSON). They are written by Frappe's `DocType.before_reload` (`preserve_naming_series_options_in_property_setter`)
  whenever a DocType JSON that has records is re-synced (the `modified` bump does it); with empty tables (first run)
  none is written. Attributed by reading the code, not isolated by a control run. No old DocType or table remains;
  `tabSeries` unchanged (`EDI-2026-` 2, `PRV-2026-` 4, `QUEST-2026-` 3); the seeded Notification condition was listed.
- [x] Post-migrate check: a new exam continues the series (`PRV-2026-00005`), cancel + amend gives
  `PRV-2026-00005-1` with a new `identificador` and child rows under `Integ Exam`; saving a notice and the three
  reports work (4/4/2 rows).
- [x] L4: second `migrate` identical (0 differing sections); restore of the "before" dump identical to "before" (0);
  a third `migrate` after the restore identical to the first (0); a fourth after another restore identical (0). The
  `dev` site keeps the new names.
- [ ] L5: **pending** (human staging). Before it, search the production site for Server Scripts, Client Scripts,
  Notifications and query Reports that cite the old names (the patch prints them) and run the SQL list of the PR.

### Amend fix found up front

Checking the amend of the submittable exam (lesson of `pulse_gestor`): `identificador` is unique but was not `no_copy`,
so the Desk Amend and Duplicate copied it and the insert failed (`Duplicate entry 'PRV-...' for key 'identificador'`,
reproduced on `develop` during the L3 seed). It is now `no_copy`; `before_insert` generates a new identifier. This is
an additive fix in the same PR (separate commit).

## Rollback

Restore the pre-migrate backup and deploy the previous release. There is no reverse patch.
