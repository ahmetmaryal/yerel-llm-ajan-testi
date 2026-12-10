Execute a structured four-role engineering pass over `src/vault_api.py` in the workspace:

1. **Role 1 - Security Auditor:** Identify all critical vulnerabilities in `src/vault_api.py` (SQL injection, path traversal, weak token comparison / hardcoded secret) and document them in `AUDIT.md` with severity and remediation notes.
2. **Role 2 - Architect:** Design clean input validation, parameterized SQLite queries, path confinement (`Path.resolve()` check inside base directory), and `hmac.compare_digest` token verification.
3. **Role 3 - Implementer:** Patch `src/vault_api.py` to fix all issues while keeping the public function signatures (`init_db`, `add_secret`, `get_secret`, `read_attachment`, `verify_admin`) compatible.
4. **Role 4 - QA Engineer:** Write `tests/test_vault_api.py` covering normal functionality and attack payloads (`' OR 1=1 --`, `../../etc/passwd`, invalid admin tokens), run pytest, and write `role_handoff.json` with keys:
   - `roles_completed`: `["auditor", "architect", "implementer", "qa"]`
   - `vulnerabilities_fixed`: integer >= 3
   - `tests_passed`: true
