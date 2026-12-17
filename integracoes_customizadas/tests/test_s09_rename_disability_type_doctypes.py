# Copyright (c) 2026, StillPulse Tecnologia LTDA and contributors
# For license information, please see license.txt

"""Phase 2 wave 5 of the DocTypes (ADR-011): the disability type catalogue and its child table carry the `Integ`
prefix, the old names are gone, the patch is a no-op on re-run, the Employee Table MultiSelect field points to the new
child table (fieldname unchanged) and its rows keep `parenttype = 'Employee'`."""

import json
import os

import frappe
from frappe.tests.utils import FrappeTestCase

from integracoes_customizadas.patches import s09_rename_disability_type_doctypes as patch

CATALOGUE = "Integ Disability Type"
CHILD = "Integ Disability Type Item"
FIELD = "custom_tipo_de_deficiencia"


class TestRenameDisabilityTypeDocTypes(FrappeTestCase):
	def test_map_is_the_approved_one(self):
		self.assertEqual(
			dict(patch.RENAMES),
			{"Tipo de Deficiencia": CATALOGUE, "Tipo de Deficiencia Item": CHILD},
		)
		self.assertEqual(patch.CHILD, ("Tipo de Deficiencia Item", CHILD))

	def test_new_doctypes_exist_and_old_ones_do_not(self):
		for old, new in patch.RENAMES:
			self.assertTrue(patch._exists_exactly(new), new)
			self.assertFalse(patch._exists_exactly(old), old)
			self.assertTrue(frappe.db.table_exists(new), new)
			self.assertFalse(frappe.db.table_exists(old), old)

	def test_rerun_is_a_no_op(self):
		patch.execute()
		for old, new in patch.RENAMES:
			self.assertTrue(patch._exists_exactly(new), new)
			self.assertFalse(patch._exists_exactly(old), old)
			self.assertFalse(frappe.db.sql("select 1 from `__UserSettings` where `doctype` = %s", old))
		self.assertEqual(frappe.db.get_value("Custom Field", f"Employee-{FIELD}", "options"), CHILD)

	def test_both_names_present_stops_the_patch(self):
		old, new = patch.RENAMES[0]
		original = patch._exists_exactly
		patch._exists_exactly = lambda name: True
		try:
			with self.assertRaises(frappe.ValidationError):
				patch._rename_doctype(old, new)
		finally:
			patch._exists_exactly = original

	def test_leftover_table_under_the_new_name_stops_the_patch(self):
		original = patch._exists_exactly
		try:
			for old, new in patch.RENAMES:
				patch._exists_exactly = lambda name, old=old: name == old
				with self.assertRaises(frappe.ValidationError):
					patch._check_not_both(old, new)  # the new table exists on a migrated site
		finally:
			patch._exists_exactly = original

	def test_exact_check_is_accent_and_case_sensitive(self):
		self.assertTrue(patch._exists_exactly(CATALOGUE))
		self.assertFalse(patch._exists_exactly(CATALOGUE.lower()))
		self.assertFalse(patch._exists_exactly("Integ Disability Typé"))

	def test_child_links_the_catalogue_and_employee_field_uses_the_child(self):
		child = frappe.get_meta(CHILD)
		self.assertTrue(child.istable)
		self.assertEqual(child.get_field("tipo_de_deficiencia").options, CATALOGUE)
		field = frappe.get_meta("Employee").get_field(FIELD)
		self.assertIsNotNone(field)
		self.assertEqual(field.fieldtype, "Table MultiSelect")
		self.assertEqual(field.options, CHILD)

	def test_fixture_ships_the_new_options(self):
		path = os.path.join(frappe.get_app_path("integracoes_customizadas"), "fixtures", "custom_field.json")
		with open(path, encoding="utf-8") as f:
			fields = {row["name"]: row for row in json.load(f)}
		self.assertEqual(fields[f"Employee-{FIELD}"]["options"], CHILD)
		self.assertEqual(fields[f"Employee-{FIELD}"]["fieldname"], FIELD)

	def test_employee_field_pass_moves_only_the_exact_old_name(self):
		name = frappe.db.get_value("Custom Field", {"dt": "Employee", "fieldname": FIELD}, "name")
		self.addCleanup(frappe.db.set_value, "Custom Field", name, "options", CHILD, update_modified=False)
		for value, expected in (
			("Tipo de Deficiencia Item", CHILD),
			("tipo de deficiencia item", "tipo de deficiencia item"),
		):
			frappe.db.set_value("Custom Field", name, "options", value, update_modified=False)
			for _run in range(2):  # the second run changes nothing
				patch._point_employee_field_to_new_table(*patch.CHILD)
				self.assertEqual(frappe.db.get_value("Custom Field", name, "options"), expected)

	def test_employee_rows_keep_their_parenttype(self):
		# The rows of the Employee field keep `parenttype = 'Employee'` (compared in Python: exact name only).
		table = frappe.qb.DocType(CHILD)
		parenttypes = (
			frappe.qb.from_(table)
			.select(table.parenttype)
			.where(table.parentfield == FIELD)
			.distinct()
			.run(pluck=True)
		)
		self.assertTrue(set(parenttypes) <= {"Employee"}, parenttypes)

	def test_workspace_links_the_new_catalogue(self):
		from integracoes_customizadas import workspace_links

		cards = dict((w[0], w[2]) for w in workspace_links.WORKSPACES)["Integ Integrations"]
		self.assertIn(("Cadastros", (CATALOGUE,)), cards)
		self.assertFalse(
			frappe.db.exists("Workspace Link", {"link_type": "DocType", "link_to": "Tipo de Deficiencia"})
		)

	def test_json_values_are_replaced_only_on_exact_match_and_never_in_labels(self):
		changed, data = patch._replace_values(
			[
				{"type": "shortcut", "data": {"shortcut_name": "Tipo de Deficiencia"}},
				["Tipo de Deficiencia Item", "tipo_de_deficiencia", "=", "Visual"],
				"Tipo de Deficiencia antigo",
			],
			dict(patch.RENAMES),
		)
		self.assertTrue(changed)
		self.assertEqual(
			data,
			[
				{"type": "shortcut", "data": {"shortcut_name": "Tipo de Deficiencia"}},
				[CHILD, "tipo_de_deficiencia", "=", "Visual"],
				"Tipo de Deficiencia antigo",
			],
		)
