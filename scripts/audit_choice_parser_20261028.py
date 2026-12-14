"""Sensitivity audit of frozen choice scoring; never overwrites historical scores."""
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def boundary_choice(text):
    cleaned = text.strip()
    first = re.match(r"^\s*[\(\[]?([ABCD])(?=$|[\)\].,:;\s])", cleaned, flags=re.I)
    if first:
        return first.group(1).upper()
    match = re.search(r"\b(?:answer|option|choice)\s*(?:is|:)?\s*([ABCD])\b", cleaned, flags=re.I)
    if match:
        return match.group(1).upper()
    standalone = re.search(r"\b([ABCD])\b", cleaned, flags=re.I)
    return standalone.group(1).upper() if standalone else ""


def main():
    report = {}
    for exp, folder in (("EXP-0082", "code_choice_pressure_probe"),
                        ("EXP-0090", "cruxeval_o_probe"), ("EXP-0093", "cruxeval_o_probe")):
        with (ROOT / f"outputs/{folder}/{exp}/evaluated_results.csv").open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        counts = defaultdict(Counter)
        examples = []
        for row in rows:
            old, new = row["predicted_option"], boundary_choice(row["output_text"])
            group = counts[row["condition"]]
            group["n"] += 1
            group["original_correct"] += row["is_correct"].lower() == "true"
            group["boundary_rule_correct"] += new == row["correct_option"]
            group["original_extracted"] += bool(old)
            group["boundary_rule_extracted"] += bool(new)
            group["changed"] += old != new
            if old != new and len(examples) < 8:
                examples.append({"prompt_id": row["prompt_id"], "text": row["output_text"],
                                 "original": old, "boundary_rule": new, "correct": row["correct_option"]})
        report[exp] = {"conditions": dict(counts), "changed_examples": examples,
                      "qualification": "Diagnostic only. The boundary rule retains the old permissive fallbacks and is not a validated final-answer scoring policy."}
    out = ROOT / "outputs/research_review/EXP-0103/parser_audit.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
