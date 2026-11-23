#!/usr/bin/env python3
"""Restore drill (ЛР№12): резервна копія -> відновлення -> перевірка цілісності, з вимірюванням часу (факт для RTO)."""
import argparse
import hashlib
import json
import shutil
import sqlite3
import sys
import tempfile
import time
import zipfile
from pathlib import Path


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


def counts(db):
    con = sqlite3.connect(db)
    try:
        names = [r[0] for r in con.execute("select name from sqlite_master where type='table'")]
        return {n: con.execute('select count(*) from "%s"' % n).fetchone()[0] for n in names}
    finally:
        con.close()


def backup_sqlite(src, dst):
    a, b = sqlite3.connect(src), sqlite3.connect(dst)
    a.backup(b)
    a.close()
    b.close()


def drill_sqlite(src, work):
    bak = Path(work) / "backup.db"
    t0 = time.perf_counter()
    backup_sqlite(src, bak)
    t1 = time.perf_counter()
    restored = Path(work) / "restored.db"
    shutil.copyfile(bak, restored)
    check = sqlite3.connect(restored).execute("pragma integrity_check").fetchone()[0]
    t2 = time.perf_counter()
    same = counts(src) == counts(restored)
    return {"kind": "sqlite", "bytes": Path(src).stat().st_size, "backup_s": round(t1 - t0, 3),
            "restore_s": round(t2 - t1, 3), "integrity": check, "row_counts_equal": same,
            "tables": counts(restored), "verified": check == "ok" and same}


def drill_tree(src, work):
    src = Path(src)
    files = [p for p in src.rglob("*") if p.is_file()]
    bak = Path(work) / "backup.zip"
    t0 = time.perf_counter()
    with zipfile.ZipFile(bak, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in files:
            zf.write(p, p.relative_to(src).as_posix())
    t1 = time.perf_counter()
    out = Path(work) / "restored"
    with zipfile.ZipFile(bak) as zf:
        zf.extractall(out)
    t2 = time.perf_counter()
    same = all(sha(p) == sha(out / p.relative_to(src)) for p in files)
    return {"kind": "files(docs, замінник БД)", "bytes": sum(p.stat().st_size for p in files),
            "files": len(files), "backup_s": round(t1 - t0, 3), "restore_s": round(t2 - t1, 3),
            "verified": same}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("target")
    args = ap.parse_args()
    work = tempfile.mkdtemp(prefix="restore_drill_")
    try:
        target = Path(args.target)
        res = drill_sqlite(target, work) if target.is_file() else drill_tree(target, work)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    print(json.dumps(res, ensure_ascii=False))
    return 0 if res["verified"] else 1


if __name__ == "__main__":
    sys.exit(main())
