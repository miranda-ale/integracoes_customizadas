# Copyright (c) 2026, StillPulse Tecnologia LTDA and contributors
# See license.txt

"""Phase 2: the Role created by the app carries the name the s04 patch renames to."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from integracoes_customizadas.juridico.setup import ROLES_WORKSPACE
from integracoes_customizadas.patches import s04_rename_roles as rename_module
from integracoes_customizadas.patches.s04_rename_roles import RENAMES, execute


class TestRoleNames(FrappeTestCase):
	def test_code_uses_the_new_name(self):
		self.assertIn(RENAMES[0][1], str(ROLES_WORKSPACE))

	def test_patch_renames_links_and_is_idempotent(self):
		old, new = RENAMES[0]
		frappe.db.delete("Role", {"name": ("in", [old, new])})
		frappe.get_doc({"doctype": "Role", "role_name": old, "desk_access": 1}).insert()
		user = frappe.get_doc(
			{
				"doctype": "User",
				"email": "role-rename-integ@example.com",
				"first_name": "Role Rename",
				"roles": [{"role": old}],
				"send_welcome_email": 0,
			}
		).insert()
		execute()
		self.assertNotIn(old, frappe.get_all("Role", pluck="name"))
		self.assertEqual(frappe.db.get_value("Role", new, "role_name"), new)
		self.assertIn(new, frappe.get_roles(user.name))
		execute()
		self.assertEqual(
			frappe.get_all("Has Role", filters={"parent": user.name, "role": new}, pluck="role"), [new]
		)

	def test_patch_merges_when_both_names_exist(self):
		old, new = RENAMES[0]
		frappe.db.delete("Role", {"name": ("in", [old, new])})
		for name in (old, new):
			frappe.get_doc({"doctype": "Role", "role_name": name, "desk_access": 1}).insert()
		execute()
		self.assertEqual(frappe.get_all("Role", filters={"name": ("in", [old, new])}, pluck="name"), [new])

	def _throwaway_pair(self):
		old, new = "Test Rename Old Integ", "Test Rename New Integ"
		frappe.db.delete("Role", {"name": ("in", [old, new])})
		self.addCleanup(lambda: frappe.db.delete("Role", {"name": ("in", [old, new])}))
		return old, new

	def test_throwaway_only_old_exists_is_renamed_with_user_link(self):
		old, new = self._throwaway_pair()
		frappe.get_doc({"doctype": "Role", "role_name": old, "desk_access": 1}).insert()
		user = frappe.get_doc(
			{
				"doctype": "User",
				"email": "role-rename-only-old@example.com",
				"first_name": "Role Rename Only Old",
				"roles": [{"role": old}],
				"send_welcome_email": 0,
			}
		).insert()
		self.addCleanup(lambda: frappe.delete_doc("User", user.name, force=True, ignore_permissions=True))
		with patch.object(rename_module, "RENAMES", ((old, new),)):
			execute()
		self.assertEqual(frappe.get_all("Role", filters={"name": old}, pluck="name"), [])
		self.assertEqual(frappe.get_all("Role", filters={"name": new}, pluck="name"), [new])
		self.assertEqual(frappe.get_all("Has Role", filters={"parent": user.name}, pluck="role"), [new])

	def test_throwaway_both_exist_merges_user_link(self):
		old, new = self._throwaway_pair()
		for name in (old, new):
			frappe.get_doc({"doctype": "Role", "role_name": name, "desk_access": 1}).insert()
		user = frappe.get_doc(
			{
				"doctype": "User",
				"email": "role-rename-both@example.com",
				"first_name": "Role Rename Both",
				"roles": [{"role": old}],
				"send_welcome_email": 0,
			}
		).insert()
		self.addCleanup(lambda: frappe.delete_doc("User", user.name, force=True, ignore_permissions=True))
		with patch.object(rename_module, "RENAMES", ((old, new),)):
			execute()
		# Exact comparison in Python: the collation is case-insensitive, so a database match may hide a leftover.
		self.assertNotIn(old, frappe.get_all("Role", filters={"name": old}, pluck="name"))
		self.assertEqual(frappe.get_all("Role", filters={"name": new}, pluck="name"), [new])
		self.assertEqual(frappe.get_all("Has Role", filters={"parent": user.name}, pluck="role"), [new])

	def test_throwaway_user_with_both_roles_keeps_one_row(self):
		old, new = self._throwaway_pair()
		for name in (old, new):
			frappe.get_doc({"doctype": "Role", "role_name": name, "desk_access": 1}).insert()
		user = frappe.get_doc(
			{
				"doctype": "User",
				"email": "role-rename-both-roles@example.com",
				"first_name": "Role Rename Both Roles",
				"roles": [{"role": old}, {"role": new}],
				"send_welcome_email": 0,
			}
		).insert()
		self.addCleanup(lambda: frappe.delete_doc("User", user.name, force=True, ignore_permissions=True))
		with patch.object(rename_module, "RENAMES", ((old, new),)):
			execute()
		self.assertEqual(
			frappe.get_all("Has Role", filters={"parent": user.name, "parenttype": "User"}, pluck="role"),
			[new],
		)

	def test_throwaway_variant_of_new_name_skips(self):
		old, new = self._throwaway_pair()
		variant = new.upper()
		frappe.db.delete("Role", {"name": ("in", [variant])})
		self.addCleanup(lambda: frappe.db.delete("Role", {"name": ("in", [variant])}))
		frappe.get_doc({"doctype": "Role", "role_name": old, "desk_access": 1}).insert()
		frappe.get_doc({"doctype": "Role", "role_name": variant, "desk_access": 1}).insert()
		with (
			patch.object(rename_module, "RENAMES", ((old, new),)),
			patch.object(rename_module.frappe, "log_error") as log_error,
		):
			execute()
		log_error.assert_called_once()
		self.assertTrue(log_error.call_args.kwargs["title"].startswith("s04_rename_roles"))
		# Exact comparison in Python: the database collation may match the variant case-insensitively.
		role_names = frappe.get_all("Role", filters={"name": ("in", [old, new, variant])}, pluck="name")
		self.assertIn(old, role_names)
		self.assertIn(variant, role_names)
		self.assertNotIn(new, role_names)

	def _docperm_rows(self, role):
		return frappe.get_all(
			"Custom DocPerm",
			filters={"role": role, "parent": "ToDo"},
			fields=["name", "write"],
			order_by="creation asc, name asc",
		)

	def _add_todo_docperm(self, role, write):
		frappe.get_doc(
			{
				"doctype": "Custom DocPerm",
				"parent": "ToDo",
				"role": role,
				"permlevel": 0,
				"read": 1,
				"write": write,
				"if_owner": 0,
			}
		).insert(ignore_permissions=True)

	def _clean_todo_docperms(self, old, new):
		self.addCleanup(
			lambda: frappe.db.delete("Custom DocPerm", {"role": ("in", [old, new]), "parent": "ToDo"})
		)
		self.addCleanup(lambda: frappe.clear_cache(doctype="ToDo"))

	def test_throwaway_docperms_differing_only_in_if_owner_are_kept_without_log(self):
		old, new = self._throwaway_pair()
		self._clean_todo_docperms(old, new)
		for name in (old, new):
			frappe.get_doc({"doctype": "Role", "role_name": name, "desk_access": 1}).insert()
		for if_owner in (0, 1):
			frappe.get_doc(
				{
					"doctype": "Custom DocPerm",
					"parent": "ToDo",
					"role": new,
					"permlevel": 0,
					"read": 1,
					"write": 1,
					"if_owner": if_owner,
				}
			).insert(ignore_permissions=True)
		with (
			patch.object(rename_module, "RENAMES", ((old, new),)),
			patch.object(rename_module.frappe, "log_error") as log_error,
		):
			execute()
		titles = [call.kwargs["title"] for call in log_error.call_args_list]
		self.assertNotIn("s04_rename_roles: duplicate Custom DocPerm", titles)
		rows = frappe.get_all(
			"Custom DocPerm",
			filters={"role": new, "parent": "ToDo"},
			fields=["if_owner"],
			order_by="if_owner asc",
		)
		self.assertEqual([row.if_owner for row in rows], [0, 1])

	def test_throwaway_identical_docperms_keep_one_row(self):
		old, new = self._throwaway_pair()
		self._clean_todo_docperms(old, new)
		for name in (old, new):
			frappe.get_doc({"doctype": "Role", "role_name": name, "desk_access": 1}).insert()
		self._add_todo_docperm(old, 1)
		self._add_todo_docperm(new, 1)
		with patch.object(rename_module, "RENAMES", ((old, new),)):
			execute()
		rows = self._docperm_rows(new)
		self.assertEqual(len(rows), 1)
		self.assertEqual(frappe.get_all("Custom DocPerm", filters={"role": old}, pluck="name"), [])

	def test_throwaway_differing_docperms_are_kept_and_logged(self):
		old, new = self._throwaway_pair()
		self._clean_todo_docperms(old, new)
		for name in (old, new):
			frappe.get_doc({"doctype": "Role", "role_name": name, "desk_access": 1}).insert()
		self._add_todo_docperm(old, 1)
		self._add_todo_docperm(new, 0)
		with (
			patch.object(rename_module, "RENAMES", ((old, new),)),
			patch.object(rename_module.frappe, "log_error") as log_error,
		):
			execute()
		self.assertEqual(sorted(row.write for row in self._docperm_rows(new)), [0, 1])
		titles = [call.kwargs["title"] for call in log_error.call_args_list]
		self.assertIn("s04_rename_roles: duplicate Custom DocPerm", titles)

	def test_throwaway_variant_of_old_name_is_logged_and_skipped(self):
		old, new = self._throwaway_pair()
		variant = old.upper()
		frappe.db.delete("Role", {"name": ("in", [variant])})
		self.addCleanup(lambda: frappe.db.delete("Role", {"name": ("in", [variant])}))
		frappe.get_doc({"doctype": "Role", "role_name": variant, "desk_access": 1}).insert()
		with (
			patch.object(rename_module, "RENAMES", ((old, new),)),
			patch.object(rename_module.frappe, "log_error") as log_error,
		):
			execute()
		log_error.assert_called_once()
		self.assertTrue(log_error.call_args.kwargs["title"].startswith("s04_rename_roles skipped"))
		role_names = frappe.get_all("Role", filters={"name": ("in", [old, new, variant])}, pluck="name")
		self.assertIn(variant, role_names)
		self.assertNotIn(new, role_names)

	def test_throwaway_identical_docperms_patch_is_idempotent(self):
		old, new = self._throwaway_pair()
		self._clean_todo_docperms(old, new)
		for name in (old, new):
			frappe.get_doc({"doctype": "Role", "role_name": name, "desk_access": 1}).insert()
		self._add_todo_docperm(old, 1)
		self._add_todo_docperm(new, 1)
		with patch.object(rename_module, "RENAMES", ((old, new),)):
			execute()
			before = [row.name for row in self._docperm_rows(new)]
			execute()
		self.assertEqual([row.name for row in self._docperm_rows(new)], before)
		self.assertEqual(len(before), 1)
