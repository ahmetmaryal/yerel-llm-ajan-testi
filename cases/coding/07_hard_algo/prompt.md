Build a standalone Python CLI tool named `taskctl.py` in the workspace root using only the Python standard library (`sqlite3`, `argparse`, `json`, `datetime`, etc.).

Requirements:
1. Database & Initialization:
   - Accept `--db <path>` on every subcommand (default: `./tasks.db`).
   - Automatically initialize the SQLite schema if the database or tables do not exist.
2. Subcommands:
   - `add <title> [--priority <1-5>] [--due <YYYY-MM-DD>] [--tags <comma-separated>] [--depends-on <comma-separated-ids>]`:
     - Default priority is `3` (1 = highest, 5 = lowest). Validate priority is between 1 and 5 (exit non-zero on invalid input).
     - Validate `--due` format if provided (`YYYY-MM-DD`, exit non-zero if invalid).
     - Validate every ID in `--depends-on` exists in the database (exit non-zero if any dependency ID does not exist).
     - Print `CREATED:<id>` on stdout and exit 0.
   - `done <id>`:
     - Mark task `<id>` as completed (`status = "done"`).
     - Refuse with non-zero exit code if `<id>` does not exist OR if any of its dependencies are not yet `"done"`.
     - Print `DONE:<id>` on stdout and exit 0.
   - `list [--status <open|done|all>] [--tag <tag>] [--overdue-as-of <YYYY-MM-DD>] [--json]`:
     - Default `--status` is `open`.
     - Sort results by `priority ASC, due_date ASC (NULLs last), id ASC`.
     - When `--json` is passed, print a JSON array of objects with keys: `id`, `title`, `priority`, `status`, `due_date` (string or `null`), `tags` (sorted list of strings), `depends_on` (sorted list of ints).
   - `plan`:
     - Compute a valid topological execution order for all `"open"` tasks (ignoring dependencies that are already `"done"`).
     - Tie-break available tasks at every step by `priority ASC, id ASC` (Kahn's algorithm with a min-heap).
     - If a dependency cycle exists among open tasks, print an error to stderr and exit non-zero.
     - Print a JSON object `{"order": [<task_id>, ...]}` to stdout and exit 0.

Implement `taskctl.py` cleanly in one pass and verify all commands and edge cases before finishing.
