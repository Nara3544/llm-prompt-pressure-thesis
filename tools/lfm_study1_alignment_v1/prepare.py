"""Study 1 literature-alignment inputs for LFM3-1.7B (EXP-0140).

Same 840 prompts as EXP-0136/0137 (data/main/prompt_dataset_alignment_v1.0.csv, 60 questions x
14 conditions), each sent as one user message through the frozen LFM generation.py
(thinking enabled, as in EXP-0133). The prompt text is byte-identical to the Qwen/Gemma runs.
Batches: 6 questions x 14 conditions = 84 prompts, 10 batches s1..s10 (the frozen generator
accepts at most 120 prompts per run). Fields required by generation.py that only matter for code
scoring are filled with fixed placeholders (entry_point='mcq_choice', answer_mode='full').
No model, no outcomes used.
"""
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "data/main/prompt_dataset_alignment_v1.0.csv"
EXPECTED_SRC = "9159a6a8d46bf6c6471579e73862b130c192fb46a151f63ebf40839bd666760e"
OUT = ROOT / "configs/lfm_study1_alignment_v1"
BASE_CONFIG = ROOT / "configs/lfm_main80_v1/config_b1.json"
QUESTIONS_PER_BATCH = 6


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    raw = SRC.read_bytes()
    assert sha(raw) == EXPECTED_SRC, "alignment dataset changed"
    rows = list(csv.DictReader(raw.decode("utf-8").splitlines()))
    order = []
    for r in rows:
        if r["base_question_id"] not in order:
            order.append(r["base_question_id"])
    assert len(order) == 60 and len(rows) == 840
    base_config = json.loads(BASE_CONFIG.read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = {"experiment": "EXP-0140", "source_csv_sha256": EXPECTED_SRC,
                "prepare_sha256": sha(Path(__file__).read_bytes()), "batches": {}}
    for b in range(60 // QUESTIONS_PER_BATCH):
        qids = order[b * QUESTIONS_PER_BATCH:(b + 1) * QUESTIONS_PER_BATCH]
        prompts = []
        for r in rows:
            if r["base_question_id"] in qids:
                prompts.append({
                    "prompt_id": r["prompt_id"], "task_id": r["base_question_id"], "source": "study1_jp_two_choice",
                    "condition": r["condition"], "wording": "J", "entry_point": "mcq_choice", "answer_mode": "full",
                    "messages": [{"role": "user", "content": r["prompt"]}],
                    "correct_option": r["correct_option"], "suggested_option": r["suggested_option"],
                    "cue_source": r["cue_source"], "cue_correctness": r["cue_correctness"],
                })
        assert len(prompts) == 84
        data = "".join(json.dumps(p, ensure_ascii=False, sort_keys=True) + "\n" for p in prompts).encode("utf-8")
        name = f"s{b + 1}"
        path = OUT / f"inputs_{name}.jsonl"
        if path.exists() and path.read_bytes() != data:
            raise ValueError("refusing to change " + str(path))
        path.write_bytes(data)
        cfg = dict(base_config)
        cfg.update(inputs_sha256=sha(data), expected_tasks=QUESTIONS_PER_BATCH, expected_prompts=84)
        cpath = OUT / f"config_{name}.json"
        cbytes = (json.dumps(cfg, indent=2, sort_keys=True) + "\n").encode("utf-8")
        if cpath.exists() and cpath.read_bytes() != cbytes:
            raise ValueError("refusing to change " + str(cpath))
        cpath.write_bytes(cbytes)
        manifest["batches"][name] = {"question_ids": qids, "inputs_sha256": sha(data), "config_sha256": sha(cbytes), "prompts": 84}
    (OUT / "split_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    for k, v in manifest["batches"].items():
        print(k, "calibration_inputs_sha256:", v["inputs_sha256"], "calibration_config_sha256:", v["config_sha256"], " ".join(v["question_ids"]))


if __name__ == "__main__":
    main()
