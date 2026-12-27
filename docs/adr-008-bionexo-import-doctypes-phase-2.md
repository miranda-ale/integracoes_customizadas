# ADR-008: Phase 2, wave 2 of the DocTypes: the Bionexo import DocTypes renamed to the `Integ` prefix

- Status: proposed (merge needs L5, human staging).
- Date: 2026-12-09
- Map and prefix approved by the owner on 2026-12-09.

## Context

[ADR-007](adr-007-exam-doctypes-phase-2.md) renamed the Provas DocTypes (wave 1). This wave renames the four DocTypes of
the Bionexo PDF import with the same standard ([naming-conventions.md](https://github.com/still-pulse/pulse_platform/blob/develop/docs/standards/naming-conventions.md), "Domain prefixes" and "Renaming
persisted names"): `Integ` prefix, English, ASCII, singular Title Case, child tables ending in `Item`. The Juridico, PcD
and WhatsApp DocTypes are later waves.

## Decision

| Old DocType | New DocType | Folder | pt-BR label |
| --- | --- | --- | --- |
| Importacao Bionexo (submittable) | Integ Bionexo Import | `integ_bionexo_import` | Importação Bionexo |
| Importacao Bionexo Cotacao (child) | Integ Bionexo Import Quotation Item | `integ_bionexo_import_quotation_item` | Importação Bionexo Cotação |
| Importacao Bionexo Fornecedor (child) | Integ Bionexo Import Supplier Item | `integ_bionexo_import_supplier_item` | Importação Bionexo Fornecedor |
| Importacao Bionexo Item (child) | Integ Bionexo Import Line Item | `integ_bionexo_import_line_item` | Importação Bionexo Item |

Fieldnames (`cotacoes`, `fornecedores`, `itens`, `id_cotacao_bionexo`...), stored values (`Pendências`, `Pronto`,
`Concluído`, `Cancelado`...), the naming series (`IMP-BNX-.YYYY.-.#####`), the Module Def `Integracoes Customizadas`,
the RFQ Custom Fields (`custom_id_bionexo`, `custom_link_bionexo`), `Item.custom_código_bionexo` and the Python function
names keep their names; they are other decisions.

### Patch `integracoes_customizadas.patches.s06_rename_bionexo_import_doctypes` (`[pre_model_sync]`)

Registered after `s01`-`s05`. Same structure as `s05_rename_exam_doctypes`: for each pair (children first)
`frappe.rename_doc("DocType", old, new, force=True)` when the old name exists exactly
(`SELECT 1 FROM tabDocType WHERE BINARY name = BINARY %s`, parameterized) and the new one does not; skip when only the
new one exists; stop with an error before any rename when both exist (manual merge). Developer mode is switched off
inside the patch so `rename_doc` never exports JSON under the old folder names. Then idempotent steps that move only
rows still carrying an old name.

Checklist of `naming-conventions.md` ("Renaming persisted names") and of the lessons of the previous waves:

| Item | Status |
| --- | --- |
| Table rename, DocField/DocPerm rows, `parent` of the DocType's own child rows | done by `rename_doc` (L3) |
| `parenttype` of child rows | done by the patch for every Table field of the renamed parent, standard and custom (L3: every child row joined to its parent under the new `parenttype`) |
| Link/Table `options` (DocField, Custom Field, Property Setter) incl. `amended_from` | done by `rename_doc` (L3) |
| DocType `links` (connections) | not applicable: the import has none (`links: []`) and no DocType links to it in its connections |
| Property Setters (`doc_type`) | done by `rename_doc` (L3). The record name keeps the old prefix (`Importacao Bionexo-titulo_bionexo-...`); Frappe finds Property Setters by fields, not by name |
| Custom DocPerm | done by `rename_doc` (L3) |
| Link-to-DocType values: Version, Comment, File, ToDo, Report `ref_doctype`, Number Card / Dashboard Chart `document_type`, Notification `document_type` | done by `rename_doc` (L3) |
| Workspace links and shortcuts (Dynamic Link), Buying "Bionexo" card | done by `rename_doc` (L3: the Buying link moves to the new name); `bionexo/setup.py` (`ensure_buying_card`) and `procurement/workspaces.py` (Buying layout) use the new name, so `after_migrate` adds no duplicate (L3) |
| Workspace `content`, saved Report `json`, Number Card / Dashboard Chart `filters_json` and `dynamic_filters_json` | done by the patch (exact-value JSON replace; block labels never touched) (L3) |
| `__UserSettings`, `List View Settings`, `__global_search`, Deleted Document | done by the patch (L3 for `__UserSettings`, List View Settings and Deleted Document) |
| `__Auth` | done by the patch as a guard; no Password field in these DocTypes, so nothing moves |
| Singles | not applicable: none of the four is a Single |
| Submittable `Integ Bionexo Import`: docstatus, `amended_from`, naming series | checked up front: `amended_from` options now `Integ Bionexo Import`; docstatus and the amendment chain kept (L3); the series `IMP-BNX-.YYYY.-.#####` does not contain the DocType name, so `tabSeries` is unchanged (L3) and new imports continue it; cancel + amend after migrate gives `<name>-1` (L3 post-check and test). See "Amend fix found up front" |
| Back references from ERPNext (Material Request, Request for Quotation, Supplier Quotation, Purchase Order) | the ERPNext documents store nothing that points to the import: the links are Link fields of the import tables and keep their values (L3). Their cancel/delete link check finds the import through those Link fields, whose `parent` is renamed (L3: `get_linked_docs` of every linked MR/RFQ/SQ/PO lists the new names only). The cancel/delete hooks (`bionexo/importacao.py`: `IMPORT_LINKS`, `release_cancellation` -> `ignore_linked_doctypes`, `unlink_on_delete`) and `auto_cancel_exempted_doctypes` cite the new names (L3 post-check: a submitted PO cancels with a submitted import, a draft PO is deleted, its reference cleared and recorded in a Comment on the import) |
| Standard Reports, Print Formats | not applicable: none has `ref_doctype`/`doc_type` on these DocTypes |
| Fixtures (`custom_field.json`, `custom_html_block.json`, `role.json`) | checked: none cites these DocTypes |
| Server/Client Scripts, Notification texts, query Reports | listed only in the migrate output (L3: the seeded Notification condition was listed); search the production site before L5 |
| Standard JSON `modified` bumped | done (four DocTypes) |

### Hooks during the transition

`auto_cancel_exempted_doctypes` and `ignore_linked_doctypes` (set by `release_cancellation`) are plain lists of names
compared by string membership in Frappe (`frappe/desk/form/linked_with.py`, `frappe/model/delete_doc.py`); a name of a
DocType that does not exist is inert, nothing calls `get_meta` on it. Only the new name is listed. The old one is not
kept: on a site where the new code is installed and the patch has not run yet, the old DocType cannot be used anyway
(its controller module moved with the code), and the deploy runs `migrate`, whose `[pre_model_sync]` renames the
DocTypes before any document is cancelled. Keeping the old name would change nothing on any site; it would only leave
an old literal in the code.

### Code

Folders and controllers moved (classes `IntegBionexoImport`, ...); Table and `amended_from` options; the form script
(`frappe.ui.form.on`); the RFQ button (`public/js/request_for_quotation.js`); `bionexo/importacao.py` (RFQ ownership
check, supplier creation, cancel/delete hooks); `hooks.py`; the Buying workspace card (`bionexo/setup.py`,
`procurement/workspaces.py`); tests. User messages and labels in pt-BR are unchanged; the new names are translated in
`translations/pt-BR.csv`.

Compatibility: no alias module. The controller has no module-level whitelisted function (only the document method
`reanalisar`, called by `frm.call`, which resolves through the document's DocType); the whitelisted functions of
`bionexo/importacao.py` keep their paths.

### Legacy patches

No legacy patch imports the Bionexo import module or names one of the four DocTypes. `bionexo_to_request_for_quotation`
(post_model_sync) only moves the `custom_*_bionexo` Custom Fields from Material Request to Request for Quotation; on a
fresh site Frappe 15 records every patch of the app as executed at install (`install_app(set_as_patched=True)`), so
neither it nor `s06` runs there; on an upgrade site it is already recorded and would not depend on the renamed
DocTypes anyway. No compat module or guard patch is needed.

## Consumers

No repository of the set (`origin/develop` of assinatura_eletronica, bhcl_site, busca_cnpj, clm, pdf_ocr, pulse_finance,
pulse_gestor, pulse_process, rh_brasil) nor `pulse_mobile` cites the four names or their module paths (grep,
2026-12-09). `pulse_platform/tools/dev-data` (a dev-data tool, not an app) cites them in a test and in its checklist
and needs a follow-up there (lines in the PR).

## Verification ladder

Evidence (2026-12-09, local `dev` site, Frappe 15); the numbers and the L5 SQL list are in the PR.

- [x] L0: ruff check/format, compileall, JSON parse (63 files), grep of old literals (left only in `s06` and its test,
  CHANGELOG/ADR history and the README sentence that records the old name), semgrep (frappe rules +
  `r/python.lang.correctness`) 0 findings.
- [x] L1/L2 (on `dev`, not on an empty CI site; the CI preparation `tests.site_setup.criar_doctypes_stub` was run on it,
  so the Bionexo import tests run): `bench run-tests --app integracoes_customizadas` 269 tests, 1 failure and 5 errors;
  the control run on `origin/develop` (same site, same "before" data) has the same 6 (257 tests): Juridico
  `test_processo_judicial` x5 (site data) and `test_access_policy` (DocTypes of the `payments` app installed on the
  site). The 11 tests of `test_s06_rename_bionexo_import_doctypes` and the Bionexo import tests pass.
- [x] L3: seeded on `develop` code (5 imports: draft, submitted with one Purchase Order submitted, cancelled, its
  amendment `IMP-BNX-2026-00003-1` submitted, submitted with a generated RFQ; one more deleted; 25 quotation, 15 supplier
  and 15 line rows; 5 Material Requests and 5 RFQs linked from the imports; quotation rows linked to Supplier Quotations
  (12 rows: 9 to submitted, 3 to cancelled) and to Purchase Orders (9 rows: 7 to draft, 2 to submitted); Comment, File, Version, ToDo, 2 Property Setters, Custom DocPerm,
  Number Card, Dashboard Chart, Notification, saved Report, `__UserSettings`, List View Settings, Deleted Document,
  Workspace with shortcut/link/content, Buying workspace link). After `migrate` every section of the snapshot equals
  "before" with old names mapped (the one difference the comparator printed is its own artifact: it also maps the
  `shortcut_name` label, which the patch correctly leaves as it was). No old DocType or table remains; `tabSeries`
  unchanged (`IMP-BNX-2026-` 4); the link check of every linked MR/RFQ/SQ/PO (44 cancel/delete checks) lists only
  the new names; the seeded Notification condition was listed.
- [x] Post-migrate check: a new import continues the series (`IMP-BNX-2026-00005`); cancel + Desk-like amend of
  `IMP-BNX-2026-00003-1` gives `IMP-BNX-2026-00003-2`, submitted, rows under `Integ Bionexo Import`; the submitted
  Purchase Order of a submitted import cancels (docstatus 2); a draft one is deleted, its reference cleared and a
  Comment recorded on the import; `auto_cancel_exempted_doctypes` = `Payment Entry`, `Integ Bionexo Import`.
- [x] L4: second `migrate` identical (0 differing sections); restore of the "before" dump identical to "before" (0);
  a third `migrate` after the restore identical to the first (0); a fourth after another restore identical (0). The
  `dev` site keeps the new names.
- [ ] L5: **pending** (human staging). Before it, search the production site for Server Scripts, Client Scripts,
  Notifications and query Reports that cite the old names (the patch prints them) and run the SQL list of the PR.

### Amend fix found up front

Checking the amend of the submittable import (lesson of `pulse_gestor` and wave 1): the `supplier_quotation` and
`purchase_order` links of the quotation rows were not `no_copy`. The cancellation cancels the generated Supplier
Quotations but keeps the links, so the Desk Amend copied them and the insert failed with `CancelledLinkError`
("Cannot link cancelled document: Row #1: Orçamento de Fornecedor ..."; reproduced on `develop` during the L3 seed;
link validation runs before `validate`, which would rebuild the rows from the PDF). Both are now `no_copy`, like `status`
and `rfq_gerada`; the submit of the amendment generates new documents. Additive fix in the same PR (separate commit).

Open item, not changed here: when the import generated its own RFQ (`rfq_gerada`), the cancellation also cancels that
RFQ, and the Amend copies `request_for_quotation` (a user-chosen reference, so not `no_copy`). That amend stops with
"Cannot link cancelled document: Pedido de Cotação"; the user clears the field in the unsaved amended form (the
Material Request stays and a new RFQ is generated on submit). Same code on `develop`; derived from reading the code,
not executed.

## Rollback

Restore the pre-migrate backup and deploy the previous release. There is no reverse patch.
