"""The provas Script Reports send a static SQL string and bind every filter key."""

from unittest.mock import patch

from frappe.tests.utils import FrappeTestCase

from integracoes_customizadas.provas.report.integ_candidates_by_stage import (
	integ_candidates_by_stage as by_stage,
)
from integracoes_customizadas.provas.report.integ_candidates_by_status import (
	integ_candidates_by_status as by_status,
)
from integracoes_customizadas.provas.report.integ_notice_comparison import (
	integ_notice_comparison as notice_comparison,
)

CASES = (
	(by_stage, ("edital", "etapa", "status")),
	(by_status, ("edital", "status")),
	(notice_comparison, ("status", "vaga")),
)


def _run(module, filters):
	with patch("frappe.db.sql", return_value=[]) as sql:
		module.get_data(filters)
	query, values = sql.call_args_list[0].args[:2]
	return query, values


class TestProvasReportsStaticSql(FrappeTestCase):
	def test_query_is_the_same_static_string_for_any_filters(self):
		for module, keys in CASES:
			with self.subTest(report=module.__name__):
				empty_query, _ = _run(module, {})
				full_query, _ = _run(module, {key: f"value-{key}" for key in keys})
				self.assertEqual(empty_query, full_query)
				self.assertNotIn("{", full_query)
				for key in keys:
					self.assertIn(f"%({key})s IS NULL", full_query)

	def test_every_filter_key_is_bound_and_falsy_values_become_none(self):
		for module, keys in CASES:
			with self.subTest(report=module.__name__):
				_, values = _run(module, {})
				self.assertEqual(values, dict.fromkeys(keys))

				_, values = _run(module, dict.fromkeys(keys, ""))
				self.assertEqual(values, dict.fromkeys(keys))

				given = {key: f"value-{key}" for key in keys}
				_, values = _run(module, given)
				self.assertEqual(values, given)
