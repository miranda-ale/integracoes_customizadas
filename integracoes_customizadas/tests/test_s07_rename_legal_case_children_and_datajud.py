# Copyright (c) 2026, StillPulse Tecnologia LTDA and contributors
# For license information, please see license.txt

"""Phase 2 wave 3 of the DocTypes (ADR-009): the legal case child tables and the DataJud DocTypes carry the `Integ`
prefix, the old names are gone, the patch is a no-op on re-run, the parent `Processo Judicial` keeps its name and points
to the new child tables, and the Single values and the encrypted API key are merged into the new Single name."""

import frappe
from frappe.tests.utils import FrappeTestCase

from integracoes_customizadas.patches import s07_rename_legal_case_children_and_datajud as patch

SETTINGS = "Integ DataJud Settings"
SYNC_LOG = "Integ DataJud Sync Log"
# The parent and its two remaining children are renamed by s08 (wave 4, ADR-010).
PARENT = "Integ Legal Case"
TABLES = {
	"partes": "Integ Legal Case Party Item",
	"advogados": "Integ Legal Case Lawyer Item",
	"pedidos": "Integ Legal Case Claim Item",
	"audiencias": "Integ Legal Case Hearing Item",
	"depositos": "Integ Legal Case Deposit Item",
	"acordos": "Integ Legal Case Agreement Item",
	"custas": "Integ Legal Case Court Cost Item",
	# Renamed in wave 4 (s08, ADR-010), with the parent.
	"assuntos": "Integ Legal Case Subject Item",
	"movimentos": "Integ Legal Case Movement Item",
}


class TestRenameLegalCaseChildrenAndDataJud(FrappeTestCase):
	def test_map_is_the_approved_one(self):
		self.assertEqual(
			dict(patch.RENAMES),
			{
				"DataJud Settings": SETTINGS,
				"DataJud Sync Log": SYNC_LOG,
				"Processo Judicial Acordo": "Integ Legal Case Agreement Item",
				"Processo Judicial Advogado": "Integ Legal Case Lawyer Item",
				"Processo Judicial Audiencia": "Integ Legal Case Hearing Item",
				"Processo Judicial Custa": "Integ Legal Case Court Cost Item",
				"Processo Judicial Deposito": "Integ Legal Case Deposit Item",
				"Processo Judicial Parte": "Integ Legal Case Party Item",
				"Processo Judicial Pedido": "Integ Legal Case Claim Item",
			},
		)
		self.assertNotIn(PARENT, dict(patch.RENAMES))

	def test_new_doctypes_exist_and_old_ones_do_not(self):
		for old, new in patch.RENAMES:
			self.assertTrue(patch._exists_exactly(new), new)
			self.assertFalse(patch._exists_exactly(old), old)
			if new != SETTINGS:
				self.assertTrue(frappe.db.table_exists(new), new)
				self.assertFalse(frappe.db.table_exists(old), old)
		self.assertTrue(patch._exists_exactly(PARENT))

	def test_rerun_is_a_no_op(self):
		patch.execute()
		for old, new in patch.RENAMES:
			self.assertTrue(patch._exists_exactly(new), new)
			self.assertFalse(patch._exists_exactly(old), old)
			self.assertFalse(frappe.db.sql("select 1 from `__UserSettings` where `doctype` = %s", old))
		self.assertFalse(frappe.db.sql("select 1 from `tabSingles` where `doctype` = 'DataJud Settings'"))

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
		old, new = patch.RENAMES[0]
		original = patch._exists_exactly
		patch._exists_exactly = lambda name: name == old
		try:
			with self.assertRaises(frappe.ValidationError):
				patch._check_not_both(old, new)  # the new table exists on a migrated site
			patch._exists_exactly = lambda name: name == "DataJud Settings"
			patch._check_not_both(*patch.SETTINGS)  # a Single has no table: no stop
		finally:
			patch._exists_exactly = original

	def test_exact_check_is_accent_and_case_sensitive(self):
		self.assertTrue(patch._exists_exactly(SETTINGS))
		self.assertFalse(patch._exists_exactly(SETTINGS.lower()))
		self.assertFalse(patch._exists_exactly("Integ Legal Case Party Ítem"))

	def test_parent_keeps_its_name_and_points_to_the_new_children(self):
		meta = frappe.get_meta(PARENT)
		for fieldname, child in TABLES.items():
			self.assertEqual(meta.get_field(fieldname).options, child, fieldname)
			child_meta = frappe.get_meta(child)
			self.assertTrue(child_meta.istable, child)

	def test_settings_is_a_single_with_the_api_key_and_the_circuit_state(self):
		meta = frappe.get_meta(SETTINGS)
		self.assertTrue(meta.issingle)
		self.assertEqual(meta.get_field("api_key").fieldtype, "Password")
		for fieldname in (
			"circuito_aberto",
			"circuito_tipo_falha",
			"circuito_proxima_tentativa",
			"falhas_consecutivas",
		):
			self.assertTrue(meta.get_field(fieldname), fieldname)
		self.assertFalse(frappe.get_meta(SYNC_LOG).issingle)

	def test_single_values_and_password_are_merged_into_the_new_name(self):
		old, new = "DataJud Settings", SETTINGS
		self.addCleanup(self._clean_synthetic_rows, old, new)
		self._clean_synthetic_rows(old, new)
		frappe.db.sql(
			"insert into `tabSingles` (`doctype`, `field`, `value`) values (%s, 's07_only_old', 'old'), "
			"(%s, 's07_both', 'old')",
			(old, old),
		)
		frappe.db.sql(
			"insert into `tabSingles` (`doctype`, `field`, `value`) values (%s, 's07_both', 'new')", (new,)
		)
		frappe.db.sql(
			"insert into `__Auth` (`doctype`, `name`, `fieldname`, `password`, `encrypted`) "
			"values (%s, %s, 's07_key', 'cipher', 1)",
			(old, old),
		)
		for _run in range(2):  # the second run changes nothing
			patch._move_single_values(old, new)
			self.assertEqual(self._values(new, "s07_only_old"), ["old"])
			self.assertEqual(self._values(new, "s07_both"), ["new"])  # a value under the new name wins
			self.assertEqual(
				frappe.db.sql(
					"select `password`, `encrypted` from `__Auth` where `doctype` = %s and `name` = %s "
					"and `fieldname` = 's07_key'",
					(new, new),
				),
				(("cipher", 1),),
			)
			self.assertFalse(frappe.db.sql("select 1 from `tabSingles` where `doctype` = %s", (old,)))
			self.assertFalse(frappe.db.sql("select 1 from `__Auth` where `doctype` = %s", (old,)))

	@staticmethod
	def _values(doctype, field):
		return [
			r[0]
			for r in frappe.db.sql(
				"select `value` from `tabSingles` where `doctype` = %s and `field` = %s", (doctype, field)
			)
		]

	@staticmethod
	def _clean_synthetic_rows(old, new):
		for doctype in (old, new):
			frappe.db.sql(
				"delete from `tabSingles` where `doctype` = %s and `field` in ('s07_only_old', 's07_both')",
				(doctype,),
			)
			frappe.db.sql("delete from `__Auth` where `doctype` = %s and `fieldname` = 's07_key'", (doctype,))

	def test_code_and_workspace_cite_the_new_names(self):
		from integracoes_customizadas import workspace_links

		self.assertIn(
			("Judicial", (SYNC_LOG,)), dict((w[0], w[2]) for w in workspace_links.WORKSPACES)["Integ Legal"]
		)
		self.assertTrue(frappe.db.exists("Workspace Link", {"parent": "Integ Legal", "link_to": SETTINGS}))
		self.assertFalse(
			frappe.db.exists("Workspace Link", {"parent": "Integ Legal", "link_to": "DataJud Settings"})
		)

	def test_json_values_are_replaced_only_on_exact_match_and_never_in_labels(self):
		mapping = dict(patch.RENAMES)
		changed, data = patch._replace_values(
			[
				{"link_to": "DataJud Settings", "label": "DataJud Settings"},
				{"type": "card", "data": {"card_name": "DataJud Sync Log"}},
				["Processo Judicial Parte", "cpf", "=", "x"],
				["Processo Judicial", "status_processo", "=", "Em andamento"],
				"DataJud Settings antigas",
			],
			mapping,
		)
		self.assertTrue(changed)
		self.assertEqual(
			data,
			[
				{"link_to": SETTINGS, "label": "DataJud Settings"},
				{"type": "card", "data": {"card_name": "DataJud Sync Log"}},
				["Integ Legal Case Party Item", "cpf", "=", "x"],
				["Processo Judicial", "status_processo", "=", "Em andamento"],
				"DataJud Settings antigas",
			],
		)
