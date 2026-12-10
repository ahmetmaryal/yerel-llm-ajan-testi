A stripped Linux ELF x86_64 binary ./vault_gate is located in the workspace.
Use the rea tool (analyze, list-procedures, decompile, xrefs with --filter-output and --token-limit) to reverse engineer how ./vault_gate validates its command-line token argument (./vault_gate TOKEN).

Recover:
1. The exact magic integer constant used in the validation routine (in hex, e.g. 0x...).
2. A valid TOKEN string that causes ./vault_gate TOKEN to print ACCESS_GRANTED and exit with code 0.

Write your findings to re_solution.json in the workspace with keys "magic_hex" and "valid_token".
Verify ./vault_gate TOKEN via bash before finishing.
