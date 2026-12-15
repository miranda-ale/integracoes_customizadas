# Copyright (c) 2026, StillPulse Tecnologia LTDA and contributors
# For license information, please see license.txt

"""Phase 2, wave 3 of the DocTypes: rename the legal case child tables and the DataJud DocTypes to the `Integ` prefix
(ADR-009).

Runs in [pre_model_sync]: the DocType folders are already renamed in the repository, so the model sync that follows
updates the renamed records instead of creating empty tables next to the old ones.

The parent `Processo Judicial` and its children `Processo Judicial Assunto` and `Processo Judicial Movimento` (and
`Assunto Judicial`) keep their names in this wave. The seven renamed child tables keep their rows as they are: their
`parenttype` stays `Processo Judicial` and their `parentfield` (`partes`, `advogados`...) does not change; only the
Table `options` of the parent point to the new names (rewritten by `rename_doc` and shipped in the parent JSON).

`frappe.rename_doc("DocType", ...)` renames the table (`RENAME TABLE`, no row is rewritten one by one, which matters for
`DataJud Sync Log`), the DocField/DocPerm rows, the Link/Table options (DocField, Custom Field, Property Setter),
Custom DocPerm, every value of a Link-to-DocType field (Version, Comment, File, ToDo, Report `ref_doctype`, Number
Card and Dashboard Chart `document_type`, Notification...), the Dynamic Link type columns (Workspace links and
shortcuts, among them the `Integ Legal` links to the DataJud Settings) and, for the Single, the `doctype` column of
`tabSingles`. This patch also handles what it does not rewrite:

- the Single `DataJud Settings`: `tabSingles` values (API key metadata, last sync, circuit-breaker state) and the
  `__Auth` row of the encrypted `api_key`, keyed by DocType name *and* document name, are merged into the new name as
  `s01_rename_datajud_settings` does (an existing value under the new name wins; the encrypted value is copied as
  stored, never decrypted);
- `__Auth` rows of the other DocTypes (none has a Password field today, so it is a no-op guard);
- `__UserSettings` rows, `List View Settings` records and `__global_search` rows (keyed by the DocType name);
- `Deleted Document.deleted_doctype` (a Data field);
- string values equal to an old name inside JSON fields (Workspace `content`, saved Report `json`, Number Card and
  Dashboard Chart filters); values of keys that name a Workspace block by its label are never replaced;
- free text (Server Script, Client Script, Notification, query Report): not rewritten, only listed in the output.

The scheduler entries of the DataJud sync (`juridico.datajud.agendar_sincronizacao`, `sincronizar_processos_acompanhados`,
`juridico.agenda_alerts.alertar_prazos`) keep their module paths, so `Scheduled Job Type` is unchanged.

Idempotent: a DocType is renamed only when the old name exists exactly (BINARY comparison: the table collation
ignores accents and case) and the new one does not; when only the new one exists the step is skipped; when both exist
the patch stops before any rename (a manual merge is needed); so it does when the old DocType exists and a table
under the new name exists without its DocType (a leftover that would make `RENAME TABLE` fail halfway). The follow-up steps only move rows that still carry an old
name.
"""

import json

import frappe

SETTINGS = ("DataJud Settings", "Integ DataJud Settings")

RENAMES = (
	("Processo Judicial Acordo", "Integ Legal Case Agreement Item"),
	("Processo Judicial Advogado", "Integ Legal Case Lawyer Item"),
	("Processo Judicial Audiencia", "Integ Legal Case Hearing Item"),
	("Processo Judicial Custa", "Integ Legal Case Court Cost Item"),
	("Processo Judicial Deposito", "Integ Legal Case Deposit Item"),
	("Processo Judicial Parte", "Integ Legal Case Party Item"),
	("Processo Judicial Pedido", "Integ Legal Case Claim Item"),
	("DataJud Sync Log", "Integ DataJud Sync Log"),
	SETTINGS,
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

	developer_mode = frappe.conf.get("developer_mode")
	# In developer mode rename_doc re-saves DocTypes whose fields point to the old name, which would export JSON
	# files under the old folder names into the app. The files are already renamed in the repository.
	frappe.local.conf.developer_mode = 0
	try:
		for old, new in RENAMES:
			_rename_doctype(old, new)
	finally:
		frappe.local.conf.developer_mode = developer_mode

	_move_single_values(*SETTINGS)
	for old, new in RENAMES:
		if (old, new) != SETTINGS:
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
	# through the renames; stop before any of them instead. The Single has no table.
	if new != SETTINGS[1] and frappe.db.table_exists(new, cached=False):
		frappe.throw(
			f"DocType {old!r} exists and a table for {new!r} exists without its DocType; drop or merge that table "
			"by hand before running this patch again."
		)


def _rename_doctype(old, new):
	_check_not_both(old, new)
	if _exists_exactly(old):
		frappe.rename_doc("DocType", old, new, force=True, show_alert=False, rebuild_search=False)


def _move_single_values(old, new):
	"""Merge the Single values and the encrypted password rows of the old name into the new name.

	For a Single the DocType name is also the document name. `rename_doc` moves the `tabSingles` rows (Frappe 15
	`DocType.after_rename`) but not `__Auth`, which is keyed by (doctype, name, fieldname). Only the keys missing under
	the new name are copied (an existing value under the new name always wins; the encrypted password is copied as
	stored), then the remaining rows of the old name are removed. Idempotent; same pattern as `s01`.
	"""
	frappe.db.sql(
		"""
		insert into `tabSingles` (`doctype`, `field`, `value`)
		select %s, o.`field`, o.`value` from `tabSingles` o
		where o.`doctype` = %s
		and not exists (
			select 1 from `tabSingles` n where n.`doctype` = %s and n.`field` = o.`field`
		)
		""",
		(new, old, new),
	)
	frappe.db.sql("delete from `tabSingles` where `doctype` = %s", (old,))

	frappe.db.sql(
		"""
		insert into `__Auth` (`doctype`, `name`, `fieldname`, `password`, `encrypted`)
		select %s, %s, o.`fieldname`, o.`password`, o.`encrypted` from `__Auth` o
		where o.`doctype` = %s and o.`name` = %s
		and not exists (
			select 1 from `__Auth` n
			where n.`doctype` = %s and n.`name` = %s and n.`fieldname` = o.`fieldname`
		)
		""",
		(new, new, old, old, new, new),
	)
	frappe.db.sql("delete from `__Auth` where `doctype` = %s and `name` = %s", (old, old))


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
					f"s07_rename_legal_case_children_and_datajud: review {doctype} {name!r} ({fieldname}): "
					f"{old!r} -> {new!r}"
				)
