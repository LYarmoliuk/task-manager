"""Fault injection (ЛР№12): імітація недоступності залежностей legacy-модуля без зміни його коду."""
import asyncio
import contextlib
import inspect

_MISSING = object()
FACTORIES = {str: lambda: "x", int: lambda: 1, float: lambda: 1.0, bool: lambda: True,
             dict: dict, list: list}


class DependencyFailure(ConnectionError):
    """Симульована відмова залежності (сховище, мережа, зовнішній клієнт)."""


class Boom:
    """Замінник залежності: будь-який виклик або звернення до атрибута завершується відмовою."""

    def __init__(self, name):
        self._name = name

    def __call__(self, *args, **kwargs):
        raise DependencyFailure("simulated outage of " + self._name)

    def __getattr__(self, item):
        if item.startswith("__"):
            raise AttributeError(item)
        return Boom(self._name + "." + item)


def synth_args(fn):
    """Синтетичні аргументи за анотаціями; параметри зі значеннями за замовчуванням пропускаються."""
    args, kwargs = [], {}
    for p in inspect.signature(fn).parameters.values():
        if p.default is not p.empty or p.kind in (p.VAR_POSITIONAL, p.VAR_KEYWORD):
            continue
        value = FACTORIES.get(p.annotation, lambda: None)()
        if p.kind == p.KEYWORD_ONLY:
            kwargs[p.name] = value
        else:
            args.append(value)
    return args, kwargs


async def _await(obj):
    return await obj


def call(fn):
    args, kwargs = synth_args(fn)
    res = fn(*args, **kwargs)
    if inspect.isawaitable(res):
        res = asyncio.run(_await(res))
    if inspect.isgenerator(res):
        res = list(res)
    return res


def classify(exc):
    if type(exc).__name__ == "LegacyUnavailable":
        return "contained"
    if isinstance(exc, OSError):
        return "leaked"
    return "other"


def outcome(fn):
    try:
        call(fn)
    except Exception as exc:  # noqa: BLE001 - тут потрібна саме класифікація будь-якої відмови
        return classify(exc)
    return "ok"


@contextlib.contextmanager
def outage(module, names):
    saved = {n: module.__dict__.get(n, _MISSING) for n in names}
    for n in names:
        setattr(module, n, Boom(n))
    try:
        yield
    finally:
        for n, old in saved.items():
            if old is _MISSING:
                module.__dict__.pop(n, None)
            else:
                setattr(module, n, old)
