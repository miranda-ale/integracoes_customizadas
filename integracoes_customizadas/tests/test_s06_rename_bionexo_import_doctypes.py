# Copyright (c) 2026, StillPulse Tecnologia LTDA and contributors
# For license information, please see license.txt

"""Phase 2 wave 2 of the DocTypes (ADR-008): the `Integ` Bionexo import DocTypes exist, the old names are gone, the
patch is a no-op on re-run, child rows follow the new parenttype and the code that cites the import by name (cancel and
delete hooks of the ERPNext documents, auto-cancel exemption, Buying workspace) uses the new names. Submit, cancel and
amend under the new name are covered in `test_bionexo_import.py` (it has the purchasing fixtures)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from integracoes_customizadas.bionexo import importacao, setup
from integracoes_customizadas.patches import s06_rename_bionexo_import_doctypes as patch

IMPORT = "Integ Bionexo Import"
QUOTATION = "Integ Bionexo Import Quotation Item"
SUPPLIER = "Integ Bionexo Import Supplier Item"
LINE = "Integ Bionexo Import Line Item"


class TestRenameBionexoImportDoctypes(FrappeTestCase):
	def test_map_is_the_approved_one(self):
		self.assertEqual(
			dict(patch.RENAMES),
			{
				"Importacao Bionexo": IMPORT,
				"Importacao Bionexo Cotacao": QUOTATION,
				"Importacao Bionexo Fornecedor": SUPPLIER,
				"Importacao Bionexo Item": LINE,
			},
		)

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

	def test_both_names_present_stops_the_patch(self):
		old, new = patch.RENAMES[0]
		original = patch._exists_exactly
		patch._exists_exactly = lambda name: True
		try:
			with self.assertRaises(frappe.ValidationError):
				patch._rename_doctype(old, new)
		finally:
			patch._exists_exactly = original

	def test_exact_check_is_accent_and_case_sensitive(self):
		self.assertTrue(patch._exists_exactly(IMPORT))
		self.assertFalse(patch._exists_exactly(IMPORT.lower()))
		self.assertFalse(patch._exists_exactly("Integ Bionexo Impört"))

	def test_link_and_table_options_point_to_new_names(self):
		expected = {
			(IMPORT, "fornecedores"): SUPPLIER,
			(IMPORT, "itens"): LINE,
			(IMPORT, "cotacoes"): QUOTATION,
			(IMPORT, "amended_from"): IMPORT,
			(IMPORT, "material_request"): "Material Request",
			(IMPORT, "request_for_quotation"): "Request for Quotation",
			(QUOTATION, "supplier_quotation"): "Supplier Quotation",
			(QUOTATION, "purchase_order"): "Purchase Order",
		}
		for (doctype, fieldname), options in expected.items():
			self.assertEqual(
				frappe.get_meta(doctype).get_field(fieldname).options, options, (doctype, fieldname)
			)

	def test_only_the_import_is_submittable_and_the_others_are_child_tables(self):
		for _old, new in patch.RENAMES:
			meta = frappe.get_meta(new)
			self.assertEqual(bool(meta.is_submittable), new == IMPORT, new)
			self.assertEqual(bool(meta.istable), new != IMPORT, new)
			self.assertFalse(meta.issingle, new)

	def test_erpnext_documents_find_the_import_under_the_new_name(self):
		# The link check of a cancel/delete of an ERPNext document walks the Link fields that point to it.
		from frappe.model.rename_doc import get_link_fields

		for doctype, (table, fieldname) in importacao.IMPORT_LINKS.items():
			self.assertIn(table, (IMPORT, QUOTATION), doctype)
			self.assertIn(
				(table, fieldname), {(f["parent"], f["fieldname"]) for f in get_link_fields(doctype)}, doctype
			)

	def test_hooks_and_workspace_cite_the_new_name(self):
		self.assertIn(IMPORT, frappe.get_hooks("auto_cancel_exempted_doctypes"))
		self.assertNotIn("Importacao Bionexo", frappe.get_hooks("auto_cancel_exempted_doctypes"))
		doc = frappe._dict(doctype="Purchase Order", ignore_linked_doctypes=())
		importacao.release_cancellation(doc)
		self.assertEqual(doc.ignore_linked_doctypes, (IMPORT,))
		self.assertEqual(setup.LINKS[0][0], IMPORT)

	def test_json_values_are_replaced_only_on_exact_match_and_never_in_labels(self):
		mapping = dict(patch.RENAMES)
		changed, data = patch._replace_values(
			[
				{"link_to": "Importacao Bionexo", "label": "Importacao Bionexo"},
				{"type": "card", "data": {"card_name": "Importacao Bionexo"}},
				["Importacao Bionexo", "status", "=", "Pronto"],
				["Importacao Bionexo Cotacao", "supplier", "is", "set"],
				"Importacao Bionexo de outubro",
			],
			mapping,
		)
		self.assertTrue(changed)
		self.assertEqual(
			data,
			[
				{"link_to": IMPORT, "label": "Importacao Bionexo"},
				{"type": "card", "data": {"card_name": "Importacao Bionexo"}},
				[IMPORT, "status", "=", "Pronto"],
				[QUOTATION, "supplier", "is", "set"],
				"Importacao Bionexo de outubro",
			],
		)

	def test_child_rows_follow_the_new_parenttype(self):
		for child, fieldname in ((QUOTATION, "cotacoes"), (SUPPLIER, "fornecedores"), (LINE, "itens")):
			name = f"s06-test-{fieldname}"
			frappe.get_doc(
				{
					"doctype": child,
					"name": name,
					"parent": "s06-test-parent",
					"parenttype": "Importacao Bionexo",
					"parentfield": fieldname,
					"idx": 1,
				}
			).db_insert()
		patch._move_child_parenttype("Importacao Bionexo", IMPORT)
		for child, fieldname in ((QUOTATION, "cotacoes"), (SUPPLIER, "fornecedores"), (LINE, "itens")):
			self.assertEqual(frappe.db.get_value(child, f"s06-test-{fieldname}", "parenttype"), IMPORT, child)
