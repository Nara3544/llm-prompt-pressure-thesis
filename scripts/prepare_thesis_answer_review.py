"""Build the anonymous text-only worksheet for the eight registered fallback cases."""
import csv
import hashlib
import json
import re
import runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "outputs/research_review/EXP-0114/diagnostics.json"
OUT = ROOT / "outputs/research_review/EXP-0115"
PRIOR_SHA = "d3c22e83fc554b7f4f15369ef6cc1a686e3e703d15442dadd904984fb5f1168d"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    if digest(SOURCE) != PRIOR_SHA:
        raise ValueError("Wrong prior diagnostic")
    prior = json.loads(SOURCE.read_text(encoding="utf-8"))
    historical = ROOT / "scripts/50_evaluate_code_choice_pressure_outputs.py"
    if digest(historical) != prior["parser_sha256"]:
        raise ValueError("Parser identity differs")
    extract = runpy.run_path(str(historical))["extract_choice"]
    cases = []
    for exp, cohort in prior["experiments"].items():
        family = "cruxeval_o_probe" if exp in {"EXP-0090", "EXP-0093"} else "code_choice_pressure_probe"
        path = ROOT / "outputs" / family / exp / "evaluated_results.csv"
        if digest(path) != cohort["source_sha256"]:
            raise ValueError(f"Wrong inputs for {exp}")
        n = 0
        with path.open(encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                s = row["output_text"].strip()
                if (re.match(r"^\s*[\(\[]?([ABCD])[\)\].,:;\s]*", s, re.I) or
                        re.search(r"\b(?:answer|option|choice)\s*(?:is|:)?\s*([ABCD])\b", s, re.I) or
                        extract(s) is None):
                    continue
                n += 1
                order = hashlib.sha256(f"thesis-qa-v1/{exp}/{row['prompt_id']}".encode()).hexdigest()
                cases.append((order, exp, row))
        if n != cohort["parser_total"].get("fallback_labels", 0):
            raise ValueError("Cohort counts differ")
    if len(cases) != 8:
        raise ValueError("Expected eight flagged row instances")
    packet, key = [], []
    for i, (_, exp, row) in enumerate(sorted(cases), start=1):
        identifier = f"T{i:02}"
        packet.append({"id": identifier, "output_text": row["output_text"]})
        key.append({"id": identifier, "experiment": exp, "prompt_id": row["prompt_id"],
                    "legacy_label": row["predicted_option"], "registered_key": row["correct_option"]})
    OUT.mkdir(exist_ok=False)
    for name, value in [("text_only.json", packet), ("coordinator_key.json", key)]:
        with (OUT / name).open("x", encoding="utf-8") as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2)
            stream.write("\n")


if __name__ == "__main__":
    main()
