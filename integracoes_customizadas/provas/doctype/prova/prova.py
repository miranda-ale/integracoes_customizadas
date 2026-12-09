# Copyright (c) 2026, StillPulse Tecnologia LTDA and contributors
# For license information, please see license.txt

"""Deprecated module path of `Integ Exam` (Phase 2 wave 1 of this app, ADR-007).

The DocType was `Prova`. This folder has no JSON, so the model sync ignores it; the module only keeps the old dotted
paths of the whitelisted endpoints working (the same function objects, so the same whitelist, argument types and
permission checks) for browsers that still run cached form scripts. Remove after grepping every repository of the set
and `pulse_mobile`.
"""

from integracoes_customizadas.provas.doctype.integ_exam.integ_exam import IntegExam as Prova
from integracoes_customizadas.provas.doctype.integ_exam.integ_exam import (
	gerar_questoes_automaticas,
	get_questoes_disponiveis,
)

__all__ = ["Prova", "gerar_questoes_automaticas", "get_questoes_disponiveis"]
