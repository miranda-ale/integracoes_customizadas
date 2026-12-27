"""Ajustes de permissões que precisam persistir após a sincronização dos DocTypes."""

import json
from pathlib import Path

import frappe

from integracoes_customizadas.juridico.datajud import _descricao_movimento

WORKSPACE = "Integ Legal"
BLOCOS_DIR = Path(__file__).resolve().parent / "custom_blocks"
INDICADORES_BLOCK = "Juridico Indicadores"
INDICADORES_ID = "juridico-indicadores-block"
PARECERES_ID = "juridico-atalho-pareceres"
PARECERES_LABEL = "Pareceres Jurídicos"
PARECERES_DOCTYPE = "CLM Legal Evaluation"
ROLES_WORKSPACE = (
	"Integ Legal User",
	"System Manager",
	"HR Manager",
	"HR User",
	"CLM Administrator",
	"CLM Manager",
	"CLM User",
)


def after_migrate():
	ensure_indicadores_block()
	ensure_juridico_workspace()
	if not frappe.db.exists("DocType", "Integ Legal Case"):
		return
	if frappe.db.has_column("Integ Legal Case", "status_processo"):
		for name in frappe.get_all(
			"Integ Legal Case", filters={"status_processo": ["is", "not set"]}, pluck="name"
		):
			frappe.db.set_value(
				"Integ Legal Case", name, "status_processo", "Em andamento", update_modified=False
			)
	if frappe.db.has_column("Integ Legal Case", "nome_parte"):
		campos = {
			"Employee": "employee_name",
			"Customer": "customer_name",
			"Supplier": "supplier_name",
			"Terceiros": "full_name",
		}
		for row in frappe.get_all(
			"Integ Legal Case",
			filters={"parte": ["is", "set"], "nome_parte": ["is", "not set"]},
			fields=["name", "tipo_parte", "parte"],
		):
			if row.tipo_parte in campos:
				doctype = "Contact" if row.tipo_parte == "Terceiros" else row.tipo_parte
				nome = frappe.db.get_value(doctype, row.parte, campos[row.tipo_parte])
				if nome:
					frappe.db.set_value(
						"Integ Legal Case", row.name, "nome_parte", nome, update_modified=False
					)
	if frappe.db.has_column("Integ Legal Case", "doctype_parte"):
		for row in frappe.get_all("Integ Legal Case", fields=["name", "tipo_parte", "doctype_parte"]):
			doctype = "Contact" if row.tipo_parte == "Terceiros" else row.tipo_parte
			if row.doctype_parte != doctype:
				frappe.db.set_value(
					"Integ Legal Case", row.name, "doctype_parte", doctype, update_modified=False
				)
	if frappe.db.has_column("Integ Legal Case Movement Item", "descricao"):
		for row in frappe.get_all(
			"Integ Legal Case Movement Item",
			fields=["name", "nome", "descricao", "complementos_tabelados"],
		):
			try:
				complementos = json.loads(row.complementos_tabelados or "[]")
			except (TypeError, ValueError):
				complementos = []
			descricao = _descricao_movimento({"nome": row.nome, "complementosTabelados": complementos})
			if row.descricao != descricao:
				frappe.db.set_value(
					"Integ Legal Case Movement Item", row.name, "descricao", descricao, update_modified=False
				)
	frappe.clear_cache(doctype="Integ Legal Case")


def _style_do_bloco() -> str:
	"""Layout local + contraste .ind-alerta (Shadow DOM exige CSS dentro do bloco)."""
	layout = (BLOCOS_DIR / "style.css").read_text(encoding="utf-8")
	alerta = BLOCOS_DIR / "ind_alerta.css"
	ssot = None
	try:
		ssot = Path(frappe.get_app_path("bhcl_theme")) / "public" / "css" / "ind_tiles.css"
	except Exception:
		ssot = None
	extra = ""
	if ssot and ssot.is_file():
		extra = ssot.read_text(encoding="utf-8")
	elif alerta.is_file():
		extra = alerta.read_text(encoding="utf-8")
	return f"{layout.rstrip()}\n\n{extra}" if extra else layout


def ensure_indicadores_block():
	"""Cria/atualiza o Custom HTML Block dos indicadores (HTML/JS/CSS versionados no app)."""
	valores = {
		"html": (BLOCOS_DIR / "legal_indicators.html").read_text(encoding="utf-8"),
		"script": (BLOCOS_DIR / "legal_indicators.js").read_text(encoding="utf-8"),
		"style": _style_do_bloco(),
		"private": 0,
	}
	if frappe.db.exists("Custom HTML Block", INDICADORES_BLOCK):
		doc = frappe.get_doc("Custom HTML Block", INDICADORES_BLOCK)
		if all((doc.get(k) or "") == v for k, v in valores.items()):
			return
		doc.update(valores)
	else:
		doc = frappe.get_doc({"doctype": "Custom HTML Block", "__newname": INDICADORES_BLOCK, **valores})
		doc.flags.name = INDICADORES_BLOCK
	doc.save(ignore_permissions=True)


def ensure_juridico_workspace():
	"""Painel de indicadores no topo, atalho de Pareceres Juridicos (CLM) e restricao por papeis.

	Idempotente: so salva (e limpa cache) quando algo difere do desejado. Os cartoes numericos
	antigos saem do layout, pois o painel os substitui; os documentos Number Card continuam existindo.
	"""
	if not frappe.db.exists("Workspace", WORKSPACE):
		return
	ws = frappe.get_doc("Workspace", WORKSPACE)
	alterado = False
	if ws.meta.has_field("type") and not ws.type:  # obrigatório no Frappe v16; no v15 o campo não existe
		ws.type = "Workspace"
		alterado = True

	try:
		blocos_atuais = json.loads(ws.content or "[]")
	except ValueError:
		blocos_atuais = []
	blocos = [
		b
		for b in blocos_atuais
		if b.get("type") != "number_card" and b.get("id") not in (INDICADORES_ID, PARECERES_ID)
	]
	blocos.insert(
		0,
		{
			"id": INDICADORES_ID,
			"type": "custom_block",
			"data": {"custom_block_name": INDICADORES_BLOCK, "col": 12},
		},
	)

	if frappe.db.exists("DocType", PARECERES_DOCTYPE):
		if not any(r.label == PARECERES_LABEL for r in ws.shortcuts):
			ws.append(
				"shortcuts",
				{
					"label": PARECERES_LABEL,
					"type": "DocType",
					"link_to": PARECERES_DOCTYPE,
					"doc_view": "List",
					"color": "Orange",
				},
			)
			alterado = True
		ultimo_atalho = max(
			(i for i, b in enumerate(blocos) if b.get("type") == "shortcut"), default=len(blocos) - 1
		)
		blocos.insert(
			ultimo_atalho + 1,
			{"id": PARECERES_ID, "type": "shortcut", "data": {"shortcut_name": PARECERES_LABEL, "col": 3}},
		)

	# Compara os blocos, não o texto: o Frappe v16 regrava o JSON com outra codificação.
	if blocos != blocos_atuais:
		ws.content = json.dumps(blocos, ensure_ascii=False)
		alterado = True

	if not any(r.custom_block_name == INDICADORES_BLOCK for r in ws.custom_blocks):
		ws.append("custom_blocks", {"custom_block_name": INDICADORES_BLOCK, "label": INDICADORES_BLOCK})
		alterado = True

	if ws.number_cards:
		ws.set("number_cards", [])
		alterado = True

	desejados = [r for r in ROLES_WORKSPACE if frappe.db.exists("Role", r)]
	if sorted(r.role for r in ws.roles) != sorted(desejados):
		ws.set("roles", [{"role": r} for r in desejados])
		alterado = True

	if alterado:
		ws.flags.ignore_permissions = True
		ws.flags.ignore_links = True
		ws.save()
		frappe.clear_cache()
