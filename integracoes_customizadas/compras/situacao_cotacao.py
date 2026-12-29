# Copyright (c) 2026, BHCL and contributors
# For license information, please see license.txt
"""Situação da cotação (`quote_status`) dos fornecedores do Request for Quotation sempre no valor original.

O ERPNext v15 grava `_("Pending")`/`_("Received")` ao enviar ou cancelar uma Supplier Quotation. Com o usuário em
português, o valor persistido é "Pendente"/"Recebido", fora das opções do Select, e o Pedido de Cotação deixa de
poder ser salvo ou enviado por e-mail. A tradução pertence à tela: aqui o valor volta para o original em inglês.
"""

import frappe
from frappe import _

TRADUCOES_FIXAS = {"Pendente": "Pending", "Recebido": "Received"}
TABELA = "Request for Quotation Supplier"


def originais_por_traducao():
	"""{valor traduzido: valor original}, no idioma da requisição e em português."""
	traducoes = {_("Pending"): "Pending", _("Received"): "Received", **TRADUCOES_FIXAS}
	return {traduzido: original for traduzido, original in traducoes.items() if traduzido != original}


def normalizar_apos_cotacao(doc, method=None):
	"""on_submit / on_cancel da Supplier Quotation: roda depois do ERPNext gravar a situação traduzida."""
	pedidos = {
		item.request_for_quotation for item in doc.get("items") or [] if item.get("request_for_quotation")
	}
	if not pedidos:
		return
	originais = originais_por_traducao()
	for linha in frappe.get_all(
		TABELA,
		filters={
			"parenttype": "Request for Quotation",
			"parent": ["in", list(pedidos)],
			"supplier": doc.supplier,
			"quote_status": ["in", list(originais)],
		},
		fields=["name", "quote_status"],
	):
		frappe.db.set_value(TABELA, linha.name, "quote_status", originais[linha.quote_status])


def normalizar_pedido(doc, method=None):
	"""before_validate / before_update_after_submit do Request for Quotation: cobre valores já traduzidos."""
	originais = originais_por_traducao()
	for linha in doc.get("suppliers") or []:
		linha.quote_status = originais.get(linha.quote_status, linha.quote_status)
