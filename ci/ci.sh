#!/usr/bin/env bash
# CI stages of this app. GitHub Actions (.github/workflows) and the offline local runner
# (still-pulse/pulse_platform, tools/ci-local) call these same stages, so both run the same commands.
#
#   bash ci/ci.sh <stage> [arguments]
#
#   with network                         offline afterwards
#   lint-prepare                         pre-commit, semgrep
#   commits-prepare                      commits <from> <to>
#   server-prepare                       server-test
#   private-sources (downloads the private apps; the only stage that gets CLM_REPO_TOKEN)
#   audit (asks PyPI for known vulnerabilities, so it always needs network)
#
#   stages    checks this app has        extra     app-specific checks, when ci/app.sh defines them
#   sources   in-house apps of the bench: name, repository, ref
#
# This file is identical in every app. Canonical copy: pulse_platform/tools/ci-local/app/ci.sh.
# Everything specific to the app is in ci/app.sh.
set -euo pipefail

CI_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(dirname "$CI_DIR")"
TOOLS_DIR="${CI_TOOLS_DIR:-$HOME/.cache/ci-tools}"
BENCH_DIR="${CI_BENCH_DIR:-$HOME/frappe-bench}"
SOURCES_DIR="${CI_SOURCES_DIR:-$HOME/ci-sources}" # apps already downloaded, one folder per app
SITE="test_site" # fixed on purpose: the suite never runs on any other site
DB_ROOT_PASSWORD="root" # throwaway database of the CI, never a real server
BENCH_APPS=()

# shellcheck source=/dev/null
source "$CI_DIR/app.sh"
# The local runner shares the tools between apps, so what depends on the app has its name.
RULES_DIR="$TOOLS_DIR/semgrep-rules-$APP"

step() { printf '\n==> %s\n' "$*"; }
die() {
	printf 'ERROR: %s\n' "$*" >&2
	exit 1
}
has() { declare -F "$1" >/dev/null; }

# venv <name> <package>...: tools live outside the repository and outside the bench environment.
venv() {
	local dir="$TOOLS_DIR/$1"
	shift
	mkdir -p "$TOOLS_DIR"
	(
		flock 9 # the local runner shares this directory between apps
		[ -x "$dir/bin/python" ] || python3 -m venv "$dir"
		"$dir/bin/python" -m pip install --quiet --disable-pip-version-check --upgrade "$@"
	) 9>"$TOOLS_DIR/.lock"
}

# ---------------------------------------------------------------- lint
lint_prepare() {
	step "Install pre-commit and semgrep"
	venv lint pre-commit semgrep
	step "Download the pre-commit hooks"
	(cd "$REPO_ROOT" && "$TOOLS_DIR/lint/bin/pre-commit" install-hooks)
	step "Download the semgrep rules"
	rm -rf "${RULES_DIR:?}"
	mkdir -p "$RULES_DIR"
	git clone --quiet --depth 1 https://github.com/frappe/semgrep-rules.git "$RULES_DIR/frappe"
	# Source of the registry pack r/python.lang.correctness; a local copy is what lets the scan run offline.
	git clone --quiet --depth 1 --filter=blob:none --sparse https://github.com/semgrep/semgrep-rules.git \
		"$RULES_DIR/semgrep"
	git -C "$RULES_DIR/semgrep" sparse-checkout set python/lang/correctness
}

run_pre_commit() {
	step "pre-commit on all files"
	cd "$REPO_ROOT"
	"$TOOLS_DIR/lint/bin/pre-commit" run --show-diff-on-failure --color=always --all-files
}

# Full scan of the repository on every event; any finding fails the check (--error).
run_semgrep() {
	step "semgrep, full scan"
	cd "$REPO_ROOT"
	PATH="$TOOLS_DIR/lint/bin:$PATH" semgrep scan --error --metrics=off \
		--config "$RULES_DIR/frappe/rules" \
		--config "$RULES_DIR/semgrep/python/lang/correctness" .
}

# ---------------------------------------------------------------- commit titles
commits_prepare() {
	step "Install commitlint"
	mkdir -p "$TOOLS_DIR/commitlint"
	cd "$TOOLS_DIR/commitlint"
	[ -f package.json ] || echo '{"private": true}' >package.json
	npm install --silent --no-audit --no-fund \
		@commitlint/cli @commitlint/config-conventional conventional-changelog-conventionalcommits
}

run_commits() {
	local from="${1:?usage: ci.sh commits <from> <to>}" to="${2:?usage: ci.sh commits <from> <to>}"
	step "Commit titles, $from..$to"
	# The config is loaded from the tools directory because its parser preset is resolved from where the file is.
	local config="$TOOLS_DIR/commitlint/$APP.config.js"
	cp "$REPO_ROOT/commitlint.config.js" "$config"
	cd "$TOOLS_DIR/commitlint"
	npx --no-install commitlint --verbose --cwd "$REPO_ROOT" --config "$config" \
		--from "$from" --to "$to"
}

# ---------------------------------------------------------------- dependency audit
run_audit() {
	step "Install pip-audit"
	venv audit pip-audit
	step "pip-audit on the app's dependencies"
	cd "$REPO_ROOT"
	"$TOOLS_DIR/audit/bin/pip-audit" --desc on .
}

# ---------------------------------------------------------------- server tests
# The suite creates and drops data, so it only runs where everything is thrown away: a GitHub runner or the
# containers of the local runner, on the site test_site and on the database at 127.0.0.1.
require_disposable() {
	[ "${GITHUB_ACTIONS:-}" = "true" ] || [ "${CI_DISPOSABLE:-}" = "1" ] ||
		die "server stages only run on GitHub Actions or through pulse_platform/tools/ci-local"
	local site host
	for site in "$BENCH_DIR"/sites/*/site_config.json; do
		[ -e "$site" ] || continue
		[ "$(basename "$(dirname "$site")")" = "$SITE" ] || die "the bench has another site: $(dirname "$site")"
	done
	if [ -f "$BENCH_DIR/sites/common_site_config.json" ]; then
		host="$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1])).get("db_host") or "127.0.0.1")' \
			"$BENCH_DIR/sites/common_site_config.json")"
		[ "$host" = "127.0.0.1" ] || die "the bench points at the database server $host"
	fi
}

# What a prepared bench depends on: when it changes, the bench has to be prepared again.
fingerprint() {
	(
		cd "$REPO_ROOT"
		cat pyproject.toml ci/app.sh ci/ci.sh
		cat package.json yarn.lock 2>/dev/null || true
	) | sha256sum | cut -d' ' -f1
}

app_url() { # <name> <repository>
	if [ -d "$SOURCES_DIR/$1" ]; then
		echo "$SOURCES_DIR/$1"
	else
		echo "https://github.com/$2.git"
	fi
}

# The token reaches only the git that downloads each private app: it is not in the address, so it is not in the process
# list, the logs or .git/config. No code of an app or of a package runs in this stage, and the others refuse the token.
private_sources() {
	local token="${CLM_REPO_TOKEN:-}" entry name repository ref private
	unset CLM_REPO_TOKEN
	for entry in ${BENCH_APPS[@]+"${BENCH_APPS[@]}"}; do
		read -r name repository ref private <<<"$entry"
		[ "$private" = "private" ] || continue
		[ -n "$token" ] || die "$repository is private: the secret CLM_REPO_TOKEN is missing or empty"
		step "Download $name, $ref"
		mkdir -p "$SOURCES_DIR"
		rm -rf "${SOURCES_DIR:?}/${name:?}"
		# The first, empty helper drops the ones of the machine, which could store the token.
		# shellcheck disable=SC2016
		CI_GIT_TOKEN="$token" GIT_TERMINAL_PROMPT=0 GIT_CONFIG_COUNT=2 \
			GIT_CONFIG_KEY_0=credential.helper GIT_CONFIG_VALUE_0='' \
			GIT_CONFIG_KEY_1=credential.https://github.com.helper \
			GIT_CONFIG_VALUE_1='!f() { [ "$1" != get ] || printf "username=x-access-token\npassword=%s\n" "$CI_GIT_TOKEN"; }; f' \
			git clone --quiet --depth 1 --branch "$ref" "https://github.com/$repository.git" "$SOURCES_DIR/$name"
	done
}

server_prepare() {
	has server_site || die "$APP has no server tests in ci/app.sh"
	require_disposable
	step "Install bench"
	venv bench frappe-bench
	export PATH="$TOOLS_DIR/bench/bin:$PATH"
	step "Create the bench, frappe $FRAPPE_REF"
	rm -rf "${BENCH_DIR:?}"
	bench init --skip-redis-config-generation --skip-assets --frappe-branch "$FRAPPE_REF" \
		--python "$(command -v python3)" "$BENCH_DIR"
	cd "$BENCH_DIR"
	local entry name repository ref private url
	for entry in ${BENCH_APPS[@]+"${BENCH_APPS[@]}"}; do
		read -r name repository ref private <<<"$entry"
		[ "$private" != "private" ] || [ -d "$SOURCES_DIR/$name" ] ||
			die "$repository is private: run private-sources first"
		step "Get $name, $ref"
		url="$(app_url "$name" "$repository")"
		bench get-app --skip-assets --branch "$ref" "$name" "$url"
	done
	step "Get $APP from the working copy"
	bench get-app --skip-assets "$APP" "$REPO_ROOT"
	step "Install the development requirements"
	bench setup requirements --dev
	fingerprint >"$BENCH_DIR/.ci-fingerprint"
}

server_test() {
	has server_site || die "$APP has no server tests in ci/app.sh"
	require_disposable
	[ -f "$BENCH_DIR/.ci-fingerprint" ] || die "the bench is not prepared: run server-prepare first"
	[ "$(cat "$BENCH_DIR/.ci-fingerprint")" = "$(fingerprint)" ] ||
		die "the dependencies of $APP or its ci/ folder changed since the bench was prepared: prepare it again"
	export PATH="$TOOLS_DIR/bench/bin:$PATH" CI=Yes TYPE=server
	cd "$BENCH_DIR"

	step "Put the working copy of $APP on the bench"
	rm -rf "apps/${APP:?}"
	cp -a "$REPO_ROOT" "apps/$APP"

	step "Create $SITE"
	mariadb --host 127.0.0.1 --port 3306 -u root "-p$DB_ROOT_PASSWORD" -e \
		"SET GLOBAL character_set_server = 'utf8mb4'; SET GLOBAL collation_server = 'utf8mb4_unicode_ci'"
	rm -rf "sites/${SITE:?}"
	bench new-site --db-root-password "$DB_ROOT_PASSWORD" --admin-password admin "$SITE"
	server_site
	step "Run the tests of $APP"
	bench --site "$SITE" run-tests --app "$APP"
}

# ---------------------------------------------------------------- lists used by the local runner
list_stages() {
	echo pre-commit semgrep commits audit
	if has extra_checks; then echo extra; fi
	if has server_site; then echo server; fi
}

list_sources() {
	local entry name repository ref private
	for entry in ${BENCH_APPS[@]+"${BENCH_APPS[@]}"}; do
		read -r name repository ref private <<<"$entry"
		case "$repository" in frappe/*) ;; *) echo "$name $repository $ref" ;; esac
	done
}

stage="${1:-}"
[ $# -gt 0 ] && shift
# Installs and tests run code of many packages, so none of them may see the token.
[ "$stage" = "private-sources" ] || [ -z "${CLM_REPO_TOKEN:-}" ] || die "CLM_REPO_TOKEN is only for the stage private-sources"
case "$stage" in
lint-prepare) lint_prepare ;;
pre-commit) run_pre_commit ;;
semgrep) run_semgrep ;;
commits-prepare) commits_prepare ;;
commits) run_commits "$@" ;;
audit) run_audit ;;
extra) has extra_checks || die "$APP has no extra checks"; cd "$REPO_ROOT"; extra_checks "$@" ;;
private-sources) private_sources ;;
server-prepare) server_prepare ;;
server-test) server_test ;;
stages) list_stages ;;
sources) list_sources ;;
*) die "unknown stage '$stage' (see the header of ci/ci.sh)" ;;
esac
