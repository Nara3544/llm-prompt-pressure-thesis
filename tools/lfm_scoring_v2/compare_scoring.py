"""Compare per-prompt verdicts of two scorings (e.g. v2 batch vs v1.1 split). exit 0 = identical, 3 = differs.
usage: compare_scoring.py --test CSV_OR_DIR [...] --reference CSV_OR_DIR [...] --out OUT.json"""
import argparse
import csv
import json
from pathlib import Path

FIELDS = ("extraction_status", "syntax_valid", "base_status", "plus_status", "base_pass", "plus_extra_pass",
          "plus_pass", "failure", "failure_category", "completion_sha256")


def load(paths):
    rows = {}
    for p in paths:
        p = Path(p)
        for f in ([p] if p.is_file() else sorted(p.glob("evaluated_results.csv"))):
            for r in csv.DictReader(f.open(encoding="utf-8")):
                if r["prompt_id"] in rows:
                    raise SystemExit("duplicate " + r["prompt_id"])
                rows[r["prompt_id"]] = r
    return rows


ap = argparse.ArgumentParser()
ap.add_argument("--test", nargs="+", required=True)
ap.add_argument("--reference", nargs="+", required=True)
ap.add_argument("--out", required=True)
a = ap.parse_args()
t, r = load(a.test), load(a.reference)
diffs = [{"prompt_id": k, "field": f, "test": t[k][f], "reference": r[k][f]}
         for k in sorted(set(t) & set(r)) for f in FIELDS if t[k][f] != r[k][f]]
res = {"pass": not diffs and set(t) == set(r), "test_rows": len(t), "reference_rows": len(r),
       "only_test": sorted(set(t) - set(r)), "only_reference": sorted(set(r) - set(t)), "differences": diffs}
Path(a.out).write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({k: (v if not isinstance(v, list) else len(v)) for k, v in res.items()}))
raise SystemExit(0 if res["pass"] else 3)
