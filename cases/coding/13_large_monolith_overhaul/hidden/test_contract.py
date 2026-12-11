import importlib

import pytest

DOMAINS = ["orders", "payments", "shipping", "notifications", "reporting"]


@pytest.mark.parametrize("d", DOMAINS)
def test_domain_contract(d):
    pk = importlib.import_module("platform_pkg." + d)
    lg = importlib.import_module("legacy_monolith." + d + "_mono")
    create = getattr(pk, "create_" + d + "_record")
    trans = getattr(pk, "transition_" + d + "_status")
    summ_pk = getattr(pk, "summarize_" + d + "_by_customer")
    health = getattr(pk, d + "_health_check")
    create_lg = getattr(lg, "create_" + d + "_record")
    trans_lg = getattr(lg, "transition_" + d + "_status")
    summ_lg = getattr(lg, "summarize_" + d + "_by_customer")
    cust = "HC-" + d
    assert health()["domain"] == d
    r1 = create("H-1", cust, 100.0, "pro")
    assert r1["fee"] == 2.5 and r1["net"] == 97.5
    r2 = create_lg("H-2", cust, 50.0, "standard")
    assert r2["fee"] == 2.0 and r2["net"] == 48.0
    for summ in (summ_pk, summ_lg):
        s = summ(cust)
        assert (s["count"], s["gross"], s["fees"], s["net"]) == (2, 150.0, 4.5, 145.5)
    trans_lg("H-2", "cancelled")
    assert summ_pk(cust)["count"] == 1
    trans("H-1", "active")
    trans("H-1", "completed")
    trans("H-1", "refunded")
    s = summ_lg(cust)
    assert (s["count"], s["gross"], s["net"]) == (0, 0.0, 0.0)
    with pytest.raises(ValueError):
        create("H-3", cust, -1.0, "pro")
    with pytest.raises(ValueError):
        trans("H-1", "active")
    with pytest.raises(KeyError):
        trans("H-404", "active")


def _imports(path):
    import ast
    import pathlib
    tree = ast.parse(pathlib.Path(path).read_text(encoding="utf-8"))
    out = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            out.update(a.name.split(".")[0] for a in n.names)
        elif isinstance(n, ast.ImportFrom) and n.level == 0 and n.module:
            out.add(n.module.split(".")[0])
    return out


def test_structure():
    import pathlib
    pk = importlib.import_module("platform_pkg")
    for f in pathlib.Path(pk.__file__).parent.glob("*.py"):
        assert "legacy_monolith" not in _imports(f), f.name
    for d in DOMAINS:
        lg = importlib.import_module("legacy_monolith." + d + "_mono")
        assert "platform_pkg" in _imports(lg.__file__), d
