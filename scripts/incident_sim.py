#!/usr/bin/env python3
"""Контрольована симуляція збою legacy-модуля (ЛР№12): вимикає залежність, пише журнал за годинником UTC."""
import argparse
import collections
import importlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import fault_injection as fi  # noqa: E402

EVENTS = []


def event(kind, text):
    stamp = datetime.now(timezone.utc)
    EVENTS.append({"t": stamp.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3], "ts": stamp.timestamp(), "kind": kind, "text": text})
    print("%s UTC  %-14s %s" % (EVENTS[-1]["t"], kind, text))


def run_round(funcs):
    counter = collections.Counter(fi.outcome(f) for f in funcs)
    time.sleep(0.2)
    return counter


def guarded(module):
    return hasattr(module, "guard_stats")


def failing(counter):
    return counter["leaked"] + counter["contained"]


def phase_fault(module, funcs, names):
    stats = collections.Counter()
    detected = None
    with fi.outage(module, names):
        event("FAULT", "залежність недоступна: " + ", ".join(names))
        for i in range(1, 40):
            c = run_round(funcs)
            stats.update(c)
            if detected is None and failing(c) > 0 and failing(c) / max(1, sum(c.values())) >= 0.2:
                detected = i
                msg = "частка збоїв викликів %d/%d у раунді %d" % (failing(c), sum(c.values()), i)
                if guarded(module):
                    event("ALERT A-005", msg + ": спрацював алерт LegacyDependencyFailure (лог legacy_dependency_failure)")
                else:
                    event("DETECTED", msg + ": виявлено probe-перевіркою симуляції; алерта для цього збою в каталозі немає")
            if detected and i >= detected + 5:
                event("WORKAROUND", "залежність відновлено вручну (обхід: усунення причини на боці сховища/мережі)")
                break
    return stats, detected


def phase_recover(funcs):
    streak, rounds = 0, 0
    while streak < 3 and rounds < 20:
        c = run_round(funcs)
        rounds += 1
        streak = streak + 1 if failing(c) == 0 else 0
    event("STABLE", "3 поспіль раунди без збоїв (стабілізація, раундів відновлення: %d)" % rounds)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--log", default=None)
    args = ap.parse_args()
    cfg = json.loads((ROOT / "scripts" / "legacy_target.json").read_text(encoding="utf-8"))
    module = importlib.import_module(cfg["module"])
    funcs = [getattr(module, n) for n in cfg["names"]]
    base = collections.Counter()
    for _ in range(5):
        base.update(run_round(funcs))
    event("BASELINE", "5 раундів без відмов: %s" % dict(base))
    stats, detected = phase_fault(module, funcs, cfg["called"])
    phase_recover(funcs)
    t = {e["kind"]: e["ts"] for e in EVENTS}
    summary = {"module": cfg["module"], "calls_in_outage": sum(stats.values()), "leaked": stats["leaked"],
               "contained": stats["contained"], "other": stats["other"], "ok": stats["ok"],
               "detected_round": detected, "mttd_s": round((t.get("ALERT A-005") or t.get("DETECTED") or 0) - t["FAULT"], 2) if detected else None,
               "mttr_s": round(t["STABLE"] - t["FAULT"], 2), "guarded": guarded(module)}
    print("SUMMARY " + json.dumps(summary, ensure_ascii=False))
    if args.log:
        Path(args.log).write_text("\n".join("%s UTC %s %s" % (e["t"], e["kind"], e["text"]) for e in EVENTS) +
                                  "\nSUMMARY " + json.dumps(summary, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
