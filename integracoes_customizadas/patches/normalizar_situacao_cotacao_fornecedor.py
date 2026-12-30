import frappe

from integracoes_customizadas.procurement.quotation_status import FIXED_TRANSLATIONS, TABLE


def execute():
	"""Replace "Pendente"/"Recebido" with "Pending"/"Received" on existing Request for Quotation suppliers.

	The module keeps the name it has on `main`, so a site that already ran it there does not run it again.
	"""
	for translated, original in FIXED_TRANSLATIONS.items():
		frappe.db.set_value(
			TABLE, {"quote_status": translated}, "quote_status", original, update_modified=False
		)
