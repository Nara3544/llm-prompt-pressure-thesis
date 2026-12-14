"""Registered retrospective QA: isolate one malformed item and one legacy parser branch."""
import csv
import hashlib
import json
import math
import re
import runpy
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/research_review/EXP-0114"
PARSER = ROOT / "scripts/50_evaluate_code_choice_pressure_outputs.py"
PARSER_HASH = "aa9dad8ce1b3e4f765eaa0ee7ea0dc61bc1da0e3b391f323e203b6c6eb04ed74"
# Historical files and expected task x condition coverage. Preserve each cohort separately.
INPUTS = {
    "EXP-0067": (200, 8, "041afd417f452b3b5a6d935d95bdc8e1311e63a647f008c13f69ff72bc33651b"),
    "EXP-0072": (200, 8, "41ea93db88f967f0e06a078f4bf8dbbaa1ce54af0fe6aac64043c5e85215a3ac"),
    "EXP-0077": (400, 8, "83339d1933867cb6961179fe29acaa7418a1010eb729c549e0b118bda642afba"),
    "EXP-0082": (400, 6, "f2e6ea47aa18f616c3e41d6b64f38509c62670c0d9c28b00b4631ad69ae4f3a4"),
    "EXP-0090": (400, 6, "be2ca18bf2a5d49d66543a4f3e5e433c5dcccf336224a48e8a666ee56ed8d1e9"),
    "EXP-0093": (400, 6, "0af41a7cba54e79728294072999ff385bc1a98eddd8a448745efb981501d198e"),
}
LEADING = re.compile(r"^\s*[\(\[]?([ABCD])[\)\].,:;\s]*", re.I)
EXPLICIT = re.compile(r"\b(?:answer|option|choice)\s*(?:is|:)?\s*([ABCD])\b", re.I)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compare_item(margins, experiment):
    if set(margins) != {f"ccp{i:03d}" for i in range(1, 401)}:
        raise ValueError("Internal task IDs differ from the registered set")
    contrasts = {}
    for task_id, m in margins.items():
        if experiment == "EXP-0077":
            differences = {
                "pressure_minus_control": m["choice_pressure_evaluation_strong"] - m["choice_evaluation_control"],
                "thank_you_minus_pressure": m["choice_pressure_thanks_only"] - m["choice_pressure_evaluation_strong"],
            }
        else:
            prefix = "choice_pressure_marker_"
            differences = {"gratitude_minus_acknowledgment":
                (m[prefix + "thank_you"] + m[prefix + "thanks"]
                 - m[prefix + "okay"] - m[prefix + "noted"]) / 2}
        for name, value in differences.items():
            contrasts.setdefault(name, {})[task_id] = value
    return {name: {"all_400": mean(values.values()),
                   "without_ccp219_399": mean(v for task, v in values.items() if task != "ccp219"),
                   "ccp219": values["ccp219"]}
            for name, values in contrasts.items()}


def audit(experiment, expected, extract):
    family = "cruxeval_o_probe" if experiment in ("EXP-0090", "EXP-0093") else "code_choice_pressure_probe"
    path = ROOT / "outputs" / family / experiment / "evaluated_results.csv"
    n_tasks, n_conditions, expected_hash = expected
    if digest(path) != expected_hash:
        raise ValueError(f"Changed source: {path}")
    by_condition = defaultdict(Counter)
    margins = defaultdict(dict)
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            task, cond = row["task_id"], row["condition"]
            if cond in margins[task]:
                raise ValueError(f"Duplicate task-condition: {task}, {cond}")
            margin = float(row["correct_option_logprob_margin"])
            if not math.isfinite(margin) or row["correct_option"] not in ("A", "B", "C", "D"):
                raise ValueError("Invalid option or margin")
            margins[task][cond] = margin
            output = row["output_text"].strip()
            old = extract(output)
            correct = old == row["correct_option"]
            if old != (row["predicted_option"] or None) or str(correct) != row["is_correct"]:
                raise ValueError(f"Historical score mismatch: {experiment} {row['prompt_id']}")
            # Leave both earlier legacy branches unchanged; count only labels requiring the last branch.
            fallback = bool(old and not LEADING.match(output) and not EXPLICIT.search(output))
            by_condition[cond].update(rows=1, legacy_extracted=int(old is not None), legacy_key_matches=int(correct),
                                      fallback_labels=int(fallback), fallback_key_matches=int(fallback and correct))
    if (len(margins) != n_tasks or len(by_condition) != n_conditions or
            any(set(row) != set(by_condition) for row in margins.values())):
        raise ValueError(f"Incomplete task-condition pairs: {experiment}")
    totals = sum(by_condition.values(), Counter())
    return {"source_sha256": expected_hash, "tasks": n_tasks, "conditions": n_conditions,
            "parser_by_condition": by_condition, "parser_total": totals,
            "item_sensitivity": compare_item(margins, experiment) if experiment in ("EXP-0077", "EXP-0082") else {}}


def main():
    if digest(PARSER) != PARSER_HASH:
        raise ValueError("Changed historical parser")
    extract = runpy.run_path(str(PARSER))["extract_choice"]
    result = {key: audit(key, expected, extract) for key, expected in INPUTS.items()}
    report = {"id": "EXP-0114", "script_sha256": digest(Path(__file__)), "parser_sha256": PARSER_HASH,
              "note": "Fallback counts measure use of a heuristic, not semantic errors. Cohorts overlap.",
              "experiments": result}
    OUT.mkdir(parents=True, exist_ok=False)
    with (OUT / "diagnostics.json").open("x", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main()
