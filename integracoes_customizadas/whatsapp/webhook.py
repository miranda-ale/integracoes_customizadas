"""Ponto de extensão para webhooks de status da Evolution API (preparado, NÃO implementado).

Outros apps registram handlers no hook `evolution_webhook_handlers` (caminhos pontilhados). Cada handler
recebe um evento já normalizado:

	{"message_id": str, "status": "enviado"|"entregue"|"lido"|"falhou", "ocorrido_em": datetime, "bruto": dict}
"""

import hmac

import frappe
from frappe.utils.password import get_decrypted_password

STATUS_VALIDOS = ("enviado", "entregue", "lido", "falhou")


def despachar_evento(evento: dict) -> int:
	"""Chama cada handler registrado; falha de um não impede os demais. Devolve quantos rodaram sem erro."""
	if (
		not isinstance(evento, dict)
		or evento.get("status") not in STATUS_VALIDOS
		or not evento.get("message_id")
	):
		raise ValueError("Evento de webhook fora do contrato normalizado.")
	executados = 0
	for caminho in frappe.get_hooks("evolution_webhook_handlers"):
		try:
			frappe.get_attr(caminho)(evento)
			executados += 1
		except Exception:
			frappe.log_error(title=f"Webhook Evolution: handler {caminho} falhou")
	return executados


# Shared-secret header checked before anything else. The header the Evolution API sends for webhook auth is
# [VERIFICAR] with the provider: configure the instance webhook to send this custom header with the secret.
SECRET_HEADER = "X-Webhook-Secret"
SETTINGS_DOCTYPE = "Configuracoes WhatsApp"


def _is_authenticated() -> bool:
	"""True only when a secret is configured and the request header matches it (constant-time compare)."""
	configured = get_decrypted_password(
		SETTINGS_DOCTYPE, SETTINGS_DOCTYPE, "webhook_segredo", raise_exception=False
	)
	received = frappe.get_request_header(SECRET_HEADER)
	if not configured or not received:
		return False
	return hmac.compare_digest(str(received).encode(), str(configured).encode())


def _handle_enabled_request() -> dict:
	"""Post-auth path of an enabled webhook. Event mapping, idempotency and queueing are not implemented yet."""
	frappe.local.response["http_status_code"] = 501
	return {"erro": "Webhook ainda não implementado."}


# Guest endpoint by design: the Evolution API calls it without a Frappe session. It authenticates every request
# with the shared secret (`webhook_segredo`, header `X-Webhook-Secret`) before reading settings or payload.
@frappe.whitelist(allow_guest=True, methods=["POST"])  # nosemgrep: guest-whitelisted-method
def webhook_evolution():
	"""Recebe eventos da Evolution API.

	Sem segredo configurado, sem cabeçalho ou com chave errada: 401 sem processar nada e sem corpo.
	Autenticado e desligado: 501. Autenticado e ligado: `_handle_enabled_request` (hoje 501).

	TODO(webhooks):
	- mapear os eventos da v2 [VERIFICAR] (ex.: MESSAGES_UPDATE, SEND_MESSAGE, CONNECTION_UPDATE) para o
	  evento normalizado e chamar `despachar_evento`;
	- idempotência por (message_id, status);
	- responder rápido e processar em fila (`frappe.enqueue`).
	"""
	if not _is_authenticated():
		frappe.local.response["http_status_code"] = 401
		return None
	if not frappe.db.get_single_value(SETTINGS_DOCTYPE, "webhook_habilitado"):
		frappe.local.response["http_status_code"] = 501
		return {"erro": "Webhook desabilitado."}
	return _handle_enabled_request()
