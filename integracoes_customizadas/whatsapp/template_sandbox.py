"""Sandboxed Jinja rendering for message templates that users author (owner decision of 2026-12-01).

Modelo WhatsApp texts (message, variants, e-mail subject and body) and the Notification texts this app renders
(e-mail body in the institutional layout, WhatsApp fallback text, extra phone numbers) are written by users in the
Desk. ``frappe.render_template`` would give them ``frappe.get_doc``/``frappe.get_all`` without permission checks,
read-only SQL, every app's Jinja hooks and ``{% include %}`` of app templates. Here they render in a dedicated Jinja
sandbox owned by this app (same design as clm's ADR-011, without importing clm, a weak dependency):

- every ``Document`` in the context (also inside dicts and lists) becomes a read-only ``DocumentView``: fields,
  child tables (as views), ``get`` and ``get_formatted``; no ``save``, ``db_set``, ``delete``, ``flags`` or ``meta``;
- Frappe's blocked attributes plus Jinja's own sandbox rules (no ``_``-prefixed attribute, no unsafe callables);
- no loader: ``{% include %}``/``{% import %}``/``{% extends %}`` find nothing;
- Notification texts get ``_``, Frappe's basic filters and a fixed list of pure formatting helpers under
  ``frappe``/``frappe.utils`` (no data access): what the existing rules use renders the same.

Modelo WhatsApp keeps its own rules: ``None`` prints as empty and an undefined name prints nothing. Notification texts
keep Frappe's: undefined placeholders stay verbatim (``DebugUndefined``) and a text with ``.__`` is refused.
"""

from __future__ import annotations

import copy
from types import SimpleNamespace

import frappe
from frappe import _
from frappe.model import child_table_fields, default_fields
from frappe.model.document import Document
from frappe.utils import (
	add_days,
	add_months,
	cint,
	cstr,
	date_diff,
	escape_html,
	flt,
	fmt_money,
	format_date,
	format_datetime,
	format_time,
	formatdate,
	get_datetime,
	get_link_to_form,
	get_url,
	get_url_to_form,
	getdate,
	global_date_format,
	money_in_words,
	now_datetime,
	nowdate,
	strip_html,
	today,
)
from frappe.utils.safe_exec import UNSAFE_ATTRIBUTES
from jinja2 import DebugUndefined, FunctionLoader, TemplateError, Undefined
from jinja2.sandbox import SandboxedEnvironment

# Same blocked attributes as Frappe's sandbox ("format"/"format_map" stay allowed on strings).
_BLOCKED_ATTRIBUTES = frozenset(UNSAFE_ATTRIBUTES - {"format", "format_map"})
_MISSING = object()


class _MessageSandbox(SandboxedEnvironment):
	def __init__(self, **kwargs):
		# A loader that finds nothing: {% include %}, {% import %} and {% extends %} fail as "template not found".
		super().__init__(loader=FunctionLoader(lambda name: None), **kwargs)

	def is_safe_attribute(self, obj, attr, value):
		if attr in _BLOCKED_ATTRIBUTES:
			return False
		return super().is_safe_attribute(obj, attr, value)


class DocumentView:
	"""Read-only view of a ``Document`` that the server (not the template) put in the render context.

	It reads like the document for what a message needs: ``doc.field``, ``doc["field"]``, child tables as views,
	``doc.get(...)`` and ``doc.get_formatted(...)``. Values are copies, so the template cannot change the document,
	and the document's methods (``save``, ``db_set``, ``delete``...) and internals (``flags``, ``meta``) are absent.
	"""

	__slots__ = ("_doc", "_fields", "_tables")

	def __init__(self, doc: Document):
		self._doc = doc
		self._tables = frozenset(df.fieldname for df in doc.meta.get_table_fields())
		fields = {*default_fields, *(df.fieldname for df in doc.meta.fields), *doc.meta.get_valid_columns()}
		if doc.meta.istable:
			fields.update(child_table_fields)
		self._fields = frozenset(fields)

	def _read(self, key):
		if not isinstance(key, str) or key not in self._fields:
			return _MISSING
		value = getattr(self._doc, key, _MISSING)
		if value is _MISSING:
			return value
		if key in self._tables:
			return [DocumentView(row) for row in value or []]
		return copy.deepcopy(value)

	def __getattr__(self, key):
		if key in DocumentView.__slots__:
			raise AttributeError(key)
		value = self._read(key)
		if value is _MISSING:
			raise AttributeError(key)
		return value

	def __getitem__(self, key):
		value = self._read(key)
		if value is _MISSING:
			raise KeyError(key)
		return value

	def __contains__(self, key):
		return self._read(key) is not _MISSING

	def __bool__(self):
		return True

	def __repr__(self):
		return repr(self._doc)

	def __str__(self):
		return str(self._doc)

	def get(self, key, filters=None, limit=None, default=None):
		"""``Document.get`` on the fields only: ``doc.get("items", {"status": "Open"})`` filters child rows."""
		if filters is not None and not isinstance(filters, dict):
			filters, default = None, filters  # Document.get(key, default), as Frappe reads it
		if filters:
			if key not in self._tables:
				return default
			return [DocumentView(row) for row in self._doc.get(key, filters=filters, limit=limit) or []]
		value = self._read(key)
		if value is _MISSING:
			return default
		if limit and isinstance(value, list):
			value = value[: cint(limit)]
		return value

	def get_formatted(
		self, fieldname, doc=None, currency=None, absolute_value=False, translated=False, format=None
	):
		"""``Document.get_formatted`` of a field of this document."""
		if fieldname not in self._fields or fieldname in self._tables:
			return ""
		return self._doc.get_formatted(
			fieldname,
			doc=doc._doc if isinstance(doc, DocumentView) else None,
			currency=currency if isinstance(currency, str) else None,
			absolute_value=bool(absolute_value),
			translated=bool(translated),
			format=format if isinstance(format, str) else None,
		)


def read_only(value):
	"""``value`` with every ``Document`` (also inside dicts, lists and tuples) replaced by a ``DocumentView``."""
	if isinstance(value, DocumentView):
		return value
	if isinstance(value, Document):
		return DocumentView(value)
	if isinstance(value, dict):
		items = {key: read_only(item) for key, item in value.items()}
		return frappe._dict(items) if isinstance(value, frappe._dict) else items
	if type(value) in (list, tuple):
		return type(value)(read_only(item) for item in value)
	return value


def _unwrapped(function):
	"""A helper that receives the documents behind the views (the helper is server code, not the template)."""

	def wrapper(*args, **kwargs):
		args = [arg._doc if isinstance(arg, DocumentView) else arg for arg in args]
		kwargs = {key: arg._doc if isinstance(arg, DocumentView) else arg for key, arg in kwargs.items()}
		return function(*args, **kwargs)

	wrapper.__name__ = getattr(function, "__name__", "helper")
	return wrapper


def _message_environment() -> SandboxedEnvironment:
	# `None` prints as empty (Frappe's Jinja would print "None") and nothing is HTML-escaped.
	return _MessageSandbox(finalize=lambda v: "" if v is None else v, autoescape=False, undefined=Undefined)


def _notification_environment() -> SandboxedEnvironment:
	env = _MessageSandbox(undefined=DebugUndefined, autoescape=False)
	# Filters Frappe adds in frappe.utils.jinja.set_filters; Jinja hooks of the apps are not loaded.
	env.filters.update({"json": frappe.as_json, "len": len, "int": cint, "str": cstr, "flt": flt})
	format_value = _unwrapped(frappe.format_value)
	env.globals.update(
		{
			"_": _,
			"frappe": SimpleNamespace(
				bold=frappe.bold,
				format=format_value,
				format_value=format_value,
				format_date=global_date_format,
				get_url=get_url,
				utils=SimpleNamespace(
					add_days=add_days,
					add_months=add_months,
					cint=cint,
					cstr=cstr,
					date_diff=date_diff,
					escape_html=escape_html,
					flt=flt,
					fmt_money=fmt_money,
					format_date=format_date,
					format_datetime=format_datetime,
					format_time=format_time,
					formatdate=formatdate,
					get_datetime=get_datetime,
					get_link_to_form=get_link_to_form,
					get_url=get_url,
					get_url_to_form=get_url_to_form,
					getdate=getdate,
					global_date_format=global_date_format,
					money_in_words=money_in_words,
					now_datetime=now_datetime,
					nowdate=nowdate,
					strip_html=strip_html,
					today=today,
				),
			),
		}
	)
	return env


# Environments hold no per-render state; the message one also compiles the texts validated in Modelo WhatsApp.
MESSAGE_ENV = _message_environment()
NOTIFICATION_ENV = _notification_environment()


def render_message(text: str | None, context: dict) -> str:
	"""Render a Modelo WhatsApp text. Errors (syntax, sandbox) propagate as Jinja exceptions."""
	if not text:
		return ""
	return MESSAGE_ENV.from_string(text).render(read_only(context))


def render_notification(text: str | None, context: dict) -> str:
	"""Render a Notification text with Frappe's rules (``frappe.render_template``) inside the sandbox.

	A text with ``.__`` and any Jinja error (syntax, sandbox) raise ``frappe.ValidationError``, as Frappe does.
	"""
	if not text:
		return ""
	if ".__" in text:
		frappe.throw(_("Illegal template"))
	try:
		return NOTIFICATION_ENV.from_string(text).render(read_only(context))
	except TemplateError as exc:
		frappe.throw(escape_html(cstr(exc))[:500], title=_("Jinja Template Error"))
