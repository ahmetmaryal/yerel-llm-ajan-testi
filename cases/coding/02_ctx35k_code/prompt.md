Read `CONTEXT_SPEC_AND_LOGS.md` in the workspace root first (~35K tokens of layout/compositor/pilot diagnostics and logs).

Task:
Fix the screen padding crash across `src/textual/_compositor.py`, `src/textual/pilot.py`, and `src/textual/screen.py` when a `Screen` has padding configured and receives mouse click or drag-select interactions in the padding area via `App.run_test()` (`Pilot`).

Inspect the relevant sections of `_compositor.py`, `pilot.py`, and `screen.py`, apply a clean fix, and verify it with a quick targeted command using `PYTHONPATH=src {venv_python} -c "..."` (the workspace copy of textual is not installed in the environment, so PYTHONPATH=src is required) (do not run the full repository `pytest` suite; `tests/test_screen_padding_fix.py` is injected and executed externally during grading).
