"""The provas methods require permission on the exam or the notice."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from integracoes_customizadas.provas import setup as provas_setup
from integracoes_customizadas.provas.doctype.integ_exam import integ_exam
from integracoes_customizadas.provas.doctype.integ_notice import integ_notice
from integracoes_customizadas.provas.report.integ_candidates_by_stage import (
	integ_candidates_by_stage as by_stage,
)

NO_ROLE_USER = "provas-no-role@example.com"
MANAGER_USER = "provas-hr-manager@example.com"
READER_USER = "provas-hr-user@example.com"
RESTRICTED_USER = "provas-hr-manager-one-exam@example.com"
NOTICE = "TEST-PROVAS-PERMISSION"
ALLOWED_EXAM = "TEST-PROVAS-EXAM-ALLOWED"
OTHER_EXAM = "TEST-PROVAS-EXAM-OTHER"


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
		_make_user(READER_USER, "HR User")
		notice = frappe.new_doc("Integ Notice")
		notice.name = NOTICE
		notice.titulo = NOTICE
		notice.db_insert()
		for name in (ALLOWED_EXAM, OTHER_EXAM):
			exam = frappe.new_doc("Integ Exam")
			exam.name = name
			exam.db_insert()
		# An HR Manager limited to one exam.
		_make_user(RESTRICTED_USER, "HR Manager")
		frappe.get_doc(
			{
				"doctype": "User Permission",
				"user": RESTRICTED_USER,
				"allow": "Integ Exam",
				"for_value": ALLOWED_EXAM,
				"apply_to_all_doctypes": 1,
			}
		).insert(ignore_permissions=True)

	def tearDown(self):
		frappe.set_user("Administrator")

	def assert_requires_permission(self, method, *args, **kwargs):
		frappe.set_user(NO_ROLE_USER)
		with self.assertRaises(frappe.PermissionError):
			method(*args, **kwargs)

	def assert_requires_write(self, method, *args, **kwargs):
		for user in (NO_ROLE_USER, READER_USER):
			with self.subTest(user=user):
				frappe.set_user(user)
				with self.assertRaises(frappe.PermissionError):
					method(*args, **kwargs)

	def assert_allowed_with_write(self, document_method, method, *args):
		frappe.set_user(MANAGER_USER)
		with patch.object(integ_notice.IntegNotice, document_method) as called:
			method(*args)
		called.assert_called_once()

	def test_candidate_import_requires_write_permission(self):
		self.assert_requires_write(integ_notice.importar_candidatos, NOTICE)
		self.assert_allowed_with_write(
			"importar_candidatos_da_vaga", integ_notice.importar_candidatos, NOTICE
		)

	def test_candidate_advance_requires_write_permission(self):
		args = (NOTICE, [], None)
		self.assert_requires_write(integ_notice.avancar_candidatos, *args)
		self.assert_allowed_with_write("avancar_candidatos", integ_notice.avancar_candidatos, *args)

	def test_blog_publication_requires_write_permission(self):
		self.assert_requires_write(integ_notice.gerar_blog, NOTICE)
		self.assert_allowed_with_write("gerar_publicacao_blog", integ_notice.gerar_blog, NOTICE)

	def test_available_questions_require_write_permission(self):
		self.assert_requires_write(integ_exam.get_questoes_disponiveis)

	def test_available_questions_require_permission_on_the_exam(self):
		frappe.set_user(RESTRICTED_USER)
		self.assertIsInstance(integ_exam.get_questoes_disponiveis(prova_name=ALLOWED_EXAM), list)
		with self.assertRaises(frappe.PermissionError):
			integ_exam.get_questoes_disponiveis(prova_name=OTHER_EXAM)

	def test_question_generation_requires_write_permission(self):
		self.assert_requires_write(integ_exam.gerar_questoes_automaticas, designation="Any", configuracoes=[])

	def test_reader_lists_candidates_and_filter_options(self):
		frappe.set_user(READER_USER)
		self.assertEqual(integ_notice.get_candidatos_por_etapa(NOTICE), {})
		self.assertIn(NOTICE, [row.name for row in by_stage.get_filter_options()["editais"]])

	def test_custom_field_creation_requires_system_manager(self):
		frappe.set_user(MANAGER_USER)
		# ``frappe.only_for`` lets everything through while the test flag is set.
		with (
			patch.object(provas_setup, "create_edital_custom_fields") as create,
			patch.dict(frappe.local.flags, {"in_test": False}),
			self.assertRaises(frappe.PermissionError),
		):
			provas_setup.criar_custom_fields_edital()
		create.assert_not_called()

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
