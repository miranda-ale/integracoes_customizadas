"""Vínculo posterior de processos judiciais a colaboradores cadastrados."""

import frappe
from busca_cnpj.cnpj import validate_cpf
from frappe import _

# Employee CPF columns the lookup may use; each query is built from the constant column name, never from input.
_CPF_QUERIES = {
	"custom_cpf": """select name from `tabEmployee`
		where replace(replace(replace(`custom_cpf`, '.', ''), '-', ''), ' ', '') = %s
		limit 2""",
}


def _campo_cpf_employee() -> str | None:
	"""Campo de CPF do Employee (criado pelo app rh_brasil)."""
	return "custom_cpf" if frappe.get_meta("Employee").has_field("custom_cpf") else None


def _employee_por_cpf(cpf: str, campo: str) -> str | None:
	query = _CPF_QUERIES.get(campo)
	if query is None:
		raise ValueError(f"Unsupported Employee CPF column: {campo!r}")
	digitos = "".join(c for c in cpf if c.isdigit())
	if not validate_cpf(digitos):
		return None
	encontrados = frappe.db.sql(query, digitos)
	# Mais de um resultado é ambíguo (ex.: recontratação); não vincula automaticamente.
	return encontrados[0][0] if len(encontrados) == 1 else None


@frappe.whitelist()
def vincular_colaborador(processo: str) -> dict:
	"""Procura o Employee pelo CPF da parte e vincula ao processo."""
	doc = frappe.get_doc("Processo Judicial", processo)
	doc.check_permission("write")
	if doc.parte:
		return {"vinculado": False, "motivo": _("O processo já possui parte vinculada.")}
	campo = _campo_cpf_employee()
	if not (doc.cpf_parte and campo):
		return {"vinculado": False, "motivo": _("Informe o CPF da parte para buscar o colaborador.")}
	employee = _employee_por_cpf(doc.cpf_parte, campo)
	if not employee:
		return {"vinculado": False, "motivo": _("Nenhum colaborador único encontrado para o CPF.")}
	# A tabela é a fonte da parte; o save espelha a principal nos campos de topo.
	principal = next((linha for linha in doc.partes if linha.principal), None)
	for destino in (doc, principal) if principal else (doc,):
		destino.tipo_parte = "Employee"
		destino.parte = employee
	doc.save()
	return {"vinculado": True, "employee": employee}


@frappe.whitelist()
def vincular_em_lote() -> dict:
	"""Reconcilia todos os processos sem vínculo cujo CPF corresponda a um único Employee."""
	frappe.only_for(("Integ Legal User", "System Manager"))
	pendentes = frappe.get_all(
		"Processo Judicial",
		filters={"parte_vinculada": 0, "cpf_parte": ["is", "set"], "tipo_parte": ["in", ["Employee", ""]]},
		pluck="name",
	)
	vinculados = sum(1 for nome in pendentes if vincular_colaborador(nome)["vinculado"])
	return {"analisados": len(pendentes), "vinculados": vinculados}
