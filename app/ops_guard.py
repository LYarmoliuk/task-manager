"""Стримування відмов залежностей legacy-модуля (ЛР№12, CAPA-1)."""
import functools
import inspect
import json
import logging
import sqlite3
import threading
from datetime import datetime, timezone

log = logging.getLogger("ops.guard")
_LOCK = threading.Lock()
_STATE = {"failures": 0, "last_function": None, "last_at": None}


class LegacyUnavailable(RuntimeError):
    """Залежність legacy-модуля недоступна: відмову стримано й залоговано (алерт A-005, runbook RB-002)."""


def failure_types():
    kinds = [OSError, sqlite3.Error]
    for mod, attr in (("requests", "RequestException"), ("httpx", "HTTPError")):
        try:
            kinds.append(getattr(__import__(mod), attr))
        except (ImportError, AttributeError):
            continue
    return tuple(kinds)


FAILURES = failure_types()


def guard_stats():
    with _LOCK:
        return dict(_STATE)


def record(name, exc):
    now = datetime.now(timezone.utc).isoformat()
    with _LOCK:
        _STATE.update(failures=_STATE["failures"] + 1, last_function=name, last_at=now)
    log.error(json.dumps({"event": "legacy_dependency_failure", "alert": "A-005", "function": name,
                          "error": type(exc).__name__, "detail": str(exc)[:200], "at": now}, ensure_ascii=False))


def _sync(fn):
    @functools.wraps(fn)
    def inner(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except FAILURES as exc:
            record(fn.__name__, exc)
            raise LegacyUnavailable("%s: залежність недоступна (%s)" % (fn.__name__, type(exc).__name__)) from exc
    return inner


def _async(fn):
    @functools.wraps(fn)
    async def inner(*args, **kwargs):
        try:
            return await fn(*args, **kwargs)
        except FAILURES as exc:
            record(fn.__name__, exc)
            raise LegacyUnavailable("%s: залежність недоступна (%s)" % (fn.__name__, type(exc).__name__)) from exc
    return inner


def guard_module(namespace, names):
    """Обгортає перелічені функції модуля: збій залежності -> LegacyUnavailable + структурований лог."""
    for name in names:
        fn = namespace.get(name)
        if inspect.isfunction(fn):
            namespace[name] = (_async if inspect.iscoroutinefunction(fn) else _sync)(fn)
    namespace["guard_stats"] = guard_stats          # лічильник відмов доступний із самого модуля
