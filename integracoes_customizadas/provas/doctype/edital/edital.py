# Copyright (c) 2026, StillPulse Tecnologia LTDA and contributors
# For license information, please see license.txt

"""Deprecated module path of `Integ Notice` (Phase 2 wave 1 of this app, ADR-007).

The DocType was `Edital`. This folder has no JSON, so the model sync ignores it; the module only keeps the old dotted
paths of the whitelisted endpoints working (the same function objects, so the same whitelist, argument types and
permission checks) for browsers that still run cached form scripts. Remove after grepping every repository of the set
and `pulse_mobile`.
"""

from integracoes_customizadas.provas.doctype.integ_notice.integ_notice import (
	IntegNotice as Edital,
)
from integracoes_customizadas.provas.doctype.integ_notice.integ_notice import (
	avancar_candidatos,
	gerar_blog,
	get_candidatos_por_etapa,
	importar_candidatos,
)

__all__ = ["Edital", "avancar_candidatos", "gerar_blog", "get_candidatos_por_etapa", "importar_candidatos"]
