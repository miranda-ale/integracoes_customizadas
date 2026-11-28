# Copyright (c) 2026, StillPulse Tecnologia LTDA and contributors
# See license.txt

"""Phase 2: English `Integ` name for the Role created by the app.

[pre_model_sync]: the DocType and Report JSON files already list the new name in their permissions, so the sync lands on the
renamed Role instead of creating a second one. ``frappe.rename_doc`` rewrites every Link to the Role (Has Role of users,
Reports and Workspaces, Custom DocPerm, standard DocPerm rows) and the ``role_name`` field. It does not rewrite free text
(Server Scripts, saved Reports, Custom Scripts).

Rules, per (old, new) pair:

- Exact-name match only: the old Role is found with an accent-sensitive lookup (``_exact``); a step without it is skipped.
- Both names exist exactly: the old Role is merged into the new one (every Has Role, Custom DocPerm and Workflow link moves
  to the new Role and the old one is deleted), so no user loses access.
- Otherwise: plain rename.
- ``frappe.db.exists`` is used only as the accent-insensitive collision guard before a plain rename; it is not the
  existence check of the old name, because it ignores accents and case.
"""

import frappe

RENAMES = (("Usuário Jurídico", "Integ Legal User"),)


def _exact(name):
	"""Exact, accent-sensitive existence check of a Role."""
	return name in frappe.get_all("Role", filters={"name": name}, pluck="name")


def execute():
	for old, new in RENAMES:
		if not _exact(old):
			continue
		if _exact(new):
			# Both exist (created by hand, or fixtures synced before this patch): move every Has Role,
			# Custom DocPerm and Workflow link to the new Role and delete the old one.
			frappe.rename_doc("Role", old, new, force=True, merge=True, show_alert=False)
		elif not frappe.db.exists("Role", new):
			frappe.rename_doc("Role", old, new, force=True, ignore_if_exists=True, show_alert=False)
	frappe.clear_cache()
