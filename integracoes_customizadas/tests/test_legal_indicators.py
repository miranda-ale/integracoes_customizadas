import json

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
		self.addCleanup(frappe.db.rollback)
		self._vincular_assuntos(
			(("P1", "B"), ("P1", "B"), ("P2", "B"), ("P1", "A"), ("P3", "C"), ("P4", "C"))
		)
		self.assertEqual(self._contar(5), [("ASSUNTO-B", 2), ("ASSUNTO-C", 2), ("ASSUNTO-A", 1)])
		self.assertEqual(self._contar(1), [("ASSUNTO-B", 2)])

	def test_contar_assuntos_so_conta_os_processos_que_o_usuario_le(self):
		self.addCleanup(frappe.db.rollback)
		self.addCleanup(frappe.set_user, "Administrator")
		self._vincular_assuntos((("P1", "A"), ("P2", "A"), ("P3", "B")), {"P2": "Outra", "P3": "Outra"})
		usuario = frappe.get_doc(
			{
				"doctype": "User",
				"email": "assuntos@example.com",
				"first_name": "Assuntos",
				"send_welcome_email": 0,
				"roles": [{"role": "Integ Legal User"}],
			}
		).insert(ignore_permissions=True)
		frappe.get_doc(
			{
				"doctype": "User Permission",
				"user": usuario.name,
				"allow": "Company",
				"for_value": frappe.db.get_value("Company", {}, "name"),
				"apply_to_all_doctypes": 1,
			}
		).insert(ignore_permissions=True)
		self.assertEqual(self._contar(5), [("ASSUNTO-A", 2), ("ASSUNTO-B", 1)])
		frappe.set_user(usuario.name)
		self.assertEqual(self._contar(5), [("ASSUNTO-A", 1)])

	def _contar(self, limite):
		filtros = {"parenttype": "Integ Legal Case", "assunto": ["like", "ASSUNTO-%"]}
		return indicators.contar_assuntos(filtros, limite)

	def _vincular_assuntos(self, vinculos, empresas=None):
		"""Direto nas tabelas: `(processo, assunto)`; `empresas` troca a empresa de um processo."""
		empresa = frappe.db.get_value("Company", {}, "name")
		for processo in sorted({processo for processo, _assunto in vinculos}):
			self._inserir("Integ Legal Case", name=processo, empresa=(empresas or {}).get(processo, empresa))
		for i, (processo, assunto) in enumerate(vinculos):
			self._inserir(
				"Integ Legal Case Subject Item",
				name=f"VINCULO-{i}",
				parent=processo,
				parenttype="Integ Legal Case",
				parentfield="assuntos",
				assunto=f"ASSUNTO-{assunto}",
				idx=i + 1,
			)

	def _inserir(self, doctype, **campos):
		doc = frappe.new_doc(doctype)
		doc.update(campos)
		doc.set_user_and_timestamp()
		doc.db_insert()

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
			self._inserir(
				"Integ Legal Case", name=f"PROC-TESTE-{i}", status_processo=status, valor_causa=valor
			)
		depois = indicators.get_dashboard()
		self.assertEqual(depois["encerrados"] - antes["encerrados"], 1)
		self.assertEqual(depois["andamento"] - antes["andamento"], 2)
		self.assertAlmostEqual(depois["valor_andamento"] - antes["valor_andamento"], 130.5)

	def test_legal_case_permissions_come_from_the_json(self):
		self.assertFalse(frappe.db.exists("Custom DocPerm", {"parent": "Integ Legal Case"}))
		self.assertFalse(frappe.db.exists("DocPerm", {"parent": "Integ Legal Case", "role": "HR User"}))
