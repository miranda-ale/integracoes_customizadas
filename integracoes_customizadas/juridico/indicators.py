"""Indicadores do painel do workspace Juridico (Custom HTML Block "Juridico Indicadores").

As contagens saem das linhas que o usuário pode ler (`frappe.get_list`), sem função SQL em texto: o Frappe v16 recusa
`count(name) as total` e o v15 não aceita a forma nova.
"""

from collections import Counter

import frappe
from frappe.utils import add_days, flt, getdate, today

PROCESSO = "Integ Legal Case"
PARECER = "CLM Legal Evaluation"
DIAS_SEM_ATUALIZACAO = 90
DIAS_NOVOS = 30
TOP_ASSUNTOS = 5


def _filtros(company, extra=None):
	filtros = dict(extra or {})
	if company:
		filtros["empresa"] = company
	return filtros


def _contar(doctype, filtros):
	return len(frappe.get_list(doctype, filters=filtros, pluck="name", limit_page_length=0))


def _por_status(company):
	linhas = frappe.get_list(
		PROCESSO,
		filters=_filtros(company),
		fields=["status_processo", "valor_causa"],
		limit_page_length=0,
	)
	andamento = encerrados = 0
	valor_andamento = 0.0
	for linha in linhas:
		if linha.status_processo == "Encerrado":
			encerrados += 1
		else:
			andamento += 1
			valor_andamento += flt(linha.valor_causa)
	return andamento, encerrados, valor_andamento


def contar_assuntos(filtros, limite):
	"""Assuntos com mais processos: `[(assunto, total)]`. O mesmo assunto repetido no processo conta uma vez."""
	linhas = frappe.get_list(
		"Integ Legal Case Subject Item",
		parent_doctype=PROCESSO,
		fields=["assunto", "parent"],
		filters=filtros,
		limit_page_length=0,
	)
	totais = Counter(assunto for assunto, _processo in {(r.assunto, r.parent) for r in linhas})
	return sorted(totais.items(), key=lambda item: (-item[1], item[0]))[:limite]


def _top_assuntos(company):
	filtros = {"parenttype": PROCESSO, "parentfield": "assuntos", "assunto": ["is", "set"]}
	if company:
		pais = frappe.get_list(PROCESSO, filters=_filtros(company), pluck="name", limit_page_length=0)
		if not pais:
			return []
		filtros["parent"] = ["in", pais]
	totais = contar_assuntos(filtros, TOP_ASSUNTOS)
	nomes = dict(
		frappe.get_all(
			"Integ Legal Subject",
			filters={"name": ["in", [assunto for assunto, _total in totais]]},
			fields=["name", "nome"],
			as_list=True,
		)
	)
	return [{"assunto": nomes.get(assunto) or assunto, "total": total} for assunto, total in totais]


def _pareceres(company):
	"""Pareceres Juridicos do CLM; None quando o app nao existe ou o usuario nao le o DocType."""
	if not frappe.db.exists("DocType", PARECER) or not frappe.has_permission(PARECER, "read"):
		return None
	filtros = {"company": company} if company else {}
	por_status = Counter(frappe.get_list(PARECER, filters=filtros, pluck="docstatus", limit_page_length=0))
	return {
		"rascunho": por_status.get(0, 0),
		"emitidos": por_status.get(1, 0),
		"cancelados": por_status.get(2, 0),
	}


@frappe.whitelist()
def get_dashboard(company: str | None = None) -> dict:
	frappe.has_permission(PROCESSO, "read", throw=True)
	if company:
		frappe.has_permission("Company", doc=company, throw=True)

	hoje = getdate(today())
	andamento, encerrados, valor_andamento = _por_status(company)
	em_andamento = {"status_processo": ["!=", "Encerrado"]}
	limite = add_days(hoje, -DIAS_SEM_ATUALIZACAO)

	return {
		"referencia": hoje.strftime("%d/%m/%Y"),
		"dias_sem_atualizacao": DIAS_SEM_ATUALIZACAO,
		"dias_novos": DIAS_NOVOS,
		"andamento": andamento,
		"encerrados": encerrados,
		"total": andamento + encerrados,
		"valor_andamento": valor_andamento,
		"novos": _contar(PROCESSO, _filtros(company, {"creation": [">=", add_days(hoje, -DIAS_NOVOS)]})),
		"sem_atualizacao": _contar(
			PROCESSO,
			_filtros(
				company,
				{**em_andamento, "data_hora_ultima_atualizacao": ["<", limite]},
			),
		),
		"risco_alto": _contar(PROCESSO, _filtros(company, {**em_andamento, "risco": "Alto"})),
		"rascunhos": _contar(PROCESSO, _filtros(company, {"situacao_cadastro": "Rascunho"})),
		"assuntos": _top_assuntos(company),
		"pareceres": _pareceres(company),
	}
