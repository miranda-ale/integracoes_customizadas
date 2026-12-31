# Copyright (c) 2026, StillPulse Tecnologia LTDA and contributors
# For license information, please see license.txt

import frappe
from frappe import _


def execute(filters=None):
	columns = get_columns()
	data = get_data(filters)
	return columns, data


def get_columns():
	return [
		{
			"fieldname": "edital",
			"label": _("Edital"),
			"fieldtype": "Link",
			"options": "Integ Notice",
			"width": 150,
		},
		{"fieldname": "titulo_edital", "label": _("Título do Edital"), "fieldtype": "Data", "width": 200},
		{
			"fieldname": "etapa",
			"label": _("Etapa"),
			"fieldtype": "Link",
			"options": "Interview Round",
			"width": 200,
		},
		{"fieldname": "ordem_etapa", "label": _("Ordem"), "fieldtype": "Int", "width": 80},
		{
			"fieldname": "candidato",
			"label": _("Candidato"),
			"fieldtype": "Link",
			"options": "Job Applicant",
			"width": 150,
		},
		{"fieldname": "nome_candidato", "label": _("Nome do Candidato"), "fieldtype": "Data", "width": 200},
		{"fieldname": "status", "label": _("Status"), "fieldtype": "Data", "width": 100},
	]


def get_data(filters):
	# Every filter key is always bound; a falsy value (missing or empty) becomes None,
	# which disables its condition in the static SQL below.
	values = {
		"edital": filters.get("edital") or None,
		"etapa": filters.get("etapa") or None,
		"status": filters.get("status") or None,
	}

	data = frappe.db.sql(
		"""
		SELECT
			e.name as edital,
			e.titulo as titulo_edital,
			ec.etapa_atual as etapa,
			COALESCE(ee.ordem, 0) as ordem_etapa,
			ec.job_applicant as candidato,
			ec.applicant_name as nome_candidato,
			ec.status_candidato as status
		FROM `tabInteg Notice` e
		INNER JOIN `tabInteg Notice Candidate Item` ec ON ec.parent = e.name
		LEFT JOIN `tabInteg Notice Stage Item` ee ON ee.parent = e.name AND ee.interview_round = ec.etapa_atual
		WHERE 1=1
			AND (%(edital)s IS NULL OR e.name = %(edital)s)
			AND (%(etapa)s IS NULL OR ec.etapa_atual = %(etapa)s)
			AND (%(status)s IS NULL OR ec.status_candidato = %(status)s)
		ORDER BY e.name, ee.ordem, ec.applicant_name
	""",
		values,
		as_dict=True,
	)

	return data


@frappe.whitelist()
def get_filter_options():
	"""Retorna opções para os filtros do relatório."""
	frappe.has_permission("Integ Notice", "read", throw=True)

	editais = frappe.get_list("Integ Notice", fields=["name", "titulo"], limit_page_length=0)
	etapas = frappe.get_all("Interview Round", fields=["name"])

	return {
		"editais": editais,
		"etapas": etapas,
		"status": ["Inscrito", "Aprovado", "Reprovado", "Eliminado"],
	}
