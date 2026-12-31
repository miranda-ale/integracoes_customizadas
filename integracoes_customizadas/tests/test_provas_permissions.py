"""The provas methods require permission on the exam or the notice."""

import frappe
from frappe.tests.utils import FrappeTestCase

from integracoes_customizadas.provas.doctype.integ_exam import integ_exam
from integracoes_customizadas.provas.doctype.integ_notice import integ_notice
from integracoes_customizadas.provas.report.integ_candidates_by_stage import (
	integ_candidates_by_stage as by_stage,
)

NO_ROLE_USER = "provas-no-role@example.com"
MANAGER_USER = "provas-hr-manager@example.com"
NOTICE = "TEST-PROVAS-PERMISSION"


def _make_user(email, *roles):
	if not frappe.db.exists("User", email):
		user = frappe.get_doc(
			{"doctype": "User", "email": email, "first_name": "Provas", "send_welcome_email": 0}
		).insert(ignore_permissions=True)
		user.add_roles(*roles)


class TestProvasPermissions(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		_make_user(NO_ROLE_USER)
		_make_user(MANAGER_USER, "HR Manager")
		notice = frappe.new_doc("Integ Notice")
		notice.name = NOTICE
		notice.titulo = NOTICE
		notice.db_insert()

	def tearDown(self):
		frappe.set_user("Administrator")

	def assert_requires_permission(self, method, *args, **kwargs):
		frappe.set_user(NO_ROLE_USER)
		with self.assertRaises(frappe.PermissionError):
			method(*args, **kwargs)

	def test_available_questions_require_permission(self):
		self.assert_requires_permission(integ_exam.get_questoes_disponiveis)

	def test_question_generation_requires_permission(self):
		self.assert_requires_permission(
			integ_exam.gerar_questoes_automaticas, designation="Any", configuracoes=[]
		)

	def test_candidates_by_stage_require_permission(self):
		self.assert_requires_permission(integ_notice.get_candidatos_por_etapa, NOTICE)

	def test_report_filter_options_require_permission(self):
		self.assert_requires_permission(by_stage.get_filter_options)

	def test_methods_work_with_permission(self):
		frappe.set_user(MANAGER_USER)

		self.assertIsInstance(integ_exam.get_questoes_disponiveis(), list)
		result = integ_exam.gerar_questoes_automaticas(designation="Any", configuracoes=[])
		self.assertEqual(result["total_adicionadas"], 0)
		self.assertEqual(integ_notice.get_candidatos_por_etapa(NOTICE), {})
		self.assertIn(NOTICE, [row.name for row in by_stage.get_filter_options()["editais"]])
