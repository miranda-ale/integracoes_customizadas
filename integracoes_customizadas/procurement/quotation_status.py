# Copyright (c) 2026, BHCL and contributors
# For license information, please see license.txt
"""Supplier quotation status (`quote_status`) on Request for Quotation suppliers, always the original value.

ERPNext v15 writes `_("Pending")`/`_("Received")` when a Supplier Quotation is submitted or cancelled. With a
Portuguese user the stored value is "Pendente"/"Recebido", outside the Select options, and the Request for Quotation
can no longer be saved or e-mailed. Translation belongs to the screen: here the value goes back to English.
"""

import frappe
from frappe import _

FIXED_TRANSLATIONS = {"Pendente": "Pending", "Recebido": "Received"}
TABLE = "Request for Quotation Supplier"


def originals_by_translation():
	"""{translated value: original value}, in the request language and in Portuguese."""
	translations = {_("Pending"): "Pending", _("Received"): "Received", **FIXED_TRANSLATIONS}
	return {translated: original for translated, original in translations.items() if translated != original}


def normalize_after_quotation(doc, method=None):
	"""Supplier Quotation on_submit / on_cancel: runs after ERPNext writes the translated status."""
	requests = {
		item.request_for_quotation for item in doc.get("items") or [] if item.get("request_for_quotation")
	}
	if not requests:
		return
	originals = originals_by_translation()
	for row in frappe.get_all(
		TABLE,
		filters={
			"parenttype": "Request for Quotation",
			"parent": ["in", list(requests)],
			"supplier": doc.supplier,
			"quote_status": ["in", list(originals)],
		},
		fields=["name", "quote_status"],
	):
		frappe.db.set_value(TABLE, row.name, "quote_status", originals[row.quote_status])


def normalize_request(doc, method=None):
	"""Request for Quotation before_validate / before_update_after_submit: covers values already translated."""
	originals = originals_by_translation()
	for row in doc.get("suppliers") or []:
		row.quote_status = originals.get(row.quote_status, row.quote_status)
