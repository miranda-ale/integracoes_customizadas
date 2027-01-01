# Changelog

Versions and dates follow the repository tags (`vMAJOR.MINOR.PATCH`). The attribution of the WhatsApp items to
versions v1.14.0–v1.17.x follows the commit messages; tag v1.12.0 and v1.13.0 (untagged) have no breakdown.

## Unreleased — Permission checks

- Provas: exam and notice methods require permission.
- Provas: creating the notice Custom Fields by hand requires the `System Manager` role.

## Unreleased — Frappe v16 compatibility, still running on v15

- Notification e-mails: `send_an_email` accepts the third argument that Frappe v16 passes. Without it no Notification of
  any app sends an e-mail there; the error only reaches the Error Log.
- Legal indicators panel and "Assuntos Judiciais" chart: the totals are asked for in the form each Frappe version accepts
  (v16 refuses SQL functions written as text). The database still counts, only the cases the user can read, and the
  numbers are the same.
- The `Integ Legal` workspace states `type: Workspace`, mandatory in v16; without it the migrate stops.

## Unreleased — Production hotfixes brought from main

- Request for Quotation no longer locks up after a supplier quotation is registered: ERPNext stored the status
  translated ("Pendente"/"Recebido"), outside the field options, and the document could not be saved or e-mailed.
  `procurement/quotation_status.py` puts the original value back, also when the e-mail saves only the supplier row, and
  a patch fixes existing records (brought from `main`). Workaround to remove once ERPNext is fixed.
- Cherry-picked from `main` (`5ddb222`, PR #32) and adapted to the Phase 2 names (`procurement/`, `procurement_steps.js`):
  the purchasing "Etapas do processo" bar (`get_purchase_steps`) is cached on the server (`procurement/steps_cache.py`).
  Only the chain and the raw rows are stored (no permission data), with a 120 s TTL and one key per document. Read
  permission on the requested document is checked before the cache is read and the per-document filter
  (`restricted`) runs on every call, so no user receives anything they would not receive without the cache.
- Invalidation: the DocTypes of the chain get `on_change` and `on_trash` handlers (appended to the existing ones) that
  replace the cache generation token with a single Redis `SET` after the commit.
- The form shares the call in flight when it refreshes several times in a row (same document version);
  `procurement_steps.js` asset version `0.1.3`.
- Bionexo import, cherry-picked from `main` (`ad5dcb2`, PR #46): the PDF reader accepts the title of the participants
  table with the number of suppliers at the end ("Fornecedores participantes desta cotação: 7"), a format Bionexo started
  to issue. Before, the table was not found and the import stopped on save with "Fornecedores sem CNPJ na tabela de
  participantes do relatório".
- The Bionexo import fixes of `main` (`e2d4acb`, `ab4b780`, `81776a0`) were already brought by PR #23 (v4.1.1 below).

## Unreleased

- Fix: `required_apps` points to `miranda-ale/busca_cnpj@develop`, the address of the repository (it said
  `still-pulse/busca_cnpj`); README, `CLAUDE.md`, `docs/dependencies.md` and ADR-004 follow.
- Phase 2 wave 5 of the DocTypes (disability type, see `docs/adr-011-disability-type-phase-2.md`): two DocTypes are
  renamed to English with the `Integ` prefix by patch `s09_rename_disability_type_doctypes` (`[pre_model_sync]`,
  idempotent): `Tipo de Deficiencia` -> `Integ Disability Type` and `Tipo de Deficiencia Item` ->
  `Integ Disability Type Item`. The Employee Custom Field `custom_tipo_de_deficiencia` (Table MultiSelect) points to the
  new child table in the fixture and in the database; its rows keep `parenttype` `Employee` and the fieldname does not
  change. The DocType folders, controllers, the `Cadastros` link of the `Integ Integrations` workspace and the tests use
  the new names; the pt-BR names are in `translations/pt-BR.csv`. Record names are unchanged. `rh_brasil`
  (`rh_indicadores/cadastro.py`) reads the child table: its compatibility change merges first.
- Phase 2 wave 4 of the DocTypes (legal case and legal subject, see
  `docs/adr-010-legal-case-and-legal-subject-phase-2.md`): four DocTypes are renamed to English with the `Integ` prefix
  by patch `s08_rename_legal_case_doctypes` (`[pre_model_sync]`, idempotent): `Processo Judicial` -> `Integ Legal Case`,
  `Processo Judicial Assunto` -> `Integ Legal Case Subject Item`, `Processo Judicial Movimento` ->
  `Integ Legal Case Movement Item`, `Assunto Judicial` -> `Integ Legal Subject`. Every child row of the case (these two
  tables and the seven of wave 3) now has `parenttype` `Integ Legal Case`. The patch stops before any rename when one of
  the eight legacy patches that read the old names is not recorded (the site must migrate to the previous release
  first). Folders, controllers, form and list scripts, the DataJud sync, the party link, the deadline alerts, the
  dashboard counts and indicators, the five reports, three number cards, six dashboard charts, the `Assuntos Judiciais`
  chart source, the `Integ Legal` workspace links and the tests use the new names; the pt-BR names are in
  `translations/pt-BR.csv`. Fieldnames, record names and module paths are unchanged. `rh_brasil` reads these DocTypes:
  its compatibility change merges first.
- Phase 2 wave 3 of the DocTypes (legal case child tables and DataJud, see
  `docs/adr-009-legal-case-children-and-datajud-phase-2.md`): nine DocTypes are renamed to English with the `Integ`
  prefix by patch `s07_rename_legal_case_children_and_datajud` (`[pre_model_sync]`, idempotent): `DataJud Settings` ->
  `Integ DataJud Settings` (Single; values, circuit-breaker state and the encrypted `api_key` move with it),
  `DataJud Sync Log` -> `Integ DataJud Sync Log`, and `Processo Judicial Acordo`/`Advogado`/`Audiencia`/`Custa`/
  `Deposito`/`Parte`/`Pedido` -> `Integ Legal Case Agreement`/`Lawyer`/`Hearing`/`Court Cost`/`Deposit`/`Party`/
  `Claim Item`. The parent `Processo Judicial` and its `Assunto`/`Movimento` tables keep their names (wave 4); its Table
  fields point to the new children, child rows keep `parenttype` `Processo Judicial`. Folders, controllers, the party
  form script, the deadline alerts, the dashboard counts, the cases list report, the `Integ Legal` workspace links, the
  DataJud sync and the tests use the new names; the pt-BR names are in `translations/pt-BR.csv`. Fieldnames and
  scheduler paths are unchanged.
- Phase 2 wave 2 of the DocTypes (Bionexo import, see `docs/adr-008-bionexo-import-doctypes-phase-2.md`): the four
  DocTypes are renamed to English with the `Integ` prefix by patch `s06_rename_bionexo_import_doctypes`
  (`[pre_model_sync]`, idempotent): `Importacao Bionexo` -> `Integ Bionexo Import`, `Importacao Bionexo Cotacao` ->
  `Integ Bionexo Import Quotation Item`, `Importacao Bionexo Fornecedor` -> `Integ Bionexo Import Supplier Item`,
  `Importacao Bionexo Item` -> `Integ Bionexo Import Line Item`. Folders, controllers, Table options, the form script,
  the RFQ button, the cancel/delete hooks of Material Request, Request for Quotation, Supplier Quotation and Purchase
  Order, `auto_cancel_exempted_doctypes`, the Buying workspace card and the tests use the new names; the pt-BR names are
  in `translations/pt-BR.csv`. Fieldnames, the naming series `IMP-BNX-` and the Module Def are unchanged.
- Fix: the `supplier_quotation` and `purchase_order` links of the Bionexo import quotation rows are `no_copy`, so the
  Amend of a cancelled import no longer fails with "Cannot link cancelled document" (found while checking the amend of
  the submittable import for the rename).
- Phase 2 wave 1 of the DocTypes (Provas module, see `docs/adr-007-exam-doctypes-phase-2.md`): the ten DocTypes are
  renamed to English with the `Integ` prefix by patch `s05_rename_exam_doctypes` (`[pre_model_sync]`, idempotent):
  `Edital` -> `Integ Notice`, `Edital Candidato Item` -> `Integ Notice Candidate Item`, `Edital Etapa Item` ->
  `Integ Notice Stage Item`, `Prova` -> `Integ Exam`, `Prova Questao Item` -> `Integ Exam Question Item`, `Questao` ->
  `Integ Question`, `Alternativa Questao` -> `Integ Question Option Item`, `Questao Designation Item` ->
  `Integ Question Position Item`, `Disciplina` -> `Integ Discipline`, `Disciplina Designation Item` ->
  `Integ Discipline Position Item`. Folders, controllers, Link/Table options, the static SQL of the three provas
  reports, form scripts, the `edital` Custom Fields of Job Applicant and Interview, the Exams Workspace links and the
  tests use the new names; the pt-BR names are in `translations/pt-BR.csv`. The old whitelisted dotted paths
  (`provas.doctype.edital.edital.*`, `provas.doctype.prova.prova.*`) stay as deprecated aliases. Fieldnames, naming
  series and the Module Def `Provas` are unchanged.
- Fix: the `identificador` of `Integ Exam` (unique) is `no_copy`, so Amend and Duplicate generate a new one instead of
  failing with a duplicate entry (found while checking the amend of the submittable exam for the rename).

- CI: every `linter.yml` job runs Python 3.12 (was 3.11). Semgrep runs the full scan (`semgrep scan --error`, no event condition on the job) instead of the diff mode of `semgrep ci`; full scan at 0 findings (ADR-003 decision 17).
- Security: the guest webhook `webhook_evolution` authenticates every request before anything else: the `X-Webhook-Secret` header ([VERIFICAR] with the Evolution API) is compared with `Configuracoes WhatsApp.webhook_segredo` through `hmac.compare_digest`; no configured secret, no header or a wrong key answers HTTP 401 with no body and no processing. Authenticated requests keep the previous answers (HTTP 501). Semgrep full scan: 1 -> 0 findings (`nosemgrep: guest-whitelisted-method` with the justification).
- Fix (no behavior change): type hints on the arguments of 15 whitelisted functions (Bionexo link queries, DataJud, purchase steps, provas, WhatsApp API), matching what each one accepts today; user-facing messages and labels of the Bionexo export, the Purchase Receipt NF checks, the provas Custom Fields setup, three Juridico reports and the WhatsApp template validation go through `_()` with the same pt-BR text. Semgrep full scan: 65 -> 13 findings (the rest need owner decisions).
- Security: Modelo WhatsApp texts (message, variants, e-mail subject and body, also in the editor validation) and the Notification texts rendered by this app (institutional e-mail body and subject, WhatsApp fallback text, additional numbers) render in the app's own Jinja sandbox (`whatsapp/template_sandbox.py`) instead of `frappe.render_template`: documents in the context are read-only views, Notification texts keep `_`, Frappe's basic filters and the formatting helpers, and lose data access (`frappe.get_doc`/`get_all`/`db`) and `{% include %}`. Seed variants and the existing rule texts render the same (guard tests). A Notification e-mail body that fails in the sandbox is logged and Frappe sends it without the institutional layout.
- Fix: saving an Edital no longer commits the transaction in the middle of the save; a Job Applicant without the `edital` Custom Field is logged in the Error Log (was silently ignored) and the save goes on.
- Fix (no behavior change): the CPF lookup of `juridico/party.py` takes its query from a fixed allowlist of Employee CPF columns (`custom_cpf`); another column is refused. The Modelo WhatsApp syntax errors pass the exception text as `str(exc)`.
- Semgrep: `nosemgrep` with a justification on the DataJud circuit-breaker commits (2) and on `override_doctype_class` (kept until Frappe v16). Full scan: 13 -> 1 finding (the guest webhook `webhook_evolution`, pending an owner decision: it has no token/signature check).
- Refactor (no behavior change): the provas Script Reports `Integ Candidates By Stage`, `Integ Candidates By Status` and `Integ Notice Comparison` send a static SQL string (`%(key)s IS NULL OR ...` with every filter key bound, empty filters as `NULL`) instead of interpolating `conditions`; their three `nosemgrep` markers are removed.
- Fix: patch `s02` renames the accented Juridico Reports and Workspace (and the Reports' Custom Roles) instead of deleting them; its existence check is now exact (accent-sensitive).
- Patch `s04` renames the old Role to `Integ Legal User`; it merges when both names exist exactly (users holding both end with one Has Role row) and skips with a log entry when only an accent/case variant of the new name exists. See `docs/adr-006-role-names-phase-2.md`.
- Patch `s04` removes identical duplicate Custom DocPerm rows of the new Role after the merge (keeps the oldest); rows that differ in a flag are kept and logged (grouped by parent, permlevel and `if_owner`), and an old Role that exists only as an accent/case variant is logged as skipped.
- Reports, Print Formats, Dashboard Charts, Number Cards, the Dashboard, the Workspaces (`Integ Legal`, `Integ Exams`, `Integ Integrations`) and
  the HTML block `Integ Reports`: English names with the `Integ` prefix (patch `s03`, see `docs/adr-005-persisted-names-phase-2-wave-2.md`).
  pt-BR labels in the new `translations/pt-BR.csv`.
- The Purchasing Workspace shortcut and the tests cite the renamed `clm` Report `CLM Supplier Documents Expiring` (requires `clm` with its wave 2 names).

- Custom Fields: the 35 Employee/Designation fields shared with `rh_brasil` are no longer shipped here (`rh_brasil` owns
  them; identical definitions, nothing changes on a site). The export filter now lists this app's 31 fields by name and a
  test prevents a field from being shipped by both apps.

- Fix: the DataJud circuit breaker never opened (the failure counter was reset on every call); the failure type now has its own
  field (`tipo_ultima_falha`).
- Workspaces `Provas`, `Integracoes` and the DataJud Sync Log link in `Juridico` are created or completed on `migrate`
  (`workspace_links.ensure_workspaces`, additive); the CI runs `migrate` before the tests. — Language and naming standardization (phase 1)

- Metadata: publisher StillPulse Tecnologia LTDA, proprietary license, uniform `required_apps`.
- Patches `s01_rename_datajud_settings` (Single DocType `Configurações DataJud` -> `DataJud Settings`, including
  `tabSingles`/`__Auth`) and `s02_rename_juridico_reports_and_workspace` (Reports and Workspace to ASCII names).
- Internal modules, assets and tests renamed to English (see [ADR-004](docs/adr-004-language-and-naming-standardization.md)).
- Weak imports of `clm` and `assinatura_eletronica` guarded; `busca_cnpj` English API names adopted.
- All Markdown translated to English; new `docs/dependencies.md` and ADR-004.

## v4.1.1 — Bionexo import: references and cancellation · 2026-11-27

- The automatic identification of the Request for Quotation from the PDF only accepts the RFQ cited (Title/Remarks) or marked
  with the Bionexo ID if it has items of the report and does not belong to another Bionexo quotation (another stored ID or another
  import). A quotation copied in Bionexo keeps the title of the previous one and used to leave the import stuck to the wrong Request
  for Quotation and Purchase Request; discarded RFQs are reported on save.
- A reference chosen by hand is no longer replaced by the PDF: the identification only runs with the Purchase Request and the
  Request for Quotation empty (including *Read PDF again*), and a Request for Quotation cleared by the user does not come back on save.
- The Purchase Order generated by a submitted import can be cancelled (it used to fail with "is linked with Importacao Bionexo" while
  the import required the PO to be cancelled first: a circular reference). The same holds for the Supplier Quotation, the Request for
  Quotation and the Purchase Request; deleting one of them clears the reference in the import, with an audit comment on it. Order:
  cancel the PO, then the import (which cancels the quotations).
- Language and naming (develop): the new helpers, hook functions (`bionexo.importacao.release_cancellation`, `unlink_on_delete`), controller
  methods (`identify_references`, `available_rfqs`) and tests use English identifiers, docstrings and comments; `main` keeps the
  Portuguese names of the hotfix until `develop` is promoted. Behaviour is identical.

## v4.1.0 — DataJud structured logs and circuit breaker · 2026-11-17

- New `DataJud Sync Log` DocType: records endpoint, method, HTTP status, response time, body (1,000 characters),
  exception type and traceback, grouping failures by run and error type instead of one record per lawsuit. The API
  key is never written in clear text (only the first 4 characters).
- `DataJud Settings` gets a circuit breaker: it opens after consecutive failures (3 authentication, 5 rate
  limit/unavailability), pausing the automatic synchronization; an authentication error only reopens when the key is
  changed, the others reopen by themselves with exponential backoff (15, 30, 60... min). It summarizes the state (last
  synchronization, last error, consecutive failures) directly in the record.
- The scheduled synchronization becomes a single batch task per run (previously one per lawsuit), with a prior health
  check, short per-request timeout and total time budget, on a dedicated queue (`datajud`) -- it no longer competes
  with interactive tasks (such as the employee dossier) on the `long` queue.
- Administrators are notified by e-mail when the circuit opens and when it returns to normal.
- See [docs/datajud-log-quality.md](docs/datajud-log-quality.md) and
  [ADR-002](docs/adr-002-log-quality-and-readability.md).

## v4.0.3 — Price Map RFQ filtered on first visit · 2026-11-09

- The "Mapa de Preços" (Price Map) button opens the report already filtered by the source on the first visit: it uses
  `route_options` instead of `set_filter_value` after `set_route`, which raced against the report loading.

## v4.0.2 — Legal indicator styles · 2026-11-08

- The indicators block combines the local layout with the contrast CSS of `bhcl_theme`, falling back to
  `ind_alerta.css` when the theme is not installed. The styles stay available inside the block's Shadow DOM.
- Removes duplicated alert rules from the local Legal CSS.

## v4.0.1 — Dependency declarations · 2026-11-02

- `scripts/install_system_deps.sh` uses the bench Python and falls back to `tomli` on Python 3.10 (`tomllib` only
  exists from 3.11).

## v4.0.0 — Disability type DocTypes · 2026-11-02

- **Tipo de Deficiencia** and **Tipo de Deficiencia Item** (disability type) are now shipped by the app. The Custom
  Field `Employee.custom_tipo_de_deficiencia` (Table MultiSelect) pointed to a DocType that only existed in the
  production database, and on a new site the `custom_field.json` fixture was ignored ("DocType Tipo de Deficiencia
  Item not found").
- `required_apps` pins `frappe/erpnext@version-15`, `frappe/hrms@version-15`, `still-pulse/rh_brasil@main` and
  `miranda-ale/busca_cnpj@main` (single line: bench reads it with a regex). The README used `--branch develop`
  (nonexistent).
- `scripts/install_system_deps.sh` installs the apt packages declared in `[deploy.dependencies.apt]` by the bench apps
  (`--dry-run` only lists).

## v3.0.0 — Legal management of the Processo Judicial (Phase 3) · 2026-10-30

- **Internal classification:** nature (Labor, Civil, Tax, Other), action type, subject matter, internal folder/code
  (unique per company) and internal responsible person; `track_changes` on; a patch marks existing lawsuits as Labor.
- **Lawyers:** table with name, validated OAB (`123456/SP`), law firm, internal/external type and fees.
- **Claims and provisioning:** claims table with loss probability (Probable/Possible/Remote) and probable amount;
  provision suggested by the sum of probable claims, overridable (`provisao_manual`); lawsuit probability = that of the
  worst claim; `risco` stays manual.
- **Hearings and deadlines:** table that keeps one ToDo (and an Event for hearings) per row without duplicating,
  closes when the result is entered and cancels when removed; a daily job at 07:00 alerts about deadlines overdue or
  due within 3 days (`juridico/agenda.py`).
- **Financial:** judicial/appeal deposits, settlements and costs with computed totals; result
  (upheld/dismissed/settlement) and closing date. DataJud fields remain immutable.
- **Reports:** Provisao de Processos, Passivo de Processos, Processos por Colaborador and Aging de Processos, reusing
  the filters of Relacao de Processos (`montar_filtros`/`listar_processos`), which gained filters by nature and
  responsible person.
- **List:** Party Name appears again in the Processo Judicial list (Nature and Instance leave the list and remain as
  filters).
- Includes Phases 1 and 2 (v2.4.0): parties without a registration and parties table with a main party.

## v2.4.0 — Parties of the Processo Judicial · 2026-10-30

- **Parties:** table of parties with a main party and parties without a registration; identification of former
  employees.

## v2.3.1 — Closing the v2.3.0 cycle · 2026-10-29

- Tag on the merge commit; no functional change.

## v2.3.0 — Legal indicators panel · 2026-10-29

- **"Juridico Indicadores" panel** (Custom HTML Block applied by `juridico.setup`, see `docs/legal-dashboard.md`).
- **Legal Opinions** ("Pareceres Jurídicos", clm) shortcut in the Juridico workspace.
- Cleanup of Processo Judicial permissions and removal of the legacy **Contencioso** (litigation) (patches
  `remover_contencioso_orfaos`, `remover_contencioso_residuos`, `remover_papeis_contencioso`).

## v2.2.4 — DataJud timeout · 2026-10-29

- Timeout increased to 100 s; a query that exceeds the read timeout is not retried.

## v2.2.3 — Lint · 2026-10-29

- ruff, prettier and eslint across the whole app; fixed a duplicated filter in Prova and `msgprint` with implicit
  globals.

## v2.2.2 — Supplier Documents shortcuts · 2026-10-29

- Supplier Documents (clm) shortcuts in the Purchasing workspace.

## v2.2.1 — CI · 2026-10-28

- commitlint, linter and Frappe CI.

## v2.2.0 — Uppercase names · 2026-10-28

- **Record normalization:** names of Employee, Company, Supplier, Customer, Item, Contact, Address, Lead, Department
  and Designation are kept in uppercase and without accents (global `doc_events["*"]` hook in
  `normalization/uppercase.py`, `maiusculas.js` and patch `maiusculas_nomes_existentes` for old records).

## v2.1.1 — Bionexo · 2026-10-26

- The PDF import accepts an item without a supplier quotation.

## v2.1.0 — Purchasing: Nota Fiscal, stages and lean workspaces · 2026-10-26

- **Receipt with Nota Fiscal (tax invoice):** *Supplier Nota Fiscal* section on the Purchase Receipt (number, series,
  validated access key, date, amount, attachment; editable after submit) and inheritance of `bill_no`/`bill_date` by
  the Purchase Invoice (`procurement/receipt.py`).
- **Reports** *Pedidos a Receber* (*Receive* button) and *Recebidos a Faturar* (*Create Invoice* button) in the
  *Purchase Receipt* card of the Purchasing and Stock workspaces.
- **Process stages bar** (Request → Quotation → Order → Receipt → Invoice) on the chain forms, in the clm pattern;
  documents without read permission are only counted. Request for Quotation and Supplier Quotation are separate nodes,
  inside the dashed group *Quotation · optional*. See `docs/purchasing-flow.md`.
- **Lean Purchasing and Stock workspaces**, defined in code (`procurement/workspaces.py`) and reapplied on every migrate:
  shortcuts in flow order with per-user counters, few cards and only functions used on the site (from 141/144 to 19/18
  link rows); numbered flow card first in each; removed number cards, chart, Supplier Group, Item Price, Item Group,
  Brand, Warehouse, Unit of Measure, Learn/Dashboard shortcuts and the old English copy of the links.
- Tax sections of the Receipt, Order and Purchase Invoice collapsed by default; labels of the whole chain (Request to
  Invoice) translated to pt-BR.

## v2.0.0 — Bionexo PDF import · 2026-10-26

- New `Importacao Bionexo` DocType (and children Quotation, Supplier and Item) reads the "general PDC report" (pypdf),
  matches Request for Quotation/Purchase Request, items and suppliers (quick registration through `busca_cnpj`) and,
  on submit, generates the submitted Supplier Quotations and the draft Purchase Orders of the confirmed items, dated
  by the Bionexo confirmation. *Import Bionexo PDF* button on the Request for Quotation and *Bionexo* card in the
  Purchasing workspace.
- **Winners:** confirmation window on completion (default: quotations only for the confirmed items and the winning
  suppliers; the *Also generate quotations for the other suppliers* box, checked, includes the others with all quoted
  items).
- **Generated RFQ:** a Purchase Request without a Request for Quotation generates the Request for Quotation from the
  report (cancelled together with the import).
- *Vínculo* section renamed to *Referências* (References); Company editable and filled from the reference; the form's
  item filter is a server-side query (name and quantity) and the pending list indicates items that exist in the ERP but
  not in the Request/Order.

## v1.17.2 — Minimum of 10 variants and institutional e-mail · 2026-10-25

- An active WhatsApp Template only saves with at least 10 active variants (`roteador.MIN_VARIANTES`); a template
  created by code receives the title's seed wordings (`seed/variantes_modelos.py`) and the patch
  `completar_variantes_modelo_whatsapp` completes the existing ones (those without a seed go to the Error Log).
  Welcome and Task get 10 variants (patch `completar_variantes_boas_vindas_tarefa`). A Notification with "Also send by
  WhatsApp" now requires the WhatsApp Template.
- **E-mail in the institutional layout** (clm manifesto, section 6): e-mails of Notifications with the E-mail channel,
  of the WhatsApp Template (E-mail channel or fallback) and of the Edital stage advance go through clm's `render_email`
  (`institutional_email.py`, weak dependency).

## v1.17.1 — WhatsApp: print format attachment · 2026-10-22

- On the Notification, "Attach Print" + "Print Format" also apply to WhatsApp: the PDF is generated at send time
  (`frappe.attach_print`, same draft/cancelled guards as e-mail) and sent as a document through `sendMedia`, with the
  text as the caption. 15 MB limit; `Envio WhatsApp` records the format and file name.
- `whatsapp_contexto_extra` hook and helper hints on the WhatsApp Template.

## v1.17.0 — WhatsApp: routing between instances · 2026-10-20

- The "Additional instances" table in Configuracoes WhatsApp (optional weight and daily limit) adds to the main
  instance; `whatsapp/distribuidor.py` sends each message through the connected instance with the lowest load of the
  day, with affinity per recipient and failover. Without additional rows the behavior does not change. The instance
  used is stored in `Envio WhatsApp`; create instance and generate QR Code choose the instance.
- "Create instance" reports whether the instance was created or already existed, handles 404 on the query and shows
  the Evolution HTTP error body (also in the Error Log).

## v1.16.2 — WhatsApp: seed variants · 2026-10-20

- WhatsApp Templates without variants receive the seed wordings (patch `semear_variantes_modelo_whatsapp`).

## v1.16.1 — Access policies · 2026-10-20

- `politicas/acesso_doctypes.py`: on every migrate, warns about orphan or unreachable DocTypes (test
  `test_politica_acesso`). Shortcut to Assunto Judicial (legal subject).

## v1.16.0 — WhatsApp: message variants · 2026-10-20

- `Modelo WhatsApp` accepts alternative wordings (`variantes` table) and the router (`whatsapp/roteador.py`) draws one
  per recipient, without repeating the previous one or the last one received by the same number; Jinja function
  `sorteio("Oi","Olá")`. The variant used is stored in `Envio WhatsApp`; "Vary messages" switch in Configuracoes
  WhatsApp.

## v1.15.0 — WhatsApp: dedicated Template and recipients without a User · 2026-10-17

- Dedicated WhatsApp Template per notification and number normalization by the connector.
- Recipients without a User: Phone fields of the document (including child tables) chosen in the Recipients table and
  the "Additional WhatsApp numbers" field (one per line, accepts Jinja) generate an Envio WhatsApp without a user;
  repeated numbers receive a single message.

## v1.14.0 — WhatsApp: Evolution API v2 connector · 2026-10-14

- Stable connector (`whatsapp/conector.py`: `estado_conexao`, `verificar_numero`, `enviar_texto`,
  `normalizar_numero_br`) with spacing between sends, configurable timeouts and no retry on send; new fields in
  Configuracoes WhatsApp (active, timeouts, interval, prior verification, reserved webhook).
- Document (PDF) sending through the connector. The `evolution_webhook_handlers` hook and the webhook endpoint are
  prepared, still off (HTTP 501).

## v1.11.0 — changes since v1.10.0

- **Legal:** attachment per movement with a visible column in the lawsuit table, description composed from the
  tabulated complements and reading of sub-movements; existing attachments are preserved in DataJud updates.
- **Parties:** *Terceiros* (third parties) option linked to Contacts for patient registration, also available in the
  Relacao de Processos filter.

## v1.10.0 — changes since v1.5.4

- **v1.6.0 — Judicial integration:** creation of the Juridico module, the Workspace, the DocTypes Processo Judicial,
  Assunto Judicial, DataJud Settings, subjects and movements; DataJud lookup by CNJ number and court, data recording
  and registration and permission migrations.
- **v1.7.0 — Registration and follow-up:** draft or completed registration, company and party linking, phase, risk and
  status classification, protection of data received from DataJud, periodic update of lawsuits in progress and tests of
  the judicial flow.
- **v1.8.0 — Manual lookup and connections:** manual fetching of case updates, links of lawsuits with employees,
  customers, suppliers and related lawsuits, accessible from the respective screens.
- **v1.9.0 — Indicators:** "Processos Judiciais" Dashboard View with three number cards and six charts by status, risk,
  phase, court, IBGE locality and frequent subjects; reorganization of the Juridico Workspace.
- **v1.10.0 — Report:** "Relacao de Processos" with filters by company, party type and name, phase, status,
  registration status, subject, court, instance, risk, number and filing period. Includes the main registered data,
  own-format print and PDF with the standard Frappe letter head and a link in the Workspace's Reports box.
