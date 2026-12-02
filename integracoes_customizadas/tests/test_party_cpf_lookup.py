"""Guards of the CPF lookup (semgrep sql-format-injection fix): the query comes from a fixed column allowlist."""

import unittest
from unittest.mock import patch

from integracoes_customizadas.juridico import party

VALID_CPF = "52998224725"


class TestEmployeeCpfLookup(unittest.TestCase):
	def test_query_comes_from_the_allowlisted_column(self):
		with patch.object(party.frappe.db, "sql", return_value=[("EMP-1",)]) as sql:
			self.assertEqual(party._employee_por_cpf("529.982.247-25", "custom_cpf"), "EMP-1")
		query, value = sql.call_args.args
		self.assertIs(query, party._CPF_QUERIES["custom_cpf"])
		self.assertIn("`custom_cpf`", query)
		self.assertEqual(value, VALID_CPF)

	def test_ambiguous_or_invalid_cpf_does_not_link(self):
		with patch.object(party.frappe.db, "sql", return_value=[("EMP-1",), ("EMP-2",)]):
			self.assertIsNone(party._employee_por_cpf(VALID_CPF, "custom_cpf"))
		with patch.object(party.frappe.db, "sql") as sql:
			self.assertIsNone(party._employee_por_cpf("111.111.111-11", "custom_cpf"))
		sql.assert_not_called()

	def test_column_outside_the_allowlist_is_refused(self):
		with patch.object(party.frappe.db, "sql") as sql:
			for column in ("name`) or 1=1 -- ", "custom_rg", ""):
				with self.subTest(column=column), self.assertRaises(ValueError):
					party._employee_por_cpf(VALID_CPF, column)
		sql.assert_not_called()
