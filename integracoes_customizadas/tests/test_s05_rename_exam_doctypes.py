# Copyright (c) 2026, StillPulse Tecnologia LTDA and contributors
# For license information, please see license.txt

"""Phase 2 wave 1 of the DocTypes (ADR-007): the `Integ` Provas DocTypes exist, the old names are gone, the patch is a
no-op on re-run, child rows follow the new parenttype, the submittable exam keeps cancel/amend, and the old whitelisted
paths still work."""

import frappe
from frappe.tests.utils import FrappeTestCase

from integracoes_customizadas.patches import s05_rename_exam_doctypes as patch
from integracoes_customizadas.workspace_links import WORKSPACES

EXAM = "Integ Exam"
NOTICE = "Integ Notice"


class TestRenameExamDoctypes(FrappeTestCase):
	def test_map_is_the_approved_one(self):
		self.assertEqual(
			dict(patch.RENAMES),
			{
				"Edital": "Integ Notice",
				"Edital Candidato Item": "Integ Notice Candidate Item",
				"Edital Etapa Item": "Integ Notice Stage Item",
				"Prova": "Integ Exam",
				"Prova Questao Item": "Integ Exam Question Item",
				"Questao": "Integ Question",
				"Alternativa Questao": "Integ Question Option Item",
				"Questao Designation Item": "Integ Question Position Item",
				"Disciplina": "Integ Discipline",
				"Disciplina Designation Item": "Integ Discipline Position Item",
			},
		)

	def test_new_doctypes_exist_and_old_ones_do_not(self):
		for old, new in patch.RENAMES:
			self.assertTrue(patch._exists_exactly(new), new)
			self.assertFalse(patch._exists_exactly(old), old)
			self.assertTrue(frappe.db.table_exists(new), new)
			self.assertFalse(frappe.db.table_exists(old), old)

	def test_rerun_is_a_no_op(self):
		patch.execute()
		for old, new in patch.RENAMES:
			self.assertTrue(patch._exists_exactly(new), new)
			self.assertFalse(patch._exists_exactly(old), old)
			self.assertFalse(frappe.db.sql("select 1 from `__UserSettings` where `doctype` = %s", old))

	def test_both_names_present_stops_the_patch(self):
		old, new = patch.RENAMES[0]
		original = patch._exists_exactly
		patch._exists_exactly = lambda name: True
		try:
			with self.assertRaises(frappe.ValidationError):
				patch._rename_doctype(old, new)
		finally:
			patch._exists_exactly = original

	def test_exact_check_is_accent_and_case_sensitive(self):
		self.assertTrue(patch._exists_exactly(EXAM))
		self.assertFalse(patch._exists_exactly(EXAM.lower()))
		self.assertFalse(patch._exists_exactly("Integ Exãm"))

	def test_link_and_table_options_point_to_new_names(self):
		expected = {
			(NOTICE, "etapas"): "Integ Notice Stage Item",
			(NOTICE, "candidatos"): "Integ Notice Candidate Item",
			(EXAM, "edital"): NOTICE,
			(EXAM, "amended_from"): EXAM,
			(EXAM, "questoes"): "Integ Exam Question Item",
			("Integ Exam Question Item", "questao"): "Integ Question",
			("Integ Exam Question Item", "disciplina"): "Integ Discipline",
			("Integ Question", "disciplina"): "Integ Discipline",
			("Integ Question", "designations"): "Integ Question Position Item",
			("Integ Question", "alternativas"): "Integ Question Option Item",
			("Integ Discipline", "designations"): "Integ Discipline Position Item",
		}
		for (doctype, fieldname), options in expected.items():
			self.assertEqual(
				frappe.get_meta(doctype).get_field(fieldname).options, options, (doctype, fieldname)
			)

	def test_edital_custom_fields_link_to_the_new_notice(self):
		for dt in ("Job Applicant", "Interview"):
			if not frappe.db.exists("DocType", dt):
				continue
			self.assertEqual(
				frappe.db.get_value("Custom Field", {"dt": dt, "fieldname": "edital"}, "options"), NOTICE, dt
			)

	def test_only_the_exam_is_submittable_and_none_is_single(self):
		for _old, new in patch.RENAMES:
			meta = frappe.get_meta(new)
			self.assertEqual(bool(meta.is_submittable), new == EXAM, new)
			self.assertFalse(meta.issingle, new)

	def test_json_values_are_replaced_only_on_exact_match_and_never_in_labels(self):
		mapping = dict(patch.RENAMES)
		changed, data = patch._replace_values(
			[
				{"link_to": "Prova", "label": "Prova"},
				{"type": "card", "data": {"card_name": "Provas"}},
				["Prova", "status", "=", "Rascunho"],
				"Prova Completa",
			],
			mapping,
		)
		self.assertTrue(changed)
		self.assertEqual(
			data,
			[
				{"link_to": EXAM, "label": "Prova"},
				{"type": "card", "data": {"card_name": "Provas"}},
				[EXAM, "status", "=", "Rascunho"],
				"Prova Completa",
			],
		)

	def test_child_rows_follow_the_new_parenttype(self):
		child = frappe.qb.DocType("Integ Exam Question Item")
		frappe.get_doc(
			{
				"doctype": "Integ Exam Question Item",
				"name": "s05-test-child",
				"parent": "s05-test-parent",
				"parenttype": "Prova",
				"parentfield": "questoes",
				"ordem": 1,
				"idx": 1,
			}
		).db_insert()
		patch._move_child_parenttype("Prova", EXAM)
		rows = (
			frappe.qb.from_(child)
			.select(child.parenttype)
			.where(child.name == "s05-test-child")
			.run(pluck=True)
		)
		self.assertEqual(rows, [EXAM])

	def test_exam_submits_cancels_and_amends_under_the_new_name(self):
		discipline = frappe.get_doc(
			{"doctype": "Integ Discipline", "nome": "s05 Discipline", "aplicavel_a_todos": 1}
		).insert(ignore_if_duplicate=True)
		question = frappe.get_doc(
			{
				"doctype": "Integ Question",
				"tipo": "Objetiva",
				"disciplina": discipline.name,
				"dificuldade": "Fácil",
				"enunciado": "<p>s05 question</p>",
				"alternativas": [
					{"letra": "A", "texto": "<p>a</p>", "correta": 1},
					{"letra": "B", "texto": "<p>b</p>", "correta": 0},
				],
			}
		).insert()
		exam = frappe.get_doc(
			{
				"doctype": EXAM,
				"titulo": "s05 exam",
				"edital": "s05-notice",
				"questoes": [{"questao": question.name, "ordem": 1, "peso": 1}],
			}
		)
		exam.flags.ignore_links = True
		exam.insert()
		self.assertTrue(exam.name.startswith("PRV-"))
		exam.submit()
		exam.cancel()
		self.assertEqual(exam.docstatus, 2)

		# as the Desk "Amend" does: no_copy fields (amended_from, identificador) are not copied
		amended = frappe.copy_doc(exam, ignore_no_copy=False)
		self.assertFalse(amended.identificador)
		amended.docstatus = 0
		amended.amended_from = exam.name
		amended.flags.ignore_links = True
		amended.insert()
		self.assertEqual(amended.amended_from, exam.name)
		self.assertEqual(amended.name, f"{exam.name}-1")
		self.assertEqual(amended.questoes[0].parenttype, EXAM)
		self.assertTrue(amended.identificador)
		self.assertNotEqual(amended.identificador, exam.identificador)

	def test_old_whitelisted_paths_are_the_same_functions(self):
		from integracoes_customizadas.provas.doctype.edital import edital as old_notice
		from integracoes_customizadas.provas.doctype.integ_exam import integ_exam
		from integracoes_customizadas.provas.doctype.integ_notice import integ_notice
		from integracoes_customizadas.provas.doctype.prova import prova as old_exam

		for name in ("importar_candidatos", "avancar_candidatos", "gerar_blog", "get_candidatos_por_etapa"):
			self.assertIs(getattr(old_notice, name), getattr(integ_notice, name), name)
			self.assertIn(getattr(integ_notice, name), frappe.whitelisted, name)
		for name in ("get_questoes_disponiveis", "gerar_questoes_automaticas"):
			self.assertIs(getattr(old_exam, name), getattr(integ_exam, name), name)
			self.assertIn(getattr(integ_exam, name), frappe.whitelisted, name)

	def test_exams_workspace_links_the_new_doctypes(self):
		cards = dict(WORKSPACES[0][2])
		self.assertEqual(WORKSPACES[0][0], "Integ Exams")
		self.assertEqual(
			cards["Provas"], ("Integ Exam", "Integ Question", "Integ Discipline", "Integ Notice")
		)
