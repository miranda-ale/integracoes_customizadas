# integracoes_customizadas

**Before any change, in every session, read
[pulse_platform/docs/START-HERE.md](https://github.com/still-pulse/pulse_platform/blob/develop/docs/START-HERE.md)
from the remote `develop`.** Without access to `still-pulse/pulse_platform`, stop and tell the owner. How to read it and the
rest of the workflow: `AGENTS.md`.

## Dependencies

- `required_apps = ["frappe/frappe@version-15", "frappe/erpnext@version-15", "frappe/hrms@version-15",
  "still-pulse/rh_brasil@develop", "miranda-ale/busca_cnpj@develop"]`: they are not independent. The Legal module and
  the Bionexo import use `busca_cnpj` (English API names); the Legal module uses `rh_brasil.documentos`.
- **Weak, undeclared** dependencies: `clm` (`email_layout`, institutional e-mail, only if installed) and
  `assinatura_eletronica` (`servicos.canais`, WhatsApp formatting). They are guarded: do not import without checking
  `frappe.get_installed_apps()`.
- Other apps call this app with guards (`rh_brasil`: rescission WhatsApp and variants; `pulse_gestor`;
  `assinatura_eletronica`), so the `whatsapp.conector`, `whatsapp.roteador` and `whatsapp.modelos` names must stay
  importable. Full map: [docs/dependencies.md](docs/dependencies.md).
- Patches in this app are named by subject (legacy) or `sNN_<action>` (new) and do not follow the app version.
