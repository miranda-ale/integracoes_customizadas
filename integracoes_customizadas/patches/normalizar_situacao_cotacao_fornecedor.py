import frappe

from integracoes_customizadas.compras.situacao_cotacao import TABELA, TRADUCOES_FIXAS


def execute():
	"""Troca "Pendente"/"Recebido" por "Pending"/"Received" nos fornecedores dos Pedidos de Cotação existentes."""
	for traduzido, original in TRADUCOES_FIXAS.items():
		frappe.db.set_value(
			TABELA, {"quote_status": traduzido}, "quote_status", original, update_modified=False
		)
