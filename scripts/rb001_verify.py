#!/usr/bin/env python3
"""RB-001, крок верифікації: частка успішних відповідей і p95 затримки. Код 0 — ціль досягнуто, 1 — відкат."""
import argparse
import json
import sys
import time
import urllib.error
import urllib.request


def hit(url):
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(url, timeout=5) as resp:
            code = resp.status
    except urllib.error.HTTPError as exc:
        code = exc.code
    except OSError:
        code = 0
    return code, (time.perf_counter() - start) * 1000


def percentile(values, q):
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(len(ordered) * q))]


def parse_args():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:8000")
    ap.add_argument("--path", default="/tasks")
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--delay", type=float, default=0.0)
    ap.add_argument("--min-success", type=float, default=99.0)
    ap.add_argument("--max-p95", type=float, default=300.0)
    return ap.parse_args()


def collect(args):
    results = []
    for _ in range(args.n):
        results.append(hit(args.url + args.path))
        time.sleep(args.delay)
    return results


def count_codes(results):
    codes = {}
    for code, _ in results:
        codes[str(code)] = codes.get(str(code), 0) + 1
    return codes


def build_report(args, results):
    n = args.n
    ok = sum(1 for code, _ in results if 200 <= code < 400)
    lat = [ms for _, ms in results]
    return {"path": args.path, "requests": n, "codes": count_codes(results),
            "success_pct": round(100.0 * ok / n, 2),
            "p50_ms": round(percentile(lat, 0.5), 1), "p95_ms": round(percentile(lat, 0.95), 1),
            "under_300ms_pct": round(100.0 * sum(1 for x in lat if x < 300) / n, 2)}


def main():
    args = parse_args()
    report = build_report(args, collect(args))
    good = report["success_pct"] >= args.min_success and report["p95_ms"] < args.max_p95
    report["verdict"] = "PASS" if good else "FAIL"
    print(json.dumps(report, ensure_ascii=False))
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
