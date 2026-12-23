"""python -m bench corpus | run | score"""
import argparse
import csv
import json
import re
import time
from collections import defaultdict
from pathlib import Path

from .metrics import score_page
from .tools.registry import REGISTRY

ROOT = Path(__file__).resolve().parent.parent
CORPUS, RESULTS = ROOT / "corpus", ROOT / "results"
SETS = ("clean", "scanned")
METRICS = ("text_accuracy", "word_f1", "reading_order", "table_cells", "words_located")


def keys(which):
    return [json.loads(p.read_text()) for p in sorted((CORPUS / which).glob("*.json"))]


def raw_path(tool, which, doc_id):
    return RESULTS / "raw" / tool / which / f"{doc_id}.json"


def fingerprint(pdf):
    """SHA-256 of the PDF's bytes: the same file always gives the same value."""
    import hashlib
    return hashlib.sha256(Path(pdf).read_bytes()).hexdigest()


def load_env():
    """Read API keys from a .env file in the repo or the folder above it, so
    nobody has to `source` it first. Keys already set in the shell win. The
    repo's .gitignore excludes .env; keep keys out of every committed file."""
    import os
    for f in (ROOT / ".env", ROOT.parent / ".env"):
        if not f.is_file():
            continue
        for line in f.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, _, v = line.removeprefix("export ").partition("=")
            k, v = k.strip(), v.strip().strip("'\"")
            if k and v:
                os.environ.setdefault(k, v)


SIGNED_URL = re.compile(r"X-Amz-(Signature|Credential|Security-Token)|[?&](sig|se|sv|token|signature)=", re.I)


def scrub(obj):
    """Raw responses are committed. Blank any string that looks like a signed
    download link (AWS presigned, Azure SAS) so no live credentials are saved,
    whatever tool returned it."""
    if isinstance(obj, dict):
        return {k: scrub(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [scrub(v) for v in obj]
    if isinstance(obj, str) and obj.startswith("http") and SIGNED_URL.search(obj):
        return "<signed-url-removed>"
    return obj


def redact(msg):
    """Error messages are saved in results/raw/, which is committed. Cloud errors
    can name the account (ARNs, 12-digit account IDs, access key IDs), so strip them."""
    msg = re.sub(r"arn:aws[\w-]*:[^\s,;]+", "arn:<redacted>", msg)
    msg = re.sub(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b", "<key-redacted>", msg)
    return re.sub(r"\b\d{12}\b", "<account-redacted>", msg)


def cmd_corpus(_):
    from .corpus import generate
    from .degrade import degrade
    print(f"{generate(CORPUS / 'clean')} clean, {degrade(CORPUS / 'clean', CORPUS / 'scanned')} scanned")


def cmd_run(a):
    tool = REGISTRY[a.tool]
    todo = []
    only = set(a.only.split(",")) if a.only else None
    changed = []
    for k in keys(a.set):
        if only and k["id"] not in only:
            continue
        p = raw_path(tool.name, a.set, k["id"])
        # A saved success is never paid for twice. A saved failure is retried.
        if not p.exists() or "error" in json.loads(p.read_text()):
            todo.append((k["id"], p))
            continue
        # The cache is keyed by page id, so check the saved result is for this exact PDF.
        rec, fp = json.loads(p.read_text()), fingerprint(CORPUS / a.set / f"{k['id']}.pdf")
        if "pdf_sha256" not in rec:  # results saved before fingerprints existed
            rec["pdf_sha256"] = fp
            p.write_text(json.dumps(rec, ensure_ascii=False) + "\n")
        elif rec["pdf_sha256"] != fp:
            changed.append(k["id"])
    if changed:
        raise SystemExit(f"Stopped: {', '.join(changed)} changed since its result was saved. Nothing was sent. "
                         f"Delete those files in results/raw/{tool.name}/{a.set}/ to pay for a fresh run.")
    wanted = sum(1 for k in keys(a.set) if not only or k["id"] in only)
    print(f"{tool.name} on {a.set}: {len(todo)} to run, {wanted - len(todo)} already saved")
    if tool.paid and todo:
        print(f"List price for this run: ${len(todo) * tool.usd_per_page:.3f} (before any free tier)")
        if len(todo) > a.max_calls:
            raise SystemExit(f"Stopped: that is more than --max-calls {a.max_calls}. Nothing was sent.")
    failed = 0
    for doc_id, p in todo:
        rec, t0 = {"pdf_sha256": fingerprint(CORPUS / a.set / f"{doc_id}.pdf")}, time.perf_counter()
        try:
            rec["raw"] = tool.call(CORPUS / a.set / f"{doc_id}.pdf")
        except Exception as e:  # any failure is a result: record it and go on
            rec["error"] = redact(f"{type(e).__name__}: {e}")
            failed += 1
        rec["seconds"] = round(time.perf_counter() - t0, 3)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(scrub(rec), ensure_ascii=False) + "\n")
        print(f"  {doc_id}  {rec['seconds']:.2f}s  {rec.get('error', 'ok')}")
    if failed:
        raise SystemExit(f"{failed} of {len(todo)} pages failed")


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def summarise(rows):
    out = {"pages": len(rows), **{m: mean(r[m] for r in rows) for m in METRICS}}
    pii = [p for r in rows for p in r["pii"]]
    out["pii_exact"] = mean(p["found"] for p in pii)
    out["seconds_per_page"] = mean(r["seconds"] for r in rows)
    out["usd_per_1000"] = rows[0]["usd_per_1000"]
    out["failure_rate"] = mean(r["failed"] for r in rows)
    return out


def fmt(k, v):
    if v is None:
        return "n/a"
    if k == "pages":
        return str(v)
    if k == "usd_per_1000":
        return f"${v:.2f}"
    return f"{v:.2f}" if k == "seconds_per_page" else f"{v:.1%}"


def md_table(title, first, groups):
    cols = ["pages", *METRICS, "pii_exact", "seconds_per_page", "usd_per_1000", "failure_rate"]
    lines = [f"## {title}", "", "| " + " | ".join([*first, *cols]) + " |", "|" + "---|" * (len(first) + len(cols))]
    for name, rows in groups.items():
        s = summarise(rows)
        lines.append("| " + " | ".join([*name, *(fmt(c, s[c]) for c in cols)]) + " |")
    return "\n".join(lines) + "\n"


def cmd_score(_):
    pages = []
    for name, tool in REGISTRY.items():
        for which in SETS:
            for k in keys(which):
                p = raw_path(name, which, k["id"])
                if not p.exists():
                    continue
                rec = json.loads(p.read_text())
                if rec.get("pdf_sha256", fingerprint(CORPUS / which / f"{k['id']}.pdf")) != fingerprint(CORPUS / which / f"{k['id']}.pdf"):
                    print(f"Skipped {name}/{which}/{k['id']}: the PDF changed after this result was saved")
                    continue
                row = dict(tool=name, set=which, id=k["id"], doc_type=k["doc_type"],
                           scan=k.get("degradation", ""), seconds=rec["seconds"],
                           usd_per_1000=tool.usd_per_page * 1000, failed="error" in rec)
                if row["failed"]:  # a page that failed gave the reader nothing
                    row.update({m: 0.0 for m in METRICS}, pii=[{**i, "found": False} for i in k["pii"]])
                    if not k["tables"]:
                        row["table_cells"] = None
                else:
                    row.update(score_page(k, tool.parse(rec["raw"])))
                pages.append(row)
    if not pages:
        raise SystemExit("No results yet. Run a tool first.")
    RESULTS.mkdir(exist_ok=True)
    with open(RESULTS / "pages.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["tool", "set", "id", "doc_type", "scan", *METRICS, "pii_found", "pii_total",
                    "pii_missed", "seconds", "failed"])
        for r in pages:
            miss = [i["value"] for i in r["pii"] if not i["found"]]
            w.writerow([r["tool"], r["set"], r["id"], r["doc_type"], r["scan"],
                        *("" if r[m] is None else f"{r[m]:.4f}" for m in METRICS),
                        len(r["pii"]) - len(miss), len(r["pii"]), "; ".join(miss), r["seconds"], int(r["failed"])])

    def group(*fields):
        g = defaultdict(list)
        for r in pages:
            g[tuple(r[f] for f in fields)].append(r)
        return g
    scans = defaultdict(list)
    for r in pages:
        if r["scan"]:
            scans[(r["tool"], r["scan"])].append(r)
    report = "\n".join(["# Results\n", md_table("By tool", ["tool", "set"], group("tool", "set")),
                        md_table("By document type", ["tool", "set", "type"], group("tool", "set", "doc_type")),
                        md_table("By scan quality", ["tool", "scan"], scans)])
    (RESULTS / "summary.md").write_text(report)
    print(report)


def main():
    ap = argparse.ArgumentParser(prog="python -m bench")
    sub = ap.add_subparsers(required=True)
    sub.add_parser("corpus", help="generate the PDFs and answer keys").set_defaults(fn=cmd_corpus)
    r = sub.add_parser("run", help="run one tool on one set and save raw responses")
    r.add_argument("tool", choices=REGISTRY)
    r.add_argument("--set", choices=SETS, default="scanned")
    r.add_argument("--max-calls", type=int, default=10, help="limit for paid tools (default 10)")
    r.add_argument("--only", help="comma-separated page ids, e.g. to test one page first")
    r.set_defaults(fn=cmd_run)
    sub.add_parser("score", help="score saved responses and write results/").set_defaults(fn=cmd_score)
    a = ap.parse_args()
    load_env()
    a.fn(a)


if __name__ == "__main__":
    main()
