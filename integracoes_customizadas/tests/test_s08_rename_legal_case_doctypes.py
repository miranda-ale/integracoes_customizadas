# Copyright (c) 2026, StillPulse Tecnologia LTDA and contributors
# For license information, please see license.txt

"""Phase 2 wave 4 of the DocTypes (ADR-010): the legal case, its subject and movement child tables and the legal subject
catalogue carry the `Integ` prefix, the old names are gone, the patch is a no-op on re-run, every child row of the case
carries the new `parenttype` (rows of other parents are kept) and the legacy patches that read the old names are
required to be recorded before the rename."""

import frappe
from frappe.tests.utils import FrappeTestCase

from integracoes_customizadas.patches import s08_rename_legal_case_doctypes as patch

PARENT = "Integ Legal Case"
TABLES = {
	"assuntos": "Integ Legal Case Subject Item",
	"movimentos": "Integ Legal Case Movement Item",
	"partes": "Integ Legal Case Party Item",
	"advogados": "Integ Legal Case Lawyer Item",
	"pedidos": "Integ Legal Case Claim Item",
	"audiencias": "Integ Legal Case Hearing Item",
	"depositos": "Integ Legal Case Deposit Item",
	"acordos": "Integ Legal Case Agreement Item",
	"custas": "Integ Legal Case Court Cost Item",
}


class TestRenameLegalCaseDocTypes(FrappeTestCase):
	def test_map_is_the_approved_one(self):
		self.assertEqual(
			dict(patch.RENAMES),
			{
				"Processo Judicial": PARENT,
				"Processo Judicial Assunto": "Integ Legal Case Subject Item",
				"Processo Judicial Movimento": "Integ Legal Case Movement Item",
				"Assunto Judicial": "Integ Legal Subject",
			},
		)
		self.assertEqual(set(patch.CHILD_TABLES), set(TABLES.values()))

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

	def test_leftover_table_under_the_new_name_stops_the_patch(self):
		original = patch._exists_exactly
		try:
			for old, new in patch.RENAMES:
				patch._exists_exactly = lambda name, old=old: name == old
				with self.assertRaises(frappe.ValidationError):
					patch._check_not_both(old, new)  # the new table exists on a migrated site
		finally:
			patch._exists_exactly = original

	def test_exact_check_is_accent_and_case_sensitive(self):
		self.assertTrue(patch._exists_exactly(PARENT))
		self.assertFalse(patch._exists_exactly(PARENT.lower()))
		self.assertFalse(patch._exists_exactly("Integ Legal Subjéct"))

	def test_missing_legacy_patch_stops_the_patch_only_while_the_old_parent_exists(self):
		original_exists, original_patches = patch._exists_exactly, patch.LEGACY_PATCHES
		recorded = tuple(
			frappe.get_all("Patch Log", filters={"patch": ["in", original_patches]}, pluck="patch")
		)
		missing = "integracoes_customizadas.patches.s08_test_never_recorded"
		try:
			patch.LEGACY_PATCHES = (*recorded, missing)
			# Migrated site: the old parent is gone, nothing to check.
			patch._exists_exactly = lambda name: False
			patch._check_legacy_patches_recorded()
			# Old parent present and a legacy patch not recorded: stop before any rename.
			patch._exists_exactly = lambda name: name == "Processo Judicial"
			with self.assertRaises(frappe.ValidationError):
				patch._check_legacy_patches_recorded()
			# All recorded: no stop.
			patch.LEGACY_PATCHES = recorded
			patch._check_legacy_patches_recorded()
		finally:
			patch._exists_exactly, patch.LEGACY_PATCHES = original_exists, original_patches

	def test_parent_points_to_the_nine_child_tables(self):
		meta = frappe.get_meta(PARENT)
		self.assertEqual(meta.get_field("processo_relacionado").options, PARENT)
		for fieldname, child in TABLES.items():
			self.assertEqual(meta.get_field(fieldname).options, child, fieldname)
			self.assertTrue(frappe.get_meta(child).istable, child)
		self.assertEqual(
			frappe.get_meta("Integ Legal Case Subject Item").get_field("assunto").options,
			"Integ Legal Subject",
		)
		self.assertEqual(set(TABLES.values()), set(patch._child_tables(PARENT)))

	def test_child_rows_move_to_the_new_parenttype_and_other_parents_are_kept(self):
		child = "Integ Legal Case Movement Item"
		rows = {"s08-old": "Processo Judicial", "s08-lower": "processo judicial", "s08-other": "Outro Pai"}
		table = frappe.qb.DocType(child)
		self.addCleanup(lambda: frappe.qb.from_(table).delete().where(table.name.isin(list(rows))).run())
		for name, parenttype in rows.items():
			frappe.qb.into(table).columns("name", "parent", "parenttype", "parentfield", "idx").insert(
				name, "s08-case", parenttype, "movimentos", 1
			).run()
		for _run in range(2):  # the second run changes nothing
			patch._move_child_parenttype("Processo Judicial", PARENT)
			self.assertEqual(frappe.db.get_value(child, "s08-old", "parenttype"), PARENT)
			self.assertEqual(frappe.db.get_value(child, "s08-lower", "parenttype"), "processo judicial")
			self.assertEqual(frappe.db.get_value(child, "s08-other", "parenttype"), "Outro Pai")

	def test_no_child_row_of_the_case_keeps_the_old_parenttype(self):
		for child in TABLES.values():
			table = frappe.qb.DocType(child)
			parenttypes = frappe.qb.from_(table).select(table.parenttype).distinct().run(pluck=True)
			self.assertNotIn("Processo Judicial", parenttypes, child)  # compared in Python: exact name only

	def test_code_and_workspace_cite_the_new_names(self):
		for link_to in (PARENT, "Integ Legal Subject"):
			self.assertTrue(
				frappe.db.exists("Workspace Link", {"parent": "Integ Legal", "link_to": link_to}), link_to
			)
		for link_to in ("Processo Judicial", "Assunto Judicial"):
			self.assertFalse(
				frappe.db.exists("Workspace Link", {"parent": "Integ Legal", "link_to": link_to}), link_to
			)
		for report in frappe.get_all(
			"Report", filters={"module": "Juridico"}, fields=["name", "ref_doctype"]
		):
			self.assertNotIn(report.ref_doctype, dict(patch.RENAMES), report.name)

	def test_json_values_are_replaced_only_on_exact_match_and_never_in_labels(self):
		changed, data = patch._replace_values(
			[
				{"type": "shortcut", "data": {"shortcut_name": "Processo Judicial"}},
				["Processo Judicial", "status_processo", "=", "Em andamento"],
				["Processo Judicial Assunto", "assunto", "=", "6177"],
				"Processo Judicial antigo",
			],
			dict(patch.RENAMES),
		)
		self.assertTrue(changed)
		self.assertEqual(
			data,
			[
				{"type": "shortcut", "data": {"shortcut_name": "Processo Judicial"}},
				[PARENT, "status_processo", "=", "Em andamento"],
				["Integ Legal Case Subject Item", "assunto", "=", "6177"],
				"Processo Judicial antigo",
			],
		)
