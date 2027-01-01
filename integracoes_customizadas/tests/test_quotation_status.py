# Copyright (c) 2026, StillPulse Tecnologia LTDA and contributors
# For license information, please see license.txt
from pathlib import Path
from unittest.mock import call, patch

import frappe
from frappe.tests.utils import FrappeTestCase

from integracoes_customizadas.patches import s10_normalize_supplier_quotation_status as status_patch
from integracoes_customizadas.procurement import quotation_status as qs

MODULE = "integracoes_customizadas.procurement.quotation_status."


class TestQuotationStatus(FrappeTestCase):
	def test_request_goes_back_to_the_original_value(self):
		doc = frappe._dict(
			suppliers=[
				frappe._dict(quote_status=value)
				for value in ("Pendente", "Recebido", "Pending", "Received", None)
			]
		)
		qs.normalize_request(doc)
		self.assertEqual(
			[s.quote_status for s in doc.suppliers], ["Pending", "Received", "Pending", "Received", None]
		)

	def test_request_without_suppliers(self):
		qs.normalize_request(frappe._dict())

	def test_supplier_row_saved_alone_goes_back_to_the_original_value(self):
		# The e-mail saves only the row: a submitted one runs before_update_after_submit, a draft one before_validate.
		for event in ("before_validate", "before_update_after_submit"):
			with self.subTest(event=event):
				row = frappe.get_doc({"doctype": qs.TABLE, "quote_status": "Recebido"})
				row.run_method(event)
				self.assertEqual(row.quote_status, "Received")

	def test_quotation_normalizes_only_translated_rows_of_the_supplier(self):
		doc = frappe._dict(
			supplier="Fornecedor A",
			items=[
				frappe._dict(request_for_quotation="RFQ-1"),
				frappe._dict(request_for_quotation="RFQ-1"),
				frappe._dict(request_for_quotation=None),
			],
		)
		rows = [frappe._dict(name="L1", quote_status="Recebido")]
		with (
			patch(MODULE + "frappe.get_all", return_value=rows) as get_all,
			patch(MODULE + "frappe.db.set_value") as set_value,
		):
			qs.normalize_after_quotation(doc)
		filters = get_all.call_args.kwargs["filters"]
		self.assertEqual((filters["parent"], filters["supplier"]), (["in", ["RFQ-1"]], "Fornecedor A"))
		self.assertNotIn("Pending", filters["quote_status"][1])
		set_value.assert_called_once_with(qs.TABLE, "L1", "quote_status", "Received")

	def test_quotation_without_request_does_not_query(self):
		with patch(MODULE + "frappe.get_all") as get_all:
			qs.normalize_after_quotation(frappe._dict(supplier="A", items=[frappe._dict()]))
		get_all.assert_not_called()

	def test_events_are_registered(self):
		for doctype, event, handler in (
			("Supplier Quotation", "on_submit", "normalize_after_quotation"),
			("Supplier Quotation", "on_cancel", "normalize_after_quotation"),
			("Request for Quotation", "before_validate", "normalize_request"),
			("Request for Quotation", "before_update_after_submit", "normalize_request"),
			(qs.TABLE, "before_validate", "normalize_row"),
			(qs.TABLE, "before_update_after_submit", "normalize_row"),
		):
			with self.subTest(doctype=doctype, event=event):
				self.assertIn(MODULE + handler, frappe.get_doc_hooks()[doctype][event])

	def test_patch_fixes_existing_rows_without_changing_the_date(self):
		with patch.object(status_patch.frappe.db, "set_value") as set_value:
			status_patch.execute()
		self.assertEqual(
			set_value.call_args_list,
			[
				call(qs.TABLE, {"quote_status": t}, "quote_status", o, update_modified=False)
				for t, o in (("Pendente", "Pending"), ("Recebido", "Received"))
			],
		)

	def test_patch_is_registered_once(self):
		lines = Path(frappe.get_app_path("integracoes_customizadas", "patches.txt")).read_text().splitlines()
		self.assertEqual(lines.count(status_patch.__name__), 1)
