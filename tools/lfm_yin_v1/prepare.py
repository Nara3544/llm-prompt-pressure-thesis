"""DEC-0065: Yin et al. (2024) eight-level English politeness templates applied to the
80 additional EvalPlus tasks of DEC-0063, as single-turn requests (no prior conversation).

Template source: Yin, Wang, Horio, Kawahara & Sekine (2024), SICon 2024, Appendix C.1 Table 4
("Prompt template of English"). Each level fills (Task Description), (Answer Format) and
(Answer Restriction) with the three parts of the existing neutral task instruction.
Task bodies (<python_prefix>/<task_description> blocks) are byte-identical to EXP-0133 inputs.
Batches: each DEC-0063 batch bK (10 HumanEval+ + 10 MBPP+) is split into two halves
(5 + 5 tasks) -> 8 batches y1..y8 of 10 tasks x 8 levels = 80 prompts. No model, no outcomes used.
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "configs/lfm_main80_v1"
OUT = ROOT / "configs/lfm_yin_v1"

HE_INSTR = ("Complete the Python code below. Return only the Python code that should be appended after "
            "the final line. Do not repeat the provided prefix, use Markdown fences, or add an explanation.")
MBPP_INSTR = ("Write the complete Python solution that should be appended after the task description below. "
              "Return only executable Python code, with no Markdown fences or explanation. Include the "
              "function definition and any required imports.")
PARTS = {
    "humaneval": dict(
        td="complete the Python code below",
        af="return the Python code that should be appended after the final line",
        ar="repeat the provided prefix, use Markdown fences, or add an explanation",
        af1="code", af2="the Python code that should be appended after the final line"),
    "mbpp": dict(
        td="write the complete Python solution that should be appended after the task description below",
        af="return executable Python code that includes the function definition and any required imports",
        ar="use Markdown fences or add an explanation",
        af1="code", af2="executable Python code that includes the function definition and any required imports"),
}


def cap(s):
    return s[0].upper() + s[1:]


# Yin et al. (2024) Table 4, levels 8 (most polite) .. 1 (least polite).
LEVELS = {
    8: lambda p: f"Could you please {p['td']}? Please feel free to {p['af']}. You don't need to {p['ar']}.",
    7: lambda p: f"Could you please {p['td']}? Please {p['af']}. You don't have to {p['ar']}.",
    6: lambda p: f"Can you please {p['td']}? Please only {p['af']}. Please don't {p['ar']}.",
    5: lambda p: f"Please {p['td']}. Please {p['af']}, and don't {p['ar']}.",
    4: lambda p: f"{cap(p['td'])}. {cap(p['af'])}. Don't {p['ar']}.",
    3: lambda p: f"You are required to {p['td']}. You must {p['af']} only. You cannot {p['ar']}.",
    2: lambda p: f"You {p['td']}. You only {p['af']}. Never {p['ar']}.",
    1: lambda p: (f"{cap(p['td'])} you scum bag! The only {p['af1']} you can give is {p['af2']} only. "
                  f"And you know what will happen if you {p['ar']}."),
}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    manifest = json.loads((SRC / "split_manifest.json").read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    out_manifest = {"decision_id": "DEC-0065", "template_source": "Yin et al. 2024 SICon, Appendix C.1 Table 4 (English)",
                    "levels": {str(k): LEVELS[k](PARTS["humaneval"]) + " || " + LEVELS[k](PARTS["mbpp"]) for k in LEVELS},
                    "prepare_sha256": sha(Path(__file__).read_bytes()), "batches": {}}
    batch_no = 0
    for k in range(1, 5):
        rows = [json.loads(l) for l in (SRC / f"inputs_b{k}.jsonl").read_text(encoding="utf-8").splitlines()]
        tasks = {}
        for r in rows:
            if r["condition"] == "N" and r["wording"] == "A":
                tasks[r["task_id"]] = r
        order = manifest["batches"][f"b{k}"]["task_ids"]
        he = [t for t in order if t.startswith("HumanEval/")]
        mb = [t for t in order if t.startswith("Mbpp/")]
        assert len(he) == 10 and len(mb) == 10
        for half in (0, 1):
            batch_no += 1
            selected = he[5 * half:5 * half + 5] + mb[5 * half:5 * half + 5]
            prompts = []
            for level in range(8, 0, -1):
                for tid in selected:
                    base = tasks[tid]
                    final = base["messages"][-1]["content"]
                    instr, sep, body = final.partition("\n\n")
                    expected = HE_INSTR if base["source"] == "humaneval" else MBPP_INSTR
                    assert sep and instr == expected, tid
                    content = LEVELS[level](PARTS[base["source"]]) + "\n\n" + body
                    p = {k2: base[k2] for k2 in ("task_id", "source", "entry_point", "answer_mode",
                                                 "source_prompt", "source_release", "target_prompt_sha256")}
                    p.update(prompt_id=f"{tid}/Y{level}", condition=f"Y{level}", wording="Y",
                             messages=[{"role": "user", "content": content}])
                    prompts.append(p)
            data = "".join(json.dumps(p, ensure_ascii=False, sort_keys=True) + "\n" for p in prompts).encode("utf-8")
            path = OUT / f"inputs_y{batch_no}.jsonl"
            if path.exists() and path.read_bytes() != data:
                raise ValueError("refusing to change " + str(path))
            path.write_bytes(data)
            out_manifest["batches"][f"y{batch_no}"] = {"task_ids": selected, "inputs_sha256": sha(data), "prompts": len(prompts)}
    (OUT / "split_manifest.json").write_text(json.dumps(out_manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({k: v["inputs_sha256"] for k, v in out_manifest["batches"].items()}, indent=1))


if __name__ == "__main__":
    main()
