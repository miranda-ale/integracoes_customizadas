# Copyright (c) 2026, BHCL and contributors
# For license information, please see license.txt
from unittest.mock import call, patch

import frappe
from frappe.tests.utils import FrappeTestCase

from integracoes_customizadas.compras import situacao_cotacao as sc
from integracoes_customizadas.patches import normalizar_situacao_cotacao_fornecedor as patch_situacao

MODULO = "integracoes_customizadas.compras.situacao_cotacao."


class TestSituacaoCotacao(FrappeTestCase):
	def test_pedido_volta_ao_valor_original(self):
		doc = frappe._dict(
			suppliers=[
				frappe._dict(quote_status=valor)
				for valor in ("Pendente", "Recebido", "Pending", "Received", None)
			]
		)
		sc.normalizar_pedido(doc)
		self.assertEqual(
			[s.quote_status for s in doc.suppliers], ["Pending", "Received", "Pending", "Received", None]
		)

	def test_pedido_sem_fornecedores(self):
		sc.normalizar_pedido(frappe._dict())

	def test_cotacao_normaliza_so_as_linhas_traduzidas_do_fornecedor(self):
		doc = frappe._dict(
			supplier="Fornecedor A",
			items=[
				frappe._dict(request_for_quotation="RFQ-1"),
				frappe._dict(request_for_quotation="RFQ-1"),
				frappe._dict(request_for_quotation=None),
			],
		)
		linhas = [frappe._dict(name="L1", quote_status="Recebido")]
		with (
			patch(MODULO + "frappe.get_all", return_value=linhas) as get_all,
			patch(MODULO + "frappe.db.set_value") as set_value,
		):
			sc.normalizar_apos_cotacao(doc)
		filtros = get_all.call_args.kwargs["filters"]
		self.assertEqual((filtros["parent"], filtros["supplier"]), (["in", ["RFQ-1"]], "Fornecedor A"))
		self.assertNotIn("Pending", filtros["quote_status"][1])
		set_value.assert_called_once_with(sc.TABELA, "L1", "quote_status", "Received")

	def test_cotacao_sem_pedido_nao_consulta(self):
		with patch(MODULO + "frappe.get_all") as get_all:
			sc.normalizar_apos_cotacao(frappe._dict(supplier="A", items=[frappe._dict()]))
		get_all.assert_not_called()

	def test_eventos_registrados(self):
		for doctype, evento, handler in (
			("Supplier Quotation", "on_submit", "normalizar_apos_cotacao"),
			("Supplier Quotation", "on_cancel", "normalizar_apos_cotacao"),
			("Request for Quotation", "before_validate", "normalizar_pedido"),
			("Request for Quotation", "before_update_after_submit", "normalizar_pedido"),
		):
			with self.subTest(doctype=doctype, evento=evento):
				self.assertIn(MODULO + handler, frappe.get_doc_hooks()[doctype][evento])

	def test_patch_corrige_existentes_sem_mudar_a_data(self):
		with patch.object(patch_situacao.frappe.db, "set_value") as set_value:
			patch_situacao.execute()
		self.assertEqual(
			set_value.call_args_list,
			[
				call(sc.TABELA, {"quote_status": t}, "quote_status", o, update_modified=False)
				for t, o in (("Pendente", "Pending"), ("Recebido", "Received"))
			],
		)
