# Copyright (c) 2026, StillPulse Tecnologia LTDA and contributors
# For license information, please see license.txt
"""Server-side cache of the purchasing "Etapas do processo" (`process_view.get_purchase_steps`).

The bar is requested on every refresh of every form of the chain and walks several linked documents, so the
permission-independent part of the answer (the chain and the raw rows of its documents) is cached here.

* **Permissions.** Nothing that depends on the viewer is stored. The caller checks read permission on the requested
  document before it touches the cache, and applies the per-document permission filter (`restricted`) after reading
  it. A user therefore never receives a document, title or status they could not read uncached, and a permission
  change takes effect on the next request (not after the TTL).
* **Key.** `<namespace>:<generation>:<parts>` through `frappe.cache` (site scoped), with a short TTL as a safety net
  for changes the hooks cannot see (`db_set`, direct SQL).
* **Invalidation.** One *generation* token for the whole namespace. Any write of a DocType of the chain replaces the
  token (a single Redis `SET`, registered after the commit so a reader cannot cache pre-commit data under the new
  token); every entry of the old token becomes unreachable and expires by TTL. A chain spans documents, so a
  per-document key could not be invalidated precisely without walking the chain on every save.

Same design as `clm.clm.services.process_cache`; kept separate because `clm` is only a weak dependency of this app.
"""

import uuid

import frappe

CACHE_TTL = 120  # seconds
NAMESPACE = "procurement_process_steps"
GENERATION_KEY = f"{NAMESPACE}:generation"


def _generation():
	"""Current token of the namespace; created on first use (also after a Redis eviction, which orphans entries).

	Two first readers racing may each write a token; the last one wins and the entries stored under the other are
	only orphaned (they expire by TTL).
	"""
	token = frappe.cache.get_value(GENERATION_KEY, expires=True)
	if token is None:
		token = uuid.uuid4().hex
		frappe.cache.set_value(GENERATION_KEY, token)
	return str(token)


def bump_generation():
	"""Invalidate every cached snapshot of the namespace (one Redis operation)."""
	frappe.cache.set_value(GENERATION_KEY, uuid.uuid4().hex)


def cached(parts, compute):
	"""Return `compute()` cached under `parts` (a tuple of strings), recomputing on a miss.

	The generation is read before computing: a write that lands meanwhile only orphans the entry stored here.
	If Redis is unavailable the snapshot is simply computed every time.
	"""
	try:
		generation = _generation()
		key = f"{NAMESPACE}:{generation}:" + "|".join(str(part) for part in parts)
		value = frappe.cache.get_value(key, expires=True)
	except Exception:
		return compute()
	if value is not None:
		return value
	value = compute()
	try:
		frappe.cache.set_value(key, value, expires_in_sec=CACHE_TTL)
	except Exception:
		pass
	return value


def invalidate(doc=None, method=None):
	"""`doc_events` handler: bump the generation once per transaction, after it commits."""
	pending = getattr(frappe.db.after_commit, "_functions", ())
	if bump_generation not in pending:
		frappe.db.after_commit.add(bump_generation)
