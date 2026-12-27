# ADR-009: Phase 2, wave 3 of the DocTypes: the legal case child tables and the DataJud DocTypes renamed to the `Integ` prefix

- Status: proposed (merge needs L5, human staging).
- Date: 2026-12-15
- Map and prefix approved by the owner on 2026-12-15.

## Context

[ADR-007](adr-007-exam-doctypes-phase-2.md) (wave 1, Provas) and [ADR-008](adr-008-bionexo-import-doctypes-phase-2.md)
(wave 2, Bionexo import) renamed DocTypes of this app with the standard of [naming-conventions.md](https://github.com/still-pulse/pulse_platform/blob/develop/docs/standards/naming-conventions.md) ("Domain
prefixes" and "Renaming persisted names"): `Integ` prefix, English, ASCII, singular Title Case, child tables ending in
`Item`. This wave renames the DataJud DocTypes and seven child tables of the legal case. The parent `Processo Judicial`,
its children `Processo Judicial Assunto` and `Processo Judicial Movimento` and `Assunto Judicial` are read by name by
`rh_brasil` (`separation_history.py`), so they are wave 4, together with a compatibility change in `rh_brasil`.

## Decision

| Old DocType | New DocType | Folder | pt-BR name (`translations/pt-BR.csv`) |
| --- | --- | --- | --- |
| DataJud Settings (Single) | Integ DataJud Settings | `integ_datajud_settings` | Configurações DataJud |
| DataJud Sync Log | Integ DataJud Sync Log | `integ_datajud_sync_log` | Log de Sincronização DataJud |
| Processo Judicial Acordo (child) | Integ Legal Case Agreement Item | `integ_legal_case_agreement_item` | Processo Judicial Acordo |
| Processo Judicial Advogado (child) | Integ Legal Case Lawyer Item | `integ_legal_case_lawyer_item` | Processo Judicial Advogado |
| Processo Judicial Audiencia (child) | Integ Legal Case Hearing Item | `integ_legal_case_hearing_item` | Processo Judicial Audiência |
| Processo Judicial Custa (child) | Integ Legal Case Court Cost Item | `integ_legal_case_court_cost_item` | Processo Judicial Custa |
| Processo Judicial Deposito (child) | Integ Legal Case Deposit Item | `integ_legal_case_deposit_item` | Processo Judicial Depósito |
| Processo Judicial Parte (child) | Integ Legal Case Party Item | `integ_legal_case_party_item` | Processo Judicial Parte |
| Processo Judicial Pedido (child) | Integ Legal Case Claim Item | `integ_legal_case_claim_item` | Processo Judicial Pedido |

Field labels (`Partes`, `Advogados`, `Audiências e Prazos`...), fieldnames (`partes`, `advogados`, `audiencias`,
`circuito_aberto`, `api_key`...), stored values, the Module Def `Juridico`, the scheduler paths
(`juridico.datajud.agendar_sincronizacao`, `sincronizar_processos_acompanhados`, `juridico.agenda_alerts.alertar_prazos`)
and the Python function names keep their names. The pt-BR names of the children follow ADR-008 (the old ASCII name
with its accents); the DataJud names had no translation before and now show in Portuguese.

### Patch `integracoes_customizadas.patches.s07_rename_legal_case_children_and_datajud` (`[pre_model_sync]`)

Registered after `s01`-`s06`. Same structure as `s06_rename_bionexo_import_doctypes`: for each pair
`frappe.rename_doc("DocType", old, new, force=True)` when the old name exists exactly
(`SELECT 1 FROM tabDocType WHERE BINARY name = BINARY %s`, parameterized) and the new one does not; skip when only the
new one exists; stop with an error before any rename when both exist (manual merge). Developer mode is switched off
inside the patch so `rename_doc` never exports JSON under the old folder names. Then idempotent steps that move only
rows still carrying an old name. `s01` (already recorded on every upgraded site) renamed `Configurações DataJud` to
`DataJud Settings`; on a site that still has the pt-BR name, `s01` runs first and `s07` continues the chain.

Checklist of `naming-conventions.md` ("Renaming persisted names") and of the previous waves:

| Item | Status |
| --- | --- |
| Table rename (`RENAME TABLE`, no row rewritten one by one: `DataJud Sync Log` keeps its rows in place), DocField/DocPerm rows | done by `rename_doc` (L3) |
| Table `options` of the parent `Processo Judicial` | done by `rename_doc` in the database and in `processo_judicial.json` (L3: the 7 Table fields point to the new names, `assuntos`/`movimentos` unchanged) |
| `parenttype`/`parentfield` of the child rows | unchanged by design: the parent keeps its name, so rows keep `parenttype = Processo Judicial` (L3: rows grouped by parenttype/parentfield identical; a control row with another parenttype kept) |
| Single `DataJud Settings`: `tabSingles` values incl. the circuit-breaker state (`circuito_*`, `falhas_consecutivas`, `ultima_sincronizacao_sucesso`...) | moved by `rename_doc` (`DocType.after_rename`) and merged by the patch (s01 pattern: values under the new name win; old rows removed) (L3: identical field list and values) |
| `__Auth` of the Single (`api_key`, keyed by doctype *and* name) | merged by the patch (encrypted value copied as stored) (L3: `__Auth` counts by doctype/name moved, cipher unchanged; the key is readable through `Integ DataJud Settings` and `datajud._chave_publica()`) |
| `__Auth` of the other eight DocTypes | guard only: no Password field |
| Circuit-breaker manual commits (`juridico/datajud.py`, two `frappe.db.commit()` with their justified `nosemgrep`) | unchanged; they save the Single through `frappe.get_single("Integ DataJud Settings")` |
| `Scheduled Job Type` | unchanged: method paths do not change (L3: same list) |
| Link-to-DocType values: Version, Comment, File, ToDo, Report `ref_doctype`, Number Card / Dashboard Chart `document_type`, Notification `document_type` | done by `rename_doc` (L3) |
| Property Setters (`doc_type`), Custom Fields (`dt`), Custom DocPerm | done by `rename_doc` (L3) |
| Workspace links and shortcuts (Dynamic Link): `Integ Legal` -> `Integ DataJud Settings`, `Integ DataJud Sync Log` | done by `rename_doc` (L3); the standard `integ_legal.json` and `workspace_links.py` use the new names, so `after_migrate` adds no duplicate (L3) |
| Workspace `content`, saved Report `json`, Number Card / Dashboard Chart filters | done by the patch (exact-value JSON replace; block labels never touched) (L3) |
| `__UserSettings`, `List View Settings`, `__global_search`, Deleted Document | done by the patch (L3) |
| DocType `links` (connections) | not applicable: none of the nine has connections and none is listed in another DocType's connections |
| Standard Reports, Print Formats, Number Cards, Dashboard Charts of the app | not applicable: none has `ref_doctype`/`doc_type`/`document_type` on these DocTypes; the `Integ Legal Cases List` report filters on the party child by name in code (updated) |
| Fixtures (`custom_field.json`, `custom_html_block.json`, `role.json`) | checked: none cites these DocTypes |
| Server/Client Scripts, Notification texts, query Reports | listed only in the migrate output (L3: the seeded Notification condition was listed); search the production site before L5 |
| Standard JSON `modified` bumped | done (nine DocTypes, the parent, the `Integ Legal` workspace) |

### Code

Folders and controllers moved (classes `IntegDataJudSettings`, `IntegDataJudSyncLog`, `IntegLegalCase...Item`); the
parent Table options; the party form script (`processo_judicial.js`); the deadline alerts (`agenda_alerts.py`); the
open-count dashboard (`dashboard.py`); the cases list report (party filter); the DataJud sync (`datajud.py`); the
`Integ Legal` workspace and `workspace_links.py`; tests. No alias module: none of the nine controllers has a
module-level whitelisted function, and no other app imports them.

### Legacy patches

None is edited. On a fresh site Frappe 15 records every patch of the app as executed at install
(`install_app(set_as_patched=True)`), so none of them runs there.

- `migrar_parte_para_tabela_processo_judicial` (v2.4.0, post_model_sync) calls
  `frappe.reload_doc("juridico", "doctype", "processo_judicial_parte")` and inserts `Processo Judicial Parte` rows. On an
  upgraded site it is already recorded (every site at v2.4.0 or later). On a site still below v2.4.0 it would fail:
  the folder moved and the insert of the old child name stops with `ModuleNotFoundError` (L2: its test
  `test_migracao_da_parte_atual_e_idempotente` reproduced it and is now skipped with this reason). Such a site must
  first migrate to a release before this change (v4.1.x), then to this one.
- `backfill_parte_vinculada_processo_judicial`, `definir_natureza_processo_judicial` reload only the parent
  (`processo_judicial`, unchanged folder; its JSON now names the new children, which exist after `s07`).
- `alinhar_permissoes_processo_judicial`, `normalize_processo_judicial_permissions`, `enable_processo_judicial_cadastro`
  touch only the parent and its Custom DocPerm; `backfill_assuntos_judiciais` only `Processo Judicial Assunto` (not
  renamed); `remover_contencioso_orfaos`/`residuos` only `CJ *` DocTypes. Unaffected.
- `s01_rename_datajud_settings` keeps `DataJud Settings` as its target; see above for the chain.

## Consumers

- `rh_brasil` `separation_history.py` (`origin/develop`): `_assunto_nomes` reads `Assunto Judicial` (line 341) and
  `processos_judiciais` reads `Processo Judicial` (349), `Processo Judicial Assunto` (368) and
  `Processo Judicial Movimento` (374). None of the seven children renamed here is read, so it is unaffected; wave 4
  needs a compatibility change there first.
- No other repository of the set (`origin/develop` of assinatura_eletronica, bhcl_site, busca_cnpj, clm, pdf_ocr,
  pulse_finance, pulse_gestor, pulse_process) nor `pulse_mobile` (HEAD) cites the nine names in code; they appear only
  in prose of their log-quality ADRs (history, not changed).
- `pulse_platform/tools/dev-data` (dev-data tool, not an app) cites `DataJud Sync Log` (seeder) and
  `DataJud Settings` (seeder test, checklist): follow-up there (lines in the PR).

## Verification ladder

Evidence (2026-12-15, local `dev` site, Frappe 15); numbers and the L5 SQL list are in the PR.

- [x] L0: ruff check/format, compileall, JSON parse (63 files), grep of old literals (left only in `s07` and its test,
  `s01` and its test, the legacy `migrar_parte_para_tabela_processo_judicial`, the skip reason of its test, the pt-BR
  values in `translations/pt-BR.csv`, CHANGELOG/ADR history and the "renamed from" sentences), semgrep (frappe rules +
  `r/python.lang.correctness`) 0 findings; `nosemgrep` count unchanged (4, the same as `origin/develop`).
- [x] L1/L2 on `dev` (not on an empty CI site; the CI preparation `tests.site_setup.criar_doctypes_stub` was run):
  `bench run-tests --app integracoes_customizadas` 280 tests, 5 failures, 6 errors, 1 skipped; the control run on
  `origin/develop` (same site, same "before" data) has the same 11 (269 tests): Juridico `test_processo_judicial` x6 and
  `test_datajud` x1 (site data), `test_access_policy` (DocTypes of the `payments` app), `test_s05`/`test_s06` x3 (the
  `dev` database had the W1/W2 tables under the new names but DocType records under the old ones before this run). The
  11 tests of `test_s07_rename_legal_case_children_and_datajud` and the other DataJud tests pass. Skipped:
  `test_migracao_da_parte_atual_e_idempotente` (see "Legacy patches").
- [x] L3: seeded on `develop` code (4 cases with 7 rows in each of the 7 renamed children, 2 of them `Prazo` hearings;
  a party row with another `parenttype` as control; 25 sync logs, one deleted; Single values with the circuit open
  (`Indisponível`, backoff 2, 3 failures) and an encrypted `api_key`; Comment, File, Version, ToDo, 2 Property Setters,
  a Custom Field on the hearing child, Custom DocPerm, Number Card, Dashboard Chart, Notification, 2 saved Reports,
  `__UserSettings`, List View Settings, Deleted Document, Workspace with shortcut/link/content). After `migrate` every
  section of the snapshot equals "before" with old names mapped (the one difference the comparator printed is its own
  artifact: it also maps the `shortcut_name` label, which the patch correctly leaves as it was). No old DocType or table
  remains; 24 sync logs; child rows by `parenttype`/`parentfield` identical (all `Processo Judicial`); Singles 19
  fields identical; `__Auth` 1 row moved to `Integ DataJud Settings`, cipher unchanged; `Scheduled Job Type` unchanged.
- [x] Post-migrate check (rolled back): the `api_key` reads through `Integ DataJud Settings` and `_chave_publica()`
  equal to the seeded key; circuit state kept (open, `Indisponível`, backoff 2, next try kept); Single saves under
  `IntegDataJudSettings`; list view count 24; a case loads its 7 tables under the new names; `Integ Legal Cases List`
  filters by party; `alertar_prazos` sends 2 alerts from the hearing child; a new DataJud failure is logged in
  `Integ DataJud Sync Log`.
- [x] L4: second `migrate` identical (0 differing sections); restore of the "before" dump identical to "before" (0);
  a third `migrate` after the restore identical to the first (0). The `dev` site was then restored to the dump taken
  before this task (1077 tables, equal to the dump).
- [x] Guard found while rehearsing L4: a restore that kept the tables created by the first `migrate` made
  `RENAME TABLE` fail after some DocTypes were renamed. The patch now stops before any rename when a table under a new
  name exists without its DocType (reproduced on `dev`: the migrate stopped with that message and nothing was renamed).
- [ ] L5: **pending** (human staging). Before it, search the production site for Server Scripts, Client Scripts,
  Notifications and query Reports that cite the old names (the patch prints them) and run the SQL list of the PR.

## Rollback

Restore the pre-migrate backup and deploy the previous release. There is no reverse patch.
