"""Indicadores do painel do workspace Juridico (Custom HTML Block "Juridico Indicadores").

O Frappe v16 recusa função SQL em texto (`count(name) as total`) e o v15 não aceita a forma nova: ver `agregado`.
"""

import frappe
from frappe.query_builder.functions import Count
from frappe.utils import add_days, cint, flt, getdate, today

PROCESSO = "Integ Legal Case"
ASSUNTO_DO_PROCESSO = "Integ Legal Case Subject Item"
PARECER = "CLM Legal Evaluation"
DIAS_SEM_ATUALIZACAO = 90
DIAS_NOVOS = 30
TOP_ASSUNTOS = 5
VERSAO_FRAPPE = cint(frappe.__version__.split(".")[0])


def _filtros(company, extra=None):
	filtros = dict(extra or {})
	if company:
		filtros["empresa"] = company
	return filtros


def agregado(funcao, campo, apelido):
	"""Campo de `fields` com função de agregação, na forma que a versão do Frappe aceita."""
	if VERSAO_FRAPPE >= 16:
		return {funcao.upper(): campo, "as": apelido}
	return f"{funcao}({campo}) as {apelido}"


def _contar(doctype, filtros):
	return frappe.get_list(doctype, filters=filtros, fields=[agregado("count", "name", "total")])[0].total


def _por_status(company):
	linhas = frappe.get_list(
		PROCESSO,
		filters=_filtros(company),
		fields=[
			"status_processo",
			agregado("count", "name", "total"),
			agregado("sum", "valor_causa", "valor"),
		],
		group_by="status_processo",
	)
	andamento = encerrados = 0
	valor_andamento = 0.0
	for linha in linhas:
		if linha.status_processo == "Encerrado":
			encerrados += linha.total
		else:
			andamento += linha.total
			valor_andamento += flt(linha.valor)
	return andamento, encerrados, valor_andamento


def contar_assuntos(filtros, limite):
	"""Assuntos com mais processos: `[(assunto, total)]`. O mesmo assunto repetido no processo conta uma vez.

	Só conta os processos que o usuário lê. O `get_list` do v16 não tem contagem distinta: lá ela entra na consulta que
	o `get_query` monta já com as permissões."""
	if VERSAO_FRAPPE >= 16:
		item = frappe.qb.DocType(ASSUNTO_DO_PROCESSO)
		processos = Count(item.parent).distinct().as_("total")
		linhas = (
			frappe.qb.get_query(
				ASSUNTO_DO_PROCESSO,
				parent_doctype=PROCESSO,
				fields=["assunto"],
				filters=filtros,
				group_by="assunto",
				limit=limite,
				ignore_permissions=False,
			)
			.select(processos)
			.orderby(processos, order=frappe.qb.desc)
			.orderby(item.assunto)
			.run(as_dict=True)
		)
	else:
		linhas = frappe.get_list(
			ASSUNTO_DO_PROCESSO,
			parent_doctype=PROCESSO,
			fields=["assunto", "count(distinct parent) as total"],
			filters=filtros,
			group_by="assunto",
			order_by="total desc, assunto asc",
			limit_page_length=limite,
		)
	return [(linha.assunto, linha.total) for linha in linhas]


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
	linhas = frappe.get_list(
		PARECER,
		filters=filtros,
		fields=["docstatus", agregado("count", "name", "total")],
		group_by="docstatus",
	)
	por_status = {linha.docstatus: linha.total for linha in linhas}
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
