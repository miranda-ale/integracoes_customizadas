"""Assuntos mais frequentes entre os processos judiciais cadastrados."""

import frappe
from frappe import _


@frappe.whitelist()
def get_data(chart_name: str | None = None, **kwargs):
	frappe.has_permission("Integ Legal Case", "read", throw=True)

	# O Table MultiSelect armazena um vínculo por assunto e processo.
	rows = frappe.get_list(
		"Integ Legal Case Subject Item",
		parent_doctype="Integ Legal Case",
		fields=["assunto", "COUNT(DISTINCT parent) AS total"],
		filters={"parenttype": "Integ Legal Case", "parentfield": "assuntos", "assunto": ["is", "set"]},
		group_by="assunto",
		order_by="total desc, assunto asc",
		limit_page_length=10,
	)
	if not rows:
		return {"labels": [], "datasets": [{"name": _("Processos"), "values": []}]}

	nomes = dict(
		frappe.get_all(
			"Integ Legal Subject",
			filters={"name": ["in", [row.assunto for row in rows]]},
			fields=["name", "nome"],
			as_list=True,
		)
	)
	return {
		"labels": [nomes.get(row.assunto) or row.assunto for row in rows],
		"datasets": [{"name": _("Processos"), "values": [row.total for row in rows]}],
	}
