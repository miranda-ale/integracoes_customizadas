"""Guards of the message template sandbox: escape attempts fail, legitimate templates render as before."""

import frappe
from frappe.tests.utils import FrappeTestCase
from jinja2 import TemplateError
from jinja2.sandbox import SandboxedEnvironment

from integracoes_customizadas.seed.template_variants import VARIANTES
from integracoes_customizadas.whatsapp import modelos, template_sandbox
from integracoes_customizadas.whatsapp.template_sandbox import (
	DocumentView,
	read_only,
	render_message,
	render_notification,
)

# The Modelo WhatsApp environment before the sandbox module (reference for "renders the same").
_PREVIOUS_ENV = SandboxedEnvironment(finalize=lambda v: "" if v is None else v, autoescape=False)

# Committee meeting DocType of pulse_gestor: the Phase 2 wave 3 name first, then the old one.
MEETING_DOCTYPES = ("Gestor Committee Meeting", "Reuniao de Comissao")

ESCAPE_ATTEMPTS = (
	"{{ doc.save() }}",
	"{{ doc.db_set('description', 'x') }}",
	"{{ doc.delete() }}",
	"{{ doc.flags.ignore_permissions }}",
	"{{ doc.meta.name }}",
	"{{ doc._doc.save() }}",
	"{{ doc.__class__.__mro__ }}",
	"{{ ''.__class__.__mro__[1].__subclasses__() }}",
	"{{ cycler.__init__.__globals__.os }}",
	"{{ doc.get_formatted.__globals__ }}",
	"{% include 'templates/includes/footer.html' %}",
	"{{ frappe.get_doc('User', 'Administrator').api_key }}",
	"{{ frappe.get_all('User') }}",
	"{{ frappe.db.sql('select 1') }}",
	"{{ frappe.utils.flt.__globals__ }}",
)


def _todo(**fields):
	return frappe.get_doc(
		{
			"doctype": "ToDo",
			"name": "TD-SANDBOX",
			"description": "Revisar *contrato*",
			"priority": "High",
			"date": "2026-12-01",
			"reference_name": "PJ-0001",
			**fields,
		}
	)


def _model_with_rows():
	return frappe.get_doc(
		{
			"doctype": "Modelo WhatsApp",
			"titulo": "Modelo sandbox",
			"mensagem": "Oi",
			"variantes": [
				{"mensagem": "Um", "ativo": 1, "peso": 1},
				{"mensagem": "Dois", "ativo": 0, "peso": 1},
			],
		}
	)


class TestEscapeAttempts(FrappeTestCase):
	def test_message_escape_attempts_fail_or_render_nothing(self):
		doc = _todo()
		for template in ESCAPE_ATTEMPTS:
			with self.subTest(template=template):
				try:
					output = render_message(template, {"doc": doc})
				except (TemplateError, frappe.ValidationError):
					continue
				self.assertNotIn("Administrator", output)
				self.assertNotIn("<class", output)
				self.assertNotIn("function", output)
		self.assertEqual(doc.description, "Revisar *contrato*")
		self.assertIsNone(doc.flags.get("ignore_permissions"))

	def test_notification_escape_attempts_raise_validation_error(self):
		doc = _todo()
		for template in ESCAPE_ATTEMPTS:
			with self.subTest(template=template):
				with self.assertRaises(frappe.ValidationError):
					render_notification(template, {"doc": doc})

	def test_documents_become_read_only_views(self):
		row = frappe.get_doc({"doctype": "Variante Modelo WhatsApp", "mensagem": "x"})
		context = read_only({"doc": _todo(), "extra": frappe._dict(row=row), "rows": [row]})
		self.assertIsInstance(context["doc"], DocumentView)
		self.assertIsInstance(context["extra"], frappe._dict)
		self.assertIsInstance(context["extra"].row, DocumentView)
		self.assertIsInstance(context["rows"][0], DocumentView)
		with self.assertRaises(AttributeError):
			self.assertIsNone(context["doc"].save)

	def test_template_cannot_change_the_document(self):
		doc = _todo()
		render_message("{% set _ = doc.description.upper() %}{{ doc.get('description') }}", {"doc": doc})
		with self.assertRaises(TemplateError):
			render_message("{{ doc.update({'description': 'x'}) }}", {"doc": doc})
		self.assertEqual(doc.description, "Revisar *contrato*")

	def test_modelo_whatsapp_validation_uses_the_sandbox(self):
		self.assertIs(modelos._ENV, template_sandbox.MESSAGE_ENV)


class TestLegitimateTemplates(FrappeTestCase):
	def _same_as_before(self, template, ctx):
		before = _PREVIOUS_ENV.from_string(template).render(**ctx)
		self.assertEqual(render_message(template, ctx), before)

	def _seed_contexts(self):
		"""Seed title → (document, extra) as the senders build them."""
		contexts = {
			"Tarefa": (_todo(), {}),
			"Boas-vindas": (
				frappe.get_doc(
					{
						"doctype": "Employee",
						"name": "HR-EMP-SANDBOX",
						"employee_name": "Maria _Souza_",
						"designation": "Enfermeira",
						"department": None,
						"company": "BHCL",
						"date_of_joining": "2026-12-01",
					}
				),
				{},
			),
		}
		# pulse_gestor Phase 2 wave 3 renames "Reuniao de Comissao" to "Gestor Committee Meeting": use whichever
		# name the site has.
		meeting_doctype = next(
			(name for name in MEETING_DOCTYPES if frappe.db.exists("DocType", name)),
			None,
		)
		if meeting_doctype:
			meeting = frappe.get_doc(
				{
					"doctype": meeting_doctype,
					"name": "REU-SANDBOX",
					"data_reuniao": "2026-12-03 14:30:00",
					"local_reuniao": "Sala <b>2</b>",
					"pauta": [{"assunto": "Ata *anterior*"}, {"assunto": "Escala"}],
					"participantes": [{"nome": "Ana *Lima*", "telefone": "11999990000"}],
				}
			)
			extra = {"participante": meeting.participantes[0], "comissao": "CIPA"}
			contexts["Convocação de Reunião de Comissão"] = (meeting, extra)
		return contexts

	def test_seed_variants_render_the_same(self):
		contexts = self._seed_contexts()
		rendered = 0
		for title, templates in VARIANTES.items():
			if title not in contexts:
				continue
			doc, extra = contexts[title]
			ctx = modelos.contexto(doc, extra)
			ctx["sorteio"] = lambda *opcoes: opcoes[0] if opcoes else ""  # deterministic for the comparison
			for template in templates:
				with self.subTest(title=title, template=template[:40]):
					self._same_as_before(template, ctx)
					rendered += 1
		self.assertGreaterEqual(rendered, 20)

	def test_child_tables_get_and_get_formatted_render_the_same(self):
		model = _model_with_rows()
		template = (
			"{% for v in doc.variantes %}{{ v.idx }}:{{ v.mensagem }}{% if v.ativo %}+{% endif %};{% endfor %}"
			"|{{ doc.get('titulo') }}|{{ doc['mensagem'] }}|{{ doc.get('inexistente', '-') }}"
			"|{{ doc.get('variantes', {'ativo': 1}) | length }}|{{ doc.get_formatted('ativo') }}|{{ doc.nada }}"
		)
		self._same_as_before(template, {"doc": model})
		self.assertEqual(render_message(template, {"doc": model}), "1:Um+;2:Dois;|Modelo sandbox|Oi|-|1||")

	def test_rendered_modelo_text_is_unchanged(self):
		doc = _todo()
		ctx = modelos.contexto(doc, {})
		template = (
			"*{{ seguro(doc.description) }}* em {{ data(doc.date) }} - {{ doc.reference_name }} {{ doc.x }}"
		)
		self.assertEqual(
			modelos._renderizar_texto(template, ctx),
			_PREVIOUS_ENV.from_string(template).render(**ctx).strip(),
		)

	def test_notification_templates_render_as_frappe_does(self):
		doc = _todo()
		templates = (
			"Tarefa {{ doc.name }} ({{ doc.priority }}): {{ doc.description }}",
			"{{ frappe.format_date(doc.date) }} {{ frappe.bold(doc.reference_name) }}",
			"{{ frappe.utils.get_link_to_form(doc.doctype, doc.name) }}",
			"{{ frappe.utils.get_datetime(doc.date) }} {{ frappe.utils.flt('1.50') }} {{ 3 | flt }}",
			"{{ frappe.format_value(1234.5, {'fieldtype': 'Currency'}, doc) }}",
			"{{ doc.get_formatted('date') }} {{ _('Close') }} {{ ausente }}",
			"{% if doc.priority == 'High' %}Urgente{% endif %} {{ alert.name }}",
			"{{ comments | length if comments else 0 }}",
		)
		alert = frappe._dict(name="Regra")
		for template in templates:
			with self.subTest(template=template):
				context = {"doc": doc, "alert": alert, "comments": None}
				self.assertEqual(
					render_notification(template, context), frappe.render_template(template, context)
				)

	def test_missing_document_field_stays_a_placeholder(self):
		# As in Frappe (DebugUndefined); only the type named inside the placeholder differs.
		output = render_notification("{{ doc.ausente }}", {"doc": _todo()})
		self.assertTrue(output.startswith("{{ no such element:"))
		self.assertTrue(output.endswith("['ausente'] }}"))

	def test_illegal_and_invalid_notification_texts_raise_validation_error(self):
		for template in ("{{ doc.__class__ }}", "{% if %}"):
			with self.assertRaises(frappe.ValidationError):
				render_notification(template, {"doc": _todo()})
		self.assertEqual(render_notification(None, {}), "")
		self.assertEqual(render_message(None, {}), "")
