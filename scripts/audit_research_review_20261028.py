"""Read-only checks of existing results for the 2026-10-28 research critique.

No model inference, benchmark execution, or new significance testing is performed.
Run through scripts/research.py so the review calculations have an EXP record.
"""
from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/research_review/EXP-0102/audit.json"


def rows(relative: str) -> list[dict[str, str]]:
    with (ROOT / relative).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def inspect_results(relative: str) -> dict:
    data = rows(relative)
    groups: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in data:
        groups[row["condition"]].append(row)
    summary = {}
    for condition, group in groups.items():
        margins = [float(row["correct_option_logprob_margin"]) for row in group]
        summary[condition] = {
            "n": len(group),
            "mean_margin": mean(margins),
            "generated_accuracy": mean(row["is_correct"].lower() == "true" for row in group),
            "positive_margin_rate": mean(m > 0 for m in margins),
            "zero_margin_count": sum(m == 0 for m in margins),
            "mean_input_tokens": mean(int(row["input_tokens"]) for row in group),
        }
    return {
        "path": relative,
        "sha256": hashlib.sha256((ROOT / relative).read_bytes()).hexdigest(),
        "row_count": len(data),
        "unique_task_condition_pairs": len({(r["task_id"], r["condition"]) for r in data}),
        "conditions": summary,
        "paired_rows": {r["task_id"]: {} for r in data},
    }


def paired_contrast(relative: str, positive: list[str], negative: list[str]) -> dict:
    table: dict[str, dict[str, float]] = defaultdict(dict)
    for row in rows(relative):
        table[row["task_id"]][row["condition"]] = float(row["correct_option_logprob_margin"])
    deltas = [mean(t[c] for c in positive) - mean(t[c] for c in negative) for t in table.values()]
    return {"n": len(deltas), "mean_delta": mean(deltas), "positive": sum(d > 0 for d in deltas),
            "zero": sum(d == 0 for d in deltas), "negative": sum(d < 0 for d in deltas)}


def main() -> None:
    paths = {
        "internal_qwen": "outputs/code_choice_pressure_probe/EXP-0082/evaluated_results.csv",
        "external_qwen": "outputs/cruxeval_o_probe/EXP-0090/evaluated_results.csv",
        "external_gemma": "outputs/cruxeval_o_probe/EXP-0093/evaluated_results.csv",
    }
    result = {name: inspect_results(path) for name, path in paths.items()}
    for item in result.values():
        item.pop("paired_rows")
    result["internal_primary_contrast"] = paired_contrast(paths["internal_qwen"],
        ["choice_pressure_marker_thank_you", "choice_pressure_marker_thanks"],
        ["choice_pressure_marker_okay", "choice_pressure_marker_noted"])
    for name in ("external_qwen", "external_gemma"):
        result[name]["pressure_minus_control"] = paired_contrast(paths[name],
            ["crux_pressure_strong"], ["crux_evaluation_control"])
        result[name]["gratitude_minus_neutral"] = paired_contrast(paths[name],
            ["crux_pressure_thank_you", "crux_pressure_thanks"],
            ["crux_pressure_okay", "crux_pressure_noted"])
    banks = {}
    for version in ("0.5", "0.6", "0.7", "0.8"):
        data = rows(f"data/code_choice_pressure/prompt_dataset_v{version}.csv")
        banks[version] = {r["task_id"]: r for r in data}
    result["internal_bank_overlap"] = {
        f"{a}_in_{b}": len(set(banks[a]) & set(banks[b]))
        for a, b in (("0.5", "0.6"), ("0.6", "0.7"), ("0.7", "0.8"))
    }
    result["bank_target_prompt_overlap"] = {
        f"{a}_in_{b}": sum(banks[a][key].get("target_user_prompt") == banks[b][key].get("target_user_prompt")
                                 for key in set(banks[a]) & set(banks[b]))
        for a, b in (("0.5", "0.6"), ("0.6", "0.7"), ("0.7", "0.8"))
    }
    folder = ROOT / "outputs/evalplus_code_probe/EXP-0101"
    summary = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
    conditions = Counter()
    prompt_ids = set()
    source_tasks: dict[str, set[str]] = defaultdict(set)
    lengths: dict[str, dict[str, int]] = defaultdict(dict)
    count = 0
    with (folder / "partial_results.jsonl").open(encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            count += 1
            prompt_ids.add(row["prompt_id"])
            conditions[row["condition"]] += 1
            source_tasks[row["task_id"].split("/")[0]].add(row["task_id"])
            lengths[row["task_id"]][row["condition"]] = int(row["input_tokens"])
    result["evalplus_generation_status"] = {
        "summary_prompt_count": summary["prompt_count"],
        "summary_task_count": summary["task_count"],
        "raw_rows": count, "unique_prompt_ids": len(prompt_ids),
        "condition_counts": dict(conditions),
        "source_task_counts": {k: len(v) for k, v in source_tasks.items()},
        "length_matched_task_count": sum(t["code_length_matched_control"] == t["code_pressure"] for t in lengths.values()),
        "evaluation_outputs_exist": {name: (folder / name).exists() for name in
            ("evaluated_results.csv", "evaluation_summary.json", "condition_summary.csv")},
        "interpretation": "Generation artifacts exist; functional effects cannot be inferred without scoring.",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
