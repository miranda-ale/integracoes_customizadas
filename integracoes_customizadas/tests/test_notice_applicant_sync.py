"""Guard of the Integ Notice save (semgrep frappe-manual-commit fix): no manual commit, missing field only logged."""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

import frappe

from integracoes_customizadas.provas.doctype.integ_notice.integ_notice import IntegNotice


class TestNoticeApplicantSync(unittest.TestCase):
	def test_missing_custom_field_is_logged_without_commit(self):
		edital = SimpleNamespace(
			name="ED-1",
			candidatos=[SimpleNamespace(job_applicant="JA-1"), SimpleNamespace(job_applicant=None)],
		)
		with (
			patch.object(frappe.db, "set_value", side_effect=Exception("Unknown column")) as set_value,
			patch.object(frappe.db, "commit") as commit,
			patch.object(frappe, "log_error") as log_error,
		):
			IntegNotice.sincronizar_edital_candidatos(edital)
		set_value.assert_called_once_with("Job Applicant", "JA-1", "edital", "ED-1", update_modified=False)
		log_error.assert_called_once()
		self.assertEqual(log_error.call_args.kwargs["reference_name"], "JA-1")
		commit.assert_not_called()
