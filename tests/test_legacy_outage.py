"""Регресійний fault-injection тест (ЛР№12): збій залежності legacy-модуля має стримуватися, а не протікати."""
import importlib
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import fault_injection as fi  # noqa: E402

MODULE = "app.main"
NAMES = ['dependency_raw', 'dependency_resilient']
CALLED = ['get_dependency_with_resilience', 'request_dependency']


@pytest.fixture
def broken():
    module = importlib.import_module(MODULE)
    with fi.outage(module, CALLED):
        yield module


@pytest.mark.parametrize("name", NAMES)
def test_dependency_outage_is_contained(broken, name):
    result = fi.outcome(getattr(broken, name))
    if result == "other":
        pytest.skip("синтетичні аргументи не підходять для " + name)
    assert result in ("ok", "contained"), "%s: збій залежності протік назовні необробленим" % name


def test_failures_are_counted(broken):
    guard = getattr(broken, "guard_stats", None)
    assert guard is not None, "модуль не має стримування відмов (guard_stats)"
    before = guard()["failures"]
    results = [fi.outcome(getattr(broken, name)) for name in NAMES]
    if "contained" in results:
        assert guard()["failures"] > before, "стримана відмова не потрапила в лічильник"
