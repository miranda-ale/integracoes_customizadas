# Copyright (c) 2026, StillPulse Tecnologia LTDA and contributors
# For license information, please see license.txt
"""Supplier quotation status (`quote_status`) on Request for Quotation suppliers, always the original value.

ERPNext v15 writes `_("Pending")`/`_("Received")` when a Supplier Quotation is submitted or cancelled. With a
Portuguese user the stored value is "Pendente"/"Recebido", outside the Select options, and the Request for Quotation
can no longer be saved or e-mailed. Translation belongs to the screen: here the value goes back to English.

"Update Items" on a submitted Supplier Quotation writes the translated status after those events. It stays until the
Request for Quotation is saved or e-mailed; the e-mail saves only the supplier row, hence the row events.

Workaround for an ERPNext defect: remove it once ERPNext stops storing the translated value.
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
	for row in doc.get("suppliers") or []:
		normalize_row(row)


def normalize_row(doc, method=None):
	"""Supplier row saved on its own, as the e-mail does: before_validate (draft) or before_update_after_submit."""
	doc.quote_status = originals_by_translation().get(doc.quote_status, doc.quote_status)
