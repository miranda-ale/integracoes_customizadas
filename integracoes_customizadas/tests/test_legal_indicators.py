import json
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from integracoes_customizadas.juridico import indicators, setup


class TestJuridicoIndicadores(FrappeTestCase):
	def test_dashboard_retorna_estrutura(self):
		dados = indicators.get_dashboard()
		for chave in (
			"andamento",
			"encerrados",
			"total",
			"novos",
			"risco_alto",
			"sem_atualizacao",
			"assuntos",
		):
			self.assertIn(chave, dados)
		self.assertEqual(dados["total"], dados["andamento"] + dados["encerrados"])

	def test_contar_assuntos_conta_cada_processo_uma_vez(self):
		linhas = [
			frappe._dict(assunto=assunto, parent=processo)
			for assunto, processo in (
				("B", "P1"),
				("B", "P1"),
				("B", "P2"),
				("A", "P1"),
				("C", "P3"),
				("C", "P4"),
			)
		]
		with patch.object(indicators.frappe, "get_list", return_value=linhas):
			self.assertEqual(indicators.contar_assuntos({}, 5), [("B", 2), ("C", 2), ("A", 1)])
			self.assertEqual(indicators.contar_assuntos({}, 1), [("B", 2)])

	def test_dashboard_exige_leitura(self):
		frappe.set_user("Guest")
		try:
			with self.assertRaises(frappe.PermissionError):
				indicators.get_dashboard()
		finally:
			frappe.set_user("Administrator")

	def test_workspace_tem_painel_e_atalho_de_pareceres(self):
		setup.ensure_indicadores_block()
		setup.ensure_juridico_workspace()
		content = json.loads(frappe.db.get_value("Workspace", setup.WORKSPACE, "content"))
		self.assertEqual(content[0]["id"], setup.INDICADORES_ID)
		if frappe.db.exists("DocType", setup.PARECERES_DOCTYPE):
			self.assertIn(setup.PARECERES_ID, [b.get("id") for b in content])

	def test_ensure_workspace_idempotente(self):
		setup.ensure_juridico_workspace()
		antes = frappe.db.get_value("Workspace", setup.WORKSPACE, "modified")
		setup.ensure_juridico_workspace()
		self.assertEqual(frappe.db.get_value("Workspace", setup.WORKSPACE, "modified"), antes)

	def test_ensure_workspace_grava_o_tipo_que_falta(self):
		if not frappe.get_meta("Workspace").has_field("type"):
			self.skipTest("o campo type do Workspace só existe a partir do Frappe v16")
		setup.ensure_juridico_workspace()
		frappe.db.set_value("Workspace", setup.WORKSPACE, "type", None)
		setup.ensure_juridico_workspace()
		self.assertEqual(frappe.db.get_value("Workspace", setup.WORKSPACE, "type"), "Workspace")

	def test_totais_do_painel_somam_as_linhas_do_banco(self):
		self.addCleanup(frappe.db.rollback)
		antes = indicators.get_dashboard()
		for i, (status, valor) in enumerate(
			(("Encerrado", 50), ("Em andamento", 100), ("Em andamento", 30.5))
		):
			processo = frappe.new_doc("Integ Legal Case")
			processo.update({"name": f"PROC-TESTE-{i}", "status_processo": status, "valor_causa": valor})
			processo.set_user_and_timestamp()
			processo.db_insert()
		depois = indicators.get_dashboard()
		self.assertEqual(depois["encerrados"] - antes["encerrados"], 1)
		self.assertEqual(depois["andamento"] - antes["andamento"], 2)
		self.assertAlmostEqual(depois["valor_andamento"] - antes["valor_andamento"], 130.5)

	def test_legal_case_permissions_come_from_the_json(self):
		self.assertFalse(frappe.db.exists("Custom DocPerm", {"parent": "Integ Legal Case"}))
		self.assertFalse(frappe.db.exists("DocPerm", {"parent": "Integ Legal Case", "role": "HR User"}))
