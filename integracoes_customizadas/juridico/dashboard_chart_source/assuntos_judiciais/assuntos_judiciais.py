"""Assuntos mais frequentes entre os processos judiciais cadastrados."""

import frappe
from frappe import _

from integracoes_customizadas.juridico.indicators import contar_assuntos


@frappe.whitelist()
def get_data(chart_name: str | None = None, **kwargs):
	frappe.has_permission("Integ Legal Case", "read", throw=True)

	# O Table MultiSelect armazena um vínculo por assunto e processo.
	rows = contar_assuntos(
		{"parenttype": "Integ Legal Case", "parentfield": "assuntos", "assunto": ["is", "set"]}, limite=10
	)
	if not rows:
		return {"labels": [], "datasets": [{"name": _("Processos"), "values": []}]}

	nomes = dict(
		frappe.get_all(
			"Integ Legal Subject",
			filters={"name": ["in", [assunto for assunto, _total in rows]]},
			fields=["name", "nome"],
			as_list=True,
		)
	)
	return {
		"labels": [nomes.get(assunto) or assunto for assunto, _total in rows],
		"datasets": [{"name": _("Processos"), "values": [total for _assunto, total in rows]}],
	}
