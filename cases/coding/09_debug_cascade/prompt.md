The data processing pipeline under `src/pipeline/` is failing when tested with `{venv_python} -m pytest tests/test_pipeline.py`.

There are multiple cascading bugs across `src/pipeline/config.py`, `src/pipeline/loader.py`, `src/pipeline/transform.py`, and `src/pipeline/aggregator.py` — fixing the first exception uncovers deeper runtime and state bugs.

Investigate the full execution path, fix all underlying defects without modifying `tests/test_pipeline.py`, and ensure `pytest` passes completely.
