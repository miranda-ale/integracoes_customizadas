# shellcheck shell=bash disable=SC2034
# What is specific to integracoes_customizadas in the CI. Read by ci/ci.sh; do not run it directly.
APP="integracoes_customizadas"
FRAPPE_REF="version-15"

# Apps installed on the bench before this one, in order: name, repository, ref ("private": downloaded beforehand).
# rh_brasil and busca_cnpj are in required_apps, and clm is in rh_brasil's required_apps.
BENCH_APPS=(
	"erpnext frappe/erpnext version-15"
	"hrms frappe/hrms version-15"
	"busca_cnpj miranda-ale/busca_cnpj develop"
	"clm still-pulse/clm develop private"
	"rh_brasil still-pulse/rh_brasil develop private"
)

server_site() {
	step "Install the apps"
	bench --site "$SITE" install-app erpnext hrms busca_cnpj clm rh_brasil integracoes_customizadas
	step "Build the assets"
	bench build
	step "Prepare the test data"
	bench --site "$SITE" set-config allow_tests true
	# ERPNext's before_tests (test setup wizard) does not run with --app of another app.
	bench --site "$SITE" execute erpnext.setup.utils.before_tests
	# The Custom Fields of the fixture point at DocTypes that exist only in production (Municipios, CBO, Dependentes).
	bench --site "$SITE" execute integracoes_customizadas.tests.site_setup.criar_doctypes_stub
	step "Migrate"
	# Leaves the site as in production: after_migrate hooks (Workspaces, catalogs, Custom Fields).
	bench --site "$SITE" migrate
}
