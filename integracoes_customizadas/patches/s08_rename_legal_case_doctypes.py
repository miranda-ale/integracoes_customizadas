# Copyright (c) 2026, StillPulse Tecnologia LTDA and contributors
# For license information, please see license.txt

"""Phase 2, wave 4 of the DocTypes: rename the legal case parent, its subject and movement child tables and the legal
subject catalogue to the `Integ` prefix (ADR-010).

Runs in [pre_model_sync]: the DocType folders are already renamed in the repository, so the model sync that follows
updates the renamed records instead of creating empty tables next to the old ones. Registered after `s07`, which
renamed the seven other children of the case and the DataJud DocTypes.

`frappe.rename_doc("DocType", ...)` renames the table (`RENAME TABLE`, no row rewritten one by one), the
DocField/DocPerm rows, the Link/Table options (DocField, Custom Field, Property Setter; here the self link
`processo_relacionado`, the Table options of the parent and the `assunto` link of the subject child), Custom DocPerm,
every value of a Link-to-DocType field (Version, Comment, File, ToDo, Event Participants, Communication, Report
`ref_doctype`, Number Card and Dashboard Chart `document_type`, Notification...) and the Dynamic Link type columns
(Workspace links and shortcuts of `Integ Legal`). This patch also handles what it does not rewrite:

- `parenttype` of every child row of the case: an explicit pass over the nine child tables (the two renamed here and
  the seven renamed by `s07`) and every other Table field of the parent, standard or custom; rows with another
  `parenttype` are never touched;
- `__UserSettings` rows, `List View Settings` records and `__global_search` rows (keyed by the DocType name);
- `__Auth` rows (keyed by the DocType name; none of these DocTypes has a Password field today, so it is a no-op guard);
- `Deleted Document.deleted_doctype` (a Data field);
- string values equal to an old name inside JSON fields (Workspace `content`, saved Report `json`, Number Card and
  Dashboard Chart filters); values of keys that name a Workspace block by its label (the `Processo Judicial`
  shortcut label) are never replaced;
- free text (Server Script, Client Script, Notification, query Report): not rewritten, only listed in the output.

Record names stay as they are: the case is named by `datajud_id` and the subject by `codigo` (no naming series). The
Dashboard Chart Source `Assuntos Judiciais`, the fieldnames (`assuntos`, `movimentos`, `assunto`...) and the Module
Def `Juridico` keep their names.

Legacy patches of `[post_model_sync]` that cite the old names (`LEGACY_PATCHES`) are never edited. They are recorded
on every upgraded site (and on a fresh install, where Frappe 15 marks every patch as executed). When one of them is
not recorded yet and the old parent still exists, this patch stops before any rename: it would run after the rename
in the same migrate and find no old DocType (silently skipping its data fix or failing). Such a site migrates first
to the previous release, then to this one.

Idempotent: a DocType is renamed only when the old name exists exactly (BINARY comparison: the table collation
ignores accents and case) and the new one does not; when only the new one exists the step is skipped; when both exist
the patch stops before any rename (a manual merge is needed); so it does when the old DocType exists and a table under
the new name exists without its DocType (a leftover that would make `RENAME TABLE` fail halfway). The follow-up steps
only move rows that still carry an old name.
"""

import json

import frappe

PARENT = ("Processo Judicial", "Integ Legal Case")

# The catalogue and the children first, then the parent; the explicit parenttype pass covers either order.
RENAMES = (
	("Assunto Judicial", "Integ Legal Subject"),
	("Processo Judicial Assunto", "Integ Legal Case Subject Item"),
	("Processo Judicial Movimento", "Integ Legal Case Movement Item"),
	PARENT,
)

# Every child table of the case after this wave: the two renamed here and the seven renamed by s07 (wave 3).
CHILD_TABLES = (
	"Integ Legal Case Subject Item",
	"Integ Legal Case Movement Item",
	"Integ Legal Case Agreement Item",
	"Integ Legal Case Lawyer Item",
	"Integ Legal Case Hearing Item",
	"Integ Legal Case Court Cost Item",
	"Integ Legal Case Deposit Item",
	"Integ Legal Case Party Item",
	"Integ Legal Case Claim Item",
)

# Legacy [post_model_sync] patches that read the old names; never edited (see the module docstring).
LEGACY_PATCHES = (
	"integracoes_customizadas.patches.normalize_processo_judicial_permissions",
	"integracoes_customizadas.patches.enable_processo_judicial_cadastro",
	"integracoes_customizadas.patches.backfill_assuntos_judiciais",
	"integracoes_customizadas.patches.alinhar_permissoes_processo_judicial",
	"integracoes_customizadas.patches.remover_contencioso_orfaos",
	"integracoes_customizadas.patches.backfill_parte_vinculada_processo_judicial",
	"integracoes_customizadas.patches.migrar_parte_para_tabela_processo_judicial",
	"integracoes_customizadas.patches.definir_natureza_processo_judicial",
)

# JSON fields whose string values may be a DocType name; only exact values are replaced, never substrings.
JSON_FIELDS = (
	("Workspace", "content"),
	("Report", "json"),
	("Number Card", "filters_json"),
	("Number Card", "dynamic_filters_json"),
	("Dashboard Chart", "filters_json"),
	("Dashboard Chart", "dynamic_filters_json"),
)

# Keys of Workspace `content` blocks that point to a label or a record name, never to a DocType.
LABEL_KEYS = frozenset(
	(
		"card_name",
		"shortcut_name",
		"chart_name",
		"number_card_name",
		"quick_list_name",
		"custom_block_name",
		"onboarding_name",
		"label",
	)
)

# Free-text fields that rename_doc never rewrites: listed for manual review, never edited here.
FREE_TEXT = (
	("Server Script", "script"),
	("Client Script", "script"),
	("Notification", "condition"),
	("Notification", "message"),
	("Notification", "subject"),
	("Report", "query"),
	("Report", "report_script"),
)


def execute():
	for old, new in RENAMES:
		_check_not_both(old, new)
	_check_legacy_patches_recorded()

	developer_mode = frappe.conf.get("developer_mode")
	# In developer mode rename_doc re-saves DocTypes whose fields point to the old name, which would export JSON
	# files under the old folder names into the app. The files are already renamed in the repository.
	frappe.local.conf.developer_mode = 0
	try:
		for old, new in RENAMES:
			_rename_doctype(old, new)
	finally:
		frappe.local.conf.developer_mode = developer_mode

	_move_child_parenttype(*PARENT)
	for old, new in RENAMES:
		_move_auth(old, new)
		_move_user_settings(old, new)
		_move_list_view_settings(old, new)
		_move_global_search(old, new)
		_move_deleted_documents(old, new)
	for doctype, fieldname in JSON_FIELDS:
		_rewrite_json_values(doctype, fieldname)
	_report_free_text()
	frappe.clear_cache()


def _exists_exactly(name):
	"""Exact (accent- and case-sensitive) DocType existence: the table collation ignores both, BINARY does not."""
	return bool(frappe.db.sql("SELECT 1 FROM `tabDocType` WHERE BINARY name = BINARY %s", name))


def _check_not_both(old, new):
	if not _exists_exactly(old):
		return
	if _exists_exactly(new):
		frappe.throw(
			f"Both DocTypes {old!r} and {new!r} exist; merge them by hand before running this patch again."
		)
	# A leftover table under the new name (for example from a partial restore) would make RENAME TABLE fail halfway
	# through the renames; stop before any of them instead.
	if frappe.db.table_exists(new, cached=False):
		frappe.throw(
			f"DocType {old!r} exists and a table for {new!r} exists without its DocType; drop or merge that table "
			"by hand before running this patch again."
		)


def _check_legacy_patches_recorded():
	"""Stop before any rename when a legacy patch that reads the old names would still run after this one."""
	if not _exists_exactly(PARENT[0]):
		return
	recorded = set(frappe.get_all("Patch Log", filters={"patch": ["in", LEGACY_PATCHES]}, pluck="patch"))
	missing = [patch for patch in LEGACY_PATCHES if patch not in recorded]
	if missing:
		frappe.throw(
			"These legacy patches read the pre-ADR-010 names and have not run on this site: "
			f"{', '.join(missing)}. Migrate first to the release before Phase 2 wave 4, then to this one."
		)


def _rename_doctype(old, new):
	_check_not_both(old, new)
	if _exists_exactly(old):
		frappe.rename_doc("DocType", old, new, force=True, show_alert=False, rebuild_search=False)


def _child_tables(parent):
	"""Child DocTypes of `parent`: the fixed list plus every Table field, standard and custom, stored in the database."""
	children = set(CHILD_TABLES)
	for doctype, parent_field in (("DocField", "parent"), ("Custom Field", "dt")):
		children.update(
			frappe.get_all(
				doctype,
				filters={parent_field: parent, "fieldtype": ["in", frappe.model.table_fields]},
				pluck="options",
			)
		)
	return sorted(child for child in children if child)


def _move_child_parenttype(old, new):
	"""Child rows of the case carry the new `parenttype`; exact match only, rows of other parents are kept."""
	if not _exists_exactly(new):
		return
	for child in _child_tables(new):
		if not frappe.db.table_exists(child, cached=False):
			continue
		# The collation ignores accents and case: compare in Python so only the exact old name moves.
		names = [
			row.name
			for row in frappe.get_all(
				child, filters={"parenttype": old}, fields=["name", "parenttype"], ignore_ddl=True
			)
			if row.parenttype == old
		]
		table = frappe.qb.DocType(child)
		for start in range(0, len(names), 1000):
			chunk = names[start : start + 1000]
			frappe.qb.update(table).set(table.parenttype, new).where(table.name.isin(chunk)).run()


def _move_auth(old, new):
	"""Password values are keyed by DocType name in `__Auth` (none of these DocTypes has a Password field today)."""
	frappe.db.sql(
		"update `__Auth` set `doctype` = %(new)s where `doctype` = %(old)s",
		{"old": old, "new": new},
	)


def _move_user_settings(old, new):
	"""List/report view settings are keyed by DocType name; keep each user's settings unless already re-created."""
	frappe.db.sql(
		"""
		update `__UserSettings` o
		set o.`doctype` = %(new)s
		where o.`doctype` = %(old)s
		and not exists (
			select 1 from (select `user` from `__UserSettings` where `doctype` = %(new)s) n where n.`user` = o.`user`
		)
		""",
		{"old": old, "new": new},
	)
	frappe.db.sql("delete from `__UserSettings` where `doctype` = %(old)s", {"old": old})


def _move_list_view_settings(old, new):
	"""`List View Settings` is named after the DocType it configures."""
	existing = frappe.get_all("List View Settings", filters={"name": ["in", [old, new]]}, pluck="name")
	if old in existing and new not in existing:
		frappe.rename_doc("List View Settings", old, new, force=True, show_alert=False, rebuild_search=False)


def _move_global_search(old, new):
	"""Global search rows are keyed by DocType name; the next save of each record re-indexes it anyway."""
	if "__global_search" in frappe.db.get_tables(cached=False):
		frappe.db.sql(
			"update `__global_search` set `doctype` = %(new)s where `doctype` = %(old)s",
			{"old": old, "new": new},
		)


def _move_deleted_documents(old, new):
	"""`deleted_doctype` is a Data field, so rename_doc skips it; restoring a deleted record needs the new name."""
	for name in frappe.get_all("Deleted Document", filters={"deleted_doctype": old}, pluck="name"):
		frappe.db.set_value("Deleted Document", name, "deleted_doctype", new, update_modified=False)


def _rewrite_json_values(doctype, fieldname):
	"""Replace JSON string values equal to an old DocType name (exact match only, never substrings)."""
	if not frappe.db.has_column(doctype, fieldname):
		return
	mapping = dict(RENAMES)
	seen = set()
	for old, _new in RENAMES:
		for row in frappe.get_all(
			doctype, filters={fieldname: ["like", f"%{old}%"]}, fields=["name", fieldname]
		):
			if row.name in seen:
				continue
			seen.add(row.name)
			try:
				data = json.loads(row.get(fieldname) or "null")
			except ValueError:
				continue
			changed, data = _replace_values(data, mapping)
			if changed:
				frappe.db.set_value(
					doctype, row.name, fieldname, json.dumps(data, ensure_ascii=False), update_modified=False
				)


def _replace_values(value, mapping):
	if isinstance(value, str):
		return (value in mapping), mapping.get(value, value)
	if isinstance(value, list):
		pairs = [_replace_values(v, mapping) for v in value]
		return any(c for c, _v in pairs), [v for _c, v in pairs]
	if isinstance(value, dict):
		pairs = {
			k: ((False, v) if k in LABEL_KEYS else _replace_values(v, mapping)) for k, v in value.items()
		}
		return any(c for c, _v in pairs.values()), {k: v for k, (_c, v) in pairs.items()}
	return False, value


def _report_free_text():
	"""Print, without editing, the free-text records that still cite an old name (fix them by hand on the site)."""
	for doctype, fieldname in FREE_TEXT:
		if not frappe.db.has_column(doctype, fieldname):
			continue
		for old, new in RENAMES:
			for name in frappe.get_all(doctype, filters={fieldname: ["like", f"%{old}%"]}, pluck="name"):
				print(
					f"s08_rename_legal_case_doctypes: review {doctype} {name!r} ({fieldname}): {old!r} -> {new!r}"
				)
