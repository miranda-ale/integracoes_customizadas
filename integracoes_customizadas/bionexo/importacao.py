"""Support for the Integ Bionexo Import: RFQ/Material Request links, supplier by CNPJ and quick supplier creation."""

import json
import re

import frappe
from frappe import _


def normalizar_cnpj(cnpj: str | None) -> str:
	return re.sub(r"[^0-9A-Z]", "", (cnpj or "").upper())


def fornecedor_por_cnpj(cnpj: str) -> str | None:
	"""Supplier com o CNPJ completo (filial incluída), ignorando a máscara; ativos primeiro."""
	base = normalizar_cnpj(cnpj)
	if not base:
		return None
	encontrado = frappe.db.sql(
		"""select name from `tabSupplier`
		where replace(replace(replace(replace(upper(tax_id), '.', ''), '/', ''), '-', ''), ' ', '') = %s
		order by disabled asc, creation asc limit 1""",
		base,
	)
	return encontrado[0][0] if encontrado else None


def fornecedor_por_nome(nome: str) -> str | None:
	"""Fornecedor ativo de mesmo nome cujo tax_id não é um CNPJ (há cadastros com o nome no tax_id).

	Nunca casa com um fornecedor que tem CNPJ válido: esse seria outra empresa ou outra filial.
	"""
	from integracoes_customizadas.bionexo.import_pdf import chave_nome

	chave = chave_nome(nome)
	if not chave:
		return None
	candidatos = [
		s.name
		for s in frappe.get_all(
			"Supplier", filters={"disabled": 0}, fields=["name", "supplier_name", "tax_id"]
		)
		if len(normalizar_cnpj(s.tax_id)) != 14 and chave in (chave_nome(s.supplier_name), chave_nome(s.name))
	]
	return candidatos[0] if len(candidatos) == 1 else None


def material_requests_da_rfq(request_for_quotation: str) -> list[str]:
	return sorted(
		set(
			frappe.get_all(
				"Request for Quotation Item",
				filters={"parent": request_for_quotation, "material_request": ["is", "set"]},
				pluck="material_request",
			)
		)
	)


def rfqs_da_material_request(material_request: str) -> list[str]:
	"""Submitted Requests for Quotation that reference the Purchase Request."""
	return sorted(
		set(
			frappe.get_all(
				"Request for Quotation Item",
				filters={"material_request": material_request, "docstatus": 1},
				pluck="parent",
			)
		)
	)


def rfq_unavailable_reason(
	request_for_quotation: str, quotation_id: str | None, import_name: str | None
) -> str | None:
	"""Why the RFQ cannot belong to this Bionexo quotation (None if it can).

	An RFQ already marked with another Bionexo ID, or already used by another import of another quotation, belongs to
	another purchasing round: the report that cites it was copied from an earlier quotation in Bionexo.
	"""
	rfq_quotation_id = None
	if frappe.get_meta("Request for Quotation").has_field("custom_id_bionexo"):
		rfq_quotation_id = frappe.db.get_value(
			"Request for Quotation", request_for_quotation, "custom_id_bionexo"
		)
	if rfq_quotation_id and quotation_id and str(rfq_quotation_id) != str(quotation_id):
		return _("vinculado à cotação {0} do Bionexo").format(rfq_quotation_id)
	for other in frappe.get_all(
		"Integ Bionexo Import",
		filters={
			"request_for_quotation": request_for_quotation,
			"docstatus": ["<", 2],
			"name": ["!=", import_name or ""],
		},
		fields=["name", "id_cotacao_bionexo"],
	):
		if other.id_cotacao_bionexo and other.id_cotacao_bionexo != quotation_id:
			return _("já importado em {0} (cotação {1} do Bionexo)").format(
				other.name, other.id_cotacao_bionexo
			)
	return None


def report_items_in_erp(items: list[dict]) -> dict[str, float]:
	"""{item_code: requested quantity} of the report items (ERP code or custom_código_bionexo)."""
	codes = {item["codigo"]: item.get("qtd_solicitada") or 0 for item in items if item.get("codigo")}
	if not codes:
		return {}
	in_erp = {
		code: codes[code]
		for code in frappe.get_all("Item", filters={"name": ["in", list(codes)]}, pluck="name")
	}
	if frappe.get_meta("Item").has_field("custom_código_bionexo"):
		for item in frappe.get_all(
			"Item",
			filters={"custom_código_bionexo": ["in", list(codes)]},
			fields=["name", "custom_código_bionexo"],
		):
			in_erp.setdefault(item.name, codes[item.custom_código_bionexo])
	return in_erp


def coverage(item_doctype: str, parent: str, erp_items: dict[str, float]) -> tuple[int, int]:
	"""(report items present in the document, of those the ones with the same quantity)."""
	lines = frappe.get_all(item_doctype, filters={"parent": parent}, fields=["item_code", "qty"])
	quantities = {}
	for line in lines:
		quantities[line.item_code] = quantities.get(line.item_code, 0) + (line.qty or 0)
	present = [code for code in erp_items if code in quantities]
	same_quantity = sum(1 for code in present if abs(quantities[code] - erp_items[code]) < 1e-6)
	return len(present), same_quantity


@frappe.whitelist()
def vinculos_da_rfq(request_for_quotation: str) -> dict:
	"""Solicitações de Compras e itens de uma RFQ, para o formulário filtrar e preencher os campos."""
	frappe.has_permission("Request for Quotation", "read", request_for_quotation, throw=True)
	return {
		"material_requests": material_requests_da_rfq(request_for_quotation),
		"item_codes": sorted(
			set(
				frappe.get_all(
					"Request for Quotation Item", filters={"parent": request_for_quotation}, pluck="item_code"
				)
			)
		),
	}


@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def rfq_por_material_request(
	doctype: str, txt: str, searchfield: str, start: int, page_len: int, filters: dict | None
):
	"""Link query: RFQs submetidas, só as que referenciam a Solicitação de Compras escolhida (se houver)."""
	condicoes = [["docstatus", "=", 1]]
	if filters and filters.get("material_request"):
		condicoes.append(["Request for Quotation Item", "material_request", "=", filters["material_request"]])
	if txt:
		condicoes.append(["name", "like", f"%{txt}%"])
	return frappe.get_list(
		"Request for Quotation",
		filters=condicoes,
		fields=["name", "transaction_date"],
		distinct=True,
		order_by="`tabRequest for Quotation`.creation desc",
		limit_start=start,
		limit_page_length=page_len,
		as_list=True,
	)


@frappe.whitelist()
def criar_fornecedores(importacao: str, cnpjs: str | list | None = None) -> dict:
	"""Cadastra os fornecedores "Não cadastrado" da importação (ou só os CNPJs indicados).

	Usa a consulta de CNPJ do app busca_cnpj quando instalado; se a consulta falhar, cadastra com o nome e o
	CNPJ do relatório. Devolve {"criados": [...], "erros": [...]}.
	"""
	frappe.has_permission("Supplier", "create", throw=True)
	doc = frappe.get_doc("Integ Bionexo Import", importacao)
	doc.check_permission("write")
	if doc.docstatus != 0:
		frappe.throw(_("A importação já foi concluída."))
	if isinstance(cnpjs, str):
		cnpjs = json.loads(cnpjs) if cnpjs.startswith("[") else [cnpjs]
	alvo = {normalizar_cnpj(c) for c in cnpjs or []}

	criados, erros = [], []
	for linha in doc.fornecedores:
		if linha.supplier or (alvo and normalizar_cnpj(linha.cnpj) not in alvo):
			continue
		try:
			linha.supplier = fornecedor_por_cnpj(linha.cnpj) or _criar_fornecedor(linha)
			criados.append(linha.supplier)
		except Exception as erro:
			frappe.log_error(
				title="Integ Bionexo Import: cadastro de fornecedor", message=frappe.get_traceback()
			)
			erros.append(f"{linha.nome_bionexo} ({linha.cnpj}): {erro}")

	if criados:
		doc.save()
	return {"criados": criados, "erros": erros}


def _criar_fornecedor(linha) -> str:
	dados = None
	if "busca_cnpj" in frappe.get_installed_apps():
		from busca_cnpj.api import lookup_cnpj

		try:
			dados = lookup_cnpj(linha.cnpj)
		except Exception:
			frappe.clear_messages()
			dados = None

	nome = (dados or {}).get("razao_social") or linha.nome_bionexo
	if frappe.db.exists("Supplier", nome):
		nome = f"{nome} - {linha.cnpj}"
	supplier = frappe.get_doc(
		{
			"doctype": "Supplier",
			"supplier_name": nome,
			"supplier_type": "Company",
			"tax_id": (dados or {}).get("cnpj_formatado") or linha.cnpj,
			"supplier_group": frappe.db.get_single_value("Buying Settings", "supplier_group"),
			"country": "Brazil" if frappe.db.exists("Country", "Brazil") else None,
		}
	)
	supplier.insert()

	if dados:
		from busca_cnpj.api import confirm_cnpj_data

		if not dados.get("email"):
			dados["email"] = linha.email
		return confirm_cnpj_data(supplier.name, json.dumps(dados))["supplier"]
	return supplier.name


@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def itens_da_importacao(
	doctype: str, txt: str, searchfield: str, start: int, page_len: int, filters: dict | None
):
	"""Link query dos itens do relatório: itens do Pedido de Cotação (ou, sem ele, da Solicitação de Compras),
	com nome e quantidade solicitada."""
	filters = filters or {}
	if filters.get("request_for_quotation"):
		tabela, pai = "Request for Quotation Item", filters["request_for_quotation"]
	elif filters.get("material_request"):
		tabela, pai = "Material Request Item", filters["material_request"]
	else:
		return []
	condicoes = {"parent": pai}
	linhas = frappe.get_all(
		tabela,
		filters=condicoes,
		fields=["item_code", "item_name", "qty", "uom"],
		order_by="idx asc",
	)
	txt = (txt or "").lower()
	return [
		(l.item_code, f"{l.item_name} | {l.qty:g} {l.uom or ''}".strip())
		for l in linhas
		if not txt or txt in l.item_code.lower() or txt in (l.item_name or "").lower()
	][int(start) : int(start) + int(page_len)]


# Documents that the Integ Bionexo Import references: the import is the record of reading the PDF and must not block
# cancelling or deleting them (before, the PO could not be cancelled because of the submitted import and the import
# could not be cancelled because of the submitted PO).
IMPORT_LINKS = {
	"Purchase Order": ("Integ Bionexo Import Quotation Item", "purchase_order"),
	"Supplier Quotation": ("Integ Bionexo Import Quotation Item", "supplier_quotation"),
	"Request for Quotation": ("Integ Bionexo Import", "request_for_quotation"),
	"Material Request": ("Integ Bionexo Import", "material_request"),
}


def release_cancellation(doc, method=None):
	"""doc_events on_cancel: ignore the Integ Bionexo Import in the link check of the cancellation.

	Runs after the on_cancel of the controller (which may set ignore_linked_doctypes, as the Purchase Order does) and
	before the Frappe check (check_no_back_links_exist).
	"""
	ignored = tuple(doc.get("ignore_linked_doctypes") or ())
	if "Integ Bionexo Import" not in ignored:
		doc.ignore_linked_doctypes = (*ignored, "Integ Bionexo Import")


def unlink_on_delete(doc, method=None):
	"""doc_events on_trash: clear the reference in the import before the link check of the deletion.

	Writes only tables of this app. A submitted import is a formalized record: the removal of the reference is recorded
	in a comment on it (not a silent edit).
	"""
	table, field = IMPORT_LINKS.get(doc.doctype, (None, None))
	if not table:
		return
	parent_field = "parent" if table != "Integ Bionexo Import" else "name"
	imports = sorted(set(frappe.get_all(table, filters={field: doc.name}, pluck=parent_field)))
	if not imports:
		return
	frappe.db.set_value(table, {field: doc.name}, field, None, update_modified=False)
	for import_name in imports:
		frappe.get_doc(
			{
				"doctype": "Comment",
				"comment_type": "Info",
				"reference_doctype": "Integ Bionexo Import",
				"reference_name": import_name,
				"content": _("{0} {1} foi excluído(a); a referência foi removida desta importação.").format(
					_(doc.doctype), doc.name
				),
			}
		).insert(ignore_permissions=True)
