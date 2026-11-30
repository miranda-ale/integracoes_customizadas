# Copyright (c) 2026, StillPulse Tecnologia LTDA and contributors
# See license.txt

"""Phase 2: English `Integ` name for the Role created by the app.

[pre_model_sync]: the DocType and Report JSON files already list the new name in their permissions, so the sync lands on the
renamed Role instead of creating a second one. ``frappe.rename_doc`` rewrites every Link to the Role (Has Role of users,
Reports and Workspaces, Custom DocPerm, standard DocPerm rows) and the ``role_name`` field. It does not rewrite free text
(Server Scripts, saved Reports, Custom Scripts).

Rules, per (old, new) pair:

- Exact-name match only: the old Role is found with an accent-sensitive lookup (``_exact``); a step without it is skipped.
- Both names exist exactly: the Has Role rows of users that already hold the new Role are removed for the old one, the
  old Role is merged into the new one (remaining Has Role, Custom DocPerm and Workflow links move to the new Role and the
  old one is deleted), so no user loses access. Duplicate Custom DocPerm rows are logged, not merged.
- Only an accent/case variant of the new name exists: the rename is skipped and logged, nothing is changed.
- Otherwise: plain rename.
- ``frappe.db.exists`` is used only as the accent-insensitive collision guard; it is not the existence check of the old
  name, because it ignores accents and case.
"""

import frappe

RENAMES = (("Usuário Jurídico", "Integ Legal User"),)


def _exact(name):
	"""Exact, accent-sensitive existence check of a Role."""
	return name in frappe.get_all("Role", filters={"name": name}, pluck="name")


def _drop_old_links_of_holders_of_new(old, new):
	"""Remove the Has Role rows of the old Role for parents that already hold the new Role."""
	for row in frappe.get_all(
		"Has Role", filters={"role": new}, fields=["parent", "parenttype", "parentfield"]
	):
		frappe.db.delete(
			"Has Role",
			{
				"role": old,
				"parent": row.parent,
				"parenttype": row.parenttype,
				"parentfield": row.parentfield,
			},
		)


def _log_duplicate_custom_docperms(old, new):
	"""Log (parent, permlevel, if_owner) keys that hold rows for both Roles; a merge does not delete them."""
	rows = frappe.get_all(
		"Custom DocPerm",
		filters={"role": ("in", [old, new])},
		fields=["parent", "role", "permlevel", "if_owner"],
	)
	by_key = {}
	for row in rows:
		by_key.setdefault((row.parent, row.permlevel, row.if_owner), set()).add(row.role)
	duplicates = sorted(key for key, roles in by_key.items() if roles >= {old, new})
	if duplicates:
		frappe.log_error(
			title="s04_rename_roles: duplicate Custom DocPerm",
			message=f"{old!r} -> {new!r}: (parent, permlevel) pairs with rows for both Roles: {duplicates!r}",
		)


def execute():
	for old, new in RENAMES:
		if not _exact(old):
			continue
		if _exact(new):
			# Both exist (created by hand, or fixtures synced before this patch): users holding both keep one row,
			# then every remaining link moves to the new Role and the old one is deleted.
			_drop_old_links_of_holders_of_new(old, new)
			_log_duplicate_custom_docperms(old, new)
			frappe.rename_doc(
				"Role", old, new, force=True, merge=True, rebuild_search=False, show_alert=False
			)
		elif frappe.db.exists("Role", new):
			# Only an accent/case variant of the new name exists: a rename would collide, so skip and report.
			message = f"s04: skipped {old!r} -> {new!r}: an accent/case variant of the new name exists"
			print(message)
			frappe.log_error(title="s04_rename_roles skipped", message=message)
		else:
			frappe.rename_doc(
				"Role",
				old,
				new,
				force=True,
				ignore_if_exists=True,
				rebuild_search=False,
				show_alert=False,
			)
	frappe.clear_cache()
