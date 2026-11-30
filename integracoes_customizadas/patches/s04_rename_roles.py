# Copyright (c) 2026, StillPulse Tecnologia LTDA and contributors
# See license.txt

"""Phase 2: English `Integ` name for the Role created by the app.

[pre_model_sync]: the DocType and Report JSON files already list the new name in their permissions, so the sync lands on the
renamed Role instead of creating a second one. ``frappe.rename_doc`` rewrites every Link to the Role (Has Role of users,
Reports and Workspaces, Custom DocPerm, standard DocPerm rows) and the ``role_name`` field. It does not rewrite free text
(Server Scripts, saved Reports, Custom Scripts).

Rules, per (old, new) pair:

- Exact-name match only: the old Role is found with an accent-sensitive lookup (``_exact``); a step without it is skipped.
  If the old name exists only as an accent/case variant, the step is skipped and logged (``s04_rename_roles skipped``).
- Both names exist exactly: the Has Role rows of users that already hold the new Role are removed for the old one, the
  old Role is merged into the new one (remaining Has Role, Custom DocPerm and Workflow links move to the new Role and the
  old one is deleted), so no user loses access. Afterwards, Custom DocPerm rows of the new Role that are identical
  (same parent, permlevel and values of every permission flag) are deleted, keeping the oldest row of each group.
  Rows that differ in any flag are NOT merged nor deleted (OR-merging permissions is a business decision): they are
  logged (``s04_rename_roles: duplicate Custom DocPerm``).
- Only an accent/case variant of the new name exists: the rename is skipped and logged, nothing is changed.
- Otherwise: plain rename.
- ``frappe.db.exists`` is used only as the accent-insensitive collision guard; it is not the existence check of the old
  name, because it ignores accents and case.
"""

import frappe

RENAMES = (("Usuário Jurídico", "Integ Legal User"),)

# Every permission flag of Custom DocPerm, plus the parent and permlevel that scope the row.
DOCPERM_FLAGS = (
	"read",
	"write",
	"create",
	"delete",
	"submit",
	"cancel",
	"amend",
	"report",
	"export",
	"import",
	"share",
	"print",
	"email",
	"select",
	"if_owner",
)
DOCPERM_KEY = ("parent", "permlevel", *DOCPERM_FLAGS)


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


def _custom_docperms_of(role):
	"""Custom DocPerm rows of a Role, oldest first (creation, then name)."""
	return frappe.get_all(
		"Custom DocPerm",
		filters={"role": role},
		fields=["name", "creation", *DOCPERM_KEY],
		order_by="creation asc, name asc",
	)


def _dedupe_identical_custom_docperms(new):
	"""Delete Custom DocPerm rows of the new Role that are identical to an older row of the same Role."""
	seen = set()
	for row in _custom_docperms_of(new):
		key = tuple(row.get(field) for field in DOCPERM_KEY)
		if key in seen:
			frappe.delete_doc(
				"Custom DocPerm", row.name, force=True, ignore_permissions=True, ignore_on_trash=True
			)
		else:
			seen.add(key)


def _log_duplicate_custom_docperms(new):
	"""Log (parent, permlevel, if_owner) groups that still hold more than one row of the new Role: they differ in some flag."""
	counts = {}
	for row in _custom_docperms_of(new):
		key = (row.parent, row.permlevel, row.if_owner)
		counts[key] = counts.get(key, 0) + 1
	duplicates = sorted(key for key, count in counts.items() if count > 1)
	if duplicates:
		frappe.log_error(
			title="s04_rename_roles: duplicate Custom DocPerm",
			message=(
				f"{new!r}: (parent, permlevel, if_owner) groups with differing rows, not merged: {duplicates!r}"
			),
		)


def execute():
	for old, new in RENAMES:
		if not _exact(old):
			if frappe.db.exists("Role", old):
				# Only an accent/case variant of the old name exists: nothing is renamed, so report it.
				message = (
					f"s04: skipped {old!r} -> {new!r}: the old name exists only as an accent/case variant"
				)
				print(message)
				frappe.log_error(title="s04_rename_roles skipped", message=message)
			continue
		if _exact(new):
			# Both exist (created by hand, or fixtures synced before this patch): users holding both keep one row,
			# then every remaining link moves to the new Role and the old one is deleted.
			_drop_old_links_of_holders_of_new(old, new)
			frappe.rename_doc(
				"Role", old, new, force=True, merge=True, rebuild_search=False, show_alert=False
			)
			_dedupe_identical_custom_docperms(new)
			_log_duplicate_custom_docperms(new)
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
