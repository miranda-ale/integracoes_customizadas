app_name = "integracoes_customizadas"
app_title = "Integracoes Customizadas"
app_publisher = "StillPulse Tecnologia LTDA"
app_description = "Modulo de integracoes customizadas para o ERPNext"
app_email = "alessandro.siqueira@outlook.com"
app_license = "Proprietary"

fixtures = [
	# Custom Fields owned by this app. The ones rh_brasil also needs (35 shared Employee/Designation fields) are owned by
	# rh_brasil (its hooks list them by name); do not add them back here.
	{
		"dt": "Custom Field",
		"filters": [
			[
				"name",
				"in",
				[
					"Designation-appraisal_template",
					"Designation-custom_column_break_qered",
					"Designation-custom_column_break_r6yls",
					"Designation-custom_section_break_11esu",
					"Designation-custom_section_break_oqan4",
					"Designation-required_skills_section",
					"Designation-skills",
					"Employee-approvers_section",
					"Employee-column_break_45",
					"Employee-custom_carteira_de_trabalho",
					"Employee-custom_column_break_m88sg",
					"Employee-custom_column_break_pnt0c",
					"Employee-custom_column_break_qvocr",
					"Employee-custom_column_break_t5ru5",
					"Employee-custom_cpf",
					"Employee-custom_dados_pessoais",
					"Employee-custom_data_da_expedicao_ctps",
					"Employee-custom_tipo_de_deficiencia",
					"Employee-default_shift",
					"Employee-employee_advance_account",
					"Employee-employment_type",
					"Employee-expense_approver",
					"Employee-grade",
					"Employee-health_insurance_no",
					"Employee-health_insurance_provider",
					"Employee-health_insurance_section",
					"Employee-job_applicant",
					"Employee-leave_approver",
					"Employee-payroll_cost_center",
					"Employee-salary_cb",
					"Employee-shift_request_approver",
				],
			]
		],
	},
	{"dt": "Role", "filters": [["name", "in", ["Integ Legal User"]]]},
	{"dt": "Custom HTML Block", "filters": [["name", "in", ["Integ Reports"]]]},
]

override_doctype_dashboards = {
	"Employee": "integracoes_customizadas.juridico.dashboard.employee_dashboard",
	"Customer": "integracoes_customizadas.juridico.dashboard.customer_dashboard",
	"Supplier": "integracoes_customizadas.juridico.dashboard.supplier_dashboard",
	"Contact": "integracoes_customizadas.juridico.dashboard.contact_dashboard",
}

# Apps
# ------------------

required_apps = [
	"frappe/frappe@version-15",
	"frappe/erpnext@version-15",
	"frappe/hrms@version-15",
	"still-pulse/rh_brasil@develop",
	"miranda-ale/busca_cnpj@develop",
]

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "integracoes_customizadas",
# 		"logo": "/assets/integracoes_customizadas/logo.png",
# 		"title": "Integracoes Customizadas",
# 		"route": "/integracoes_customizadas",
# 		"has_permission": "integracoes_customizadas.api.permission.has_app_permission"
# 	}
# ]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# Etapas do processo de compras (barra nos formulários da cadeia Solicitação -> Fatura)
app_include_css = "/assets/integracoes_customizadas/css/procurement_steps.css?v=0.1.2"
app_include_js = [
	"/assets/integracoes_customizadas/js/procurement_steps.js?v=0.1.3",
	"/assets/integracoes_customizadas/js/uppercase.js?v=0.1.0",
]
# app_include_js = "/assets/integracoes_customizadas/js/desk_theme.js"  # desativado: so servia pro experimento de topbar teal, revertido

# include js, css files in header of web template
# web_include_css = "/assets/integracoes_customizadas/css/integracoes_customizadas.css"
# web_include_js = "/assets/integracoes_customizadas/js/integracoes_customizadas.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "integracoes_customizadas/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
doctype_js = {
	"Request for Quotation": "public/js/request_for_quotation.js",
	"Notification": "public/js/notification.js",
}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "integracoes_customizadas/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# automatically load and sync documents of this doctype from downstream apps
# importable_doctypes = [doctype_1]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "integracoes_customizadas.utils.jinja_methods",
# 	"filters": "integracoes_customizadas.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "integracoes_customizadas.install.before_install"
# Handlers de eventos de status normalizados da Evolution API (ver whatsapp/webhook.py). Outros apps
# registram aqui; o recebimento dos webhooks ainda não está implementado.
evolution_webhook_handlers = []

# Dados adicionais no contexto do Modelo WhatsApp (`extra`), por DocType: {"DocType": "caminho.funcao"}.
# Os apps donos do documento registram aqui (ver whatsapp/modelos.py: contexto_extra).
whatsapp_contexto_extra = {}

after_install = "integracoes_customizadas.setup.after_install"

# Migration
# ---------
after_migrate = [
	"integracoes_customizadas.provas.setup.after_migrate",
	"integracoes_customizadas.juridico.setup.after_migrate",
	"integracoes_customizadas.workspace_links.ensure_workspaces",
	"integracoes_customizadas.whatsapp.setup.ensure_notification_field",
	"integracoes_customizadas.bionexo.setup.ensure_buying_card",
	"integracoes_customizadas.procurement.setup.after_migrate",
	# Política: todo DocType dos apps customizados tem atalho em Workspace e leitor (apenas avisa)
	"integracoes_customizadas.policies.doctype_access.avisar_violacoes",
]

# Kept until Frappe v16 (owner decision 2026-12-01): `extend_doctype_class` does not exist in v15 and the WhatsApp
# channel needs Notification.validate/send_an_email/send_notification_by_channel overridden.
override_doctype_class = {  # nosemgrep: override-doctype-class
	"Notification": "integracoes_customizadas.whatsapp.notification.WhatsAppNotification",
}

# Uninstallation
# ------------

# before_uninstall = "integracoes_customizadas.uninstall.before_uninstall"
# after_uninstall = "integracoes_customizadas.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "integracoes_customizadas.utils.before_app_install"
# after_app_install = "integracoes_customizadas.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "integracoes_customizadas.utils.before_app_uninstall"
# after_app_uninstall = "integracoes_customizadas.utils.after_app_uninstall"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "integracoes_customizadas.notifications.get_notification_config"

# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }
doc_events = {
	# Nomes de cadastro em caixa alta (allowlist em normalization/uppercase.py)
	"*": {
		"before_insert": "integracoes_customizadas.normalization.uppercase.aplicar",
		"before_validate": "integracoes_customizadas.normalization.uppercase.aplicar",
	},
	# Nota Fiscal registrada pela unidade no recebimento; a fatura herda número e data
	"Purchase Receipt": {
		"validate": "integracoes_customizadas.procurement.receipt.validar_nota_fiscal",
		"before_update_after_submit": "integracoes_customizadas.procurement.receipt.validar_nota_fiscal",
	},
	"Purchase Invoice": {
		"before_validate": "integracoes_customizadas.procurement.receipt.herdar_nota_fiscal",
	},
	# A submitted Integ Bionexo Import does not block cancelling or deleting the documents it references
	**{
		doctype: {
			"on_cancel": "integracoes_customizadas.bionexo.importacao.release_cancellation",
			"on_trash": "integracoes_customizadas.bionexo.importacao.unlink_on_delete",
		}
		for doctype in ("Purchase Order", "Supplier Quotation", "Request for Quotation", "Material Request")
	},
}

# Purchasing step bar cache (procurement/steps_cache.py): any write of a DocType of the chain bumps the cache generation
# (one Redis SET after the commit). `on_change` covers insert, save, submit, cancel and update-after-submit.
# Appended to the existing handlers, never replacing them.
# Keep this list equal to `procurement.process_view.STEP_DOCTYPES` (guarded by a test).
for _doctype in (
	"Material Request",
	"Request for Quotation",
	"Supplier Quotation",
	"Purchase Order",
	"Purchase Receipt",
	"Purchase Invoice",
):
	for _event in ("on_change", "on_trash"):
		_handlers = doc_events.setdefault(_doctype, {}).get(_event, [])
		_handlers = [_handlers] if isinstance(_handlers, str) else list(_handlers)
		doc_events[_doctype][_event] = [
			*_handlers,
			"integracoes_customizadas.procurement.steps_cache.invalidate",
		]

# ERPNext stores the supplier status translated and the Request for Quotation locks up (procurement/quotation_status.py)
for _doctype, _event, _handler in (
	("Supplier Quotation", "on_submit", "normalize_after_quotation"),
	("Supplier Quotation", "on_cancel", "normalize_after_quotation"),
	("Request for Quotation", "before_validate", "normalize_request"),
	("Request for Quotation", "before_update_after_submit", "normalize_request"),
	("Request for Quotation Supplier", "before_validate", "normalize_row"),
	("Request for Quotation Supplier", "before_update_after_submit", "normalize_row"),
):
	_handlers = doc_events.setdefault(_doctype, {}).get(_event, [])
	_handlers = [_handlers] if isinstance(_handlers, str) else list(_handlers)
	doc_events[_doctype][_event] = [
		*_handlers,
		f"integracoes_customizadas.procurement.quotation_status.{_handler}",
	]

# Scheduled Tasks
# ---------------

scheduler_events = {
	"cron": {
		"0 3 * * 1-5": ["integracoes_customizadas.juridico.datajud.agendar_sincronizacao"],
		"0 7 * * *": ["integracoes_customizadas.juridico.agenda_alerts.alertar_prazos"],
	},
}

# scheduler_events = {
# 	"all": [
# 		"integracoes_customizadas.tasks.all"
# 	],
# 	"daily": [
# 		"integracoes_customizadas.tasks.daily"
# 	],
# 	"hourly": [
# 		"integracoes_customizadas.tasks.hourly"
# 	],
# 	"weekly": [
# 		"integracoes_customizadas.tasks.weekly"
# 	],
# 	"monthly": [
# 		"integracoes_customizadas.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "integracoes_customizadas.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "integracoes_customizadas.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "integracoes_customizadas.event.get_events"
# }
override_whitelisted_methods = {
	"frappe.desk.notifications.get_open_count": "integracoes_customizadas.juridico.dashboard.get_open_count",
}
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "integracoes_customizadas.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]
# Cancelling the Purchase Order does not offer to cancel the Integ Bionexo Import with it (which requires the PO to be cancelled first)
auto_cancel_exempted_doctypes = ["Integ Bionexo Import"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["integracoes_customizadas.utils.before_request"]
# after_request = ["integracoes_customizadas.utils.after_request"]

# Job Events
# ----------
# before_job = ["integracoes_customizadas.utils.before_job"]
# after_job = ["integracoes_customizadas.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"integracoes_customizadas.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []
