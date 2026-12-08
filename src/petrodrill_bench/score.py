"""Score a prediction file.

    python -m petrodrill_bench.score --preds preds.jsonl [--step preds_step.jsonl]

preds.jsonl has one JSON object per line with at least "uid" and "pred" (the raw model
response). Scores are recomputed from "pred"; any "ok" field in the file is ignored.

The output reports the 8 columns, the macro average, the six choice columns, answer-only
calculation (mean of the two PetroBench calculation columns) and, with --step,
step-by-step calculation accuracy on the 2,660-question subset. A column is reported
only when every one of its questions has a prediction; otherwise the number of missing
questions is printed instead, so partial runs cannot be mistaken for full scores.
"""
import argparse
import json
import statistics
import sys
from collections import defaultdict

from . import COLUMN_NAMES, COLUMNS
from .judge import judge, judge_step
from .loaders import excluded_uids, load_all, read_split


def read_preds(path):
    out = {}
    with open(path, encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            d = json.loads(line)
            if "uid" not in d or "pred" not in d:
                raise ValueError("%s line %d: need 'uid' and 'pred'" % (path, i))
            out[d["uid"]] = d["pred"]
    return out


def score_answer_only(records, preds, subset=None):
    """Accuracy (%) per column. subset: optional set of uids to restrict to."""
    bad = excluded_uids()
    got, tot, miss = defaultdict(int), defaultdict(int), defaultdict(int)
    for r in records:
        if r["uid"] in bad or (subset is not None and r["uid"] not in subset):
            continue
        key = (r["bench"], r["qtype"])
        tot[key] += 1
        if r["uid"] not in preds:
            miss[key] += 1
            continue
        got[key] += bool(judge(r, preds[r["uid"]]))
    res = {}
    for key in COLUMNS:
        res[key] = {"n": tot[key], "missing": miss[key],
                    "acc": 100.0 * got[key] / tot[key] if tot[key] and not miss[key] else None}
    return res


def summarize(res):
    accs = [res[k]["acc"] for k in COLUMNS]
    full = None not in accs
    return {
        "macro": statistics.mean(accs) if full else None,
        "choice6": statistics.mean([accs[i] for i in (0, 1, 3, 4, 6, 7)]) if full else None,
        "calc_answer_only": statistics.mean([accs[2], accs[5]]) if full else None,
    }


def score_step(records, preds):
    step = set(read_split("step_by_step"))
    rows = [r for r in records if r["uid"] in step]
    missing = sum(r["uid"] not in preds for r in rows)
    if missing:
        return {"n": len(rows), "missing": missing, "acc": None}
    ok = sum(bool(judge_step(r, preds[r["uid"]])) for r in rows)
    return {"n": len(rows), "missing": 0, "acc": 100.0 * ok / len(rows)}


def fmt(x):
    return "-" if x is None else "%.2f" % x


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--preds", required=True, help="answer-only predictions (jsonl)")
    ap.add_argument("--step", help="step-by-step predictions for the calculation subset (jsonl)")
    ap.add_argument("--subset", choices=["all", "shared"], default="all",
                    help="'shared' restricts to the 8,556 questions used for the teacher comparison")
    ap.add_argument("--data-root", default=None)
    ap.add_argument("--json", help="also write the scores to this json file")
    a = ap.parse_args(argv)

    records = load_all(a.data_root)
    preds = read_preds(a.preds)
    subset = set(read_split("shared")) if a.subset == "shared" else None
    res = score_answer_only(records, preds, subset)
    summ = summarize(res)

    print("| Column | n | Accuracy (%) |")
    print("|---|---:|---:|")
    for name, key in zip(COLUMN_NAMES, COLUMNS):
        r = res[key]
        acc = fmt(r["acc"]) if r["acc"] is not None else "missing %d" % r["missing"]
        print("| %s | %d | %s |" % (name, r["n"], acc))
    print("| Macro average | %d | %s |" % (sum(res[k]["n"] for k in COLUMNS), fmt(summ["macro"])))
    print("| Six choice columns | | %s |" % fmt(summ["choice6"]))
    print("| Calculation, answer-only | | %s |" % fmt(summ["calc_answer_only"]))
    out = {"subset": a.subset, "columns": {"%s / %s" % k: v for k, v in res.items()}, **summ}
    if a.step:
        st = score_step(records, read_preds(a.step))
        acc = fmt(st["acc"]) if st["acc"] is not None else "missing %d" % st["missing"]
        print("| Calculation, step-by-step | %d | %s |" % (st["n"], acc))
        out["calc_step_by_step"] = st
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
    unscored = [u for u in preds if u not in {r["uid"] for r in records}]
    if unscored:
        print("warning: %d predictions have unknown uids, e.g. %s" % (len(unscored), unscored[0]),
              file=sys.stderr)


if __name__ == "__main__":
    main()
