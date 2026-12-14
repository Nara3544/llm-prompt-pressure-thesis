"""Create generation_32k.py from the frozen generation.py (SHA256 d5789e32...) by changing only the two
fixed budget values (DEC-0068). Every replacement must match exactly once; otherwise abort."""
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "outputs/lfm_pc_4060ti/bundle/generation.py"
DST = Path(__file__).resolve().parent / "generation_32k.py"
EXPECTED_SRC = "d5789e325a89fac23ddb50983d157ffe5d2f18486ff0c7dd812a42cd9df0ba63"
MAX_NEW, CONTEXT = 32768, 36864

text = SRC.read_bytes()
if hashlib.sha256(text).hexdigest() != EXPECTED_SRC:
    sys.exit("frozen generation.py differs")
text = text.decode("utf-8")
replacements = [
    ('"""Registered local LFM budget-v2 calibration; accepted native adapter unchanged.',
     '"""DEC-0068 truncation re-generation: frozen generation.py with only max_new_tokens 6144->32768 and\n'
     'context_limit 8192->36864 changed; accepted native adapter unchanged.'),
    ('"context_limit": 8192, "device": "cuda"', f'"context_limit": {CONTEXT}, "device": "cuda"'),
    ('{"do_sample": False, "seed": 0, "max_new_tokens": 6144}', f'{{"do_sample": False, "seed": 0, "max_new_tokens": {MAX_NEW}}}'),
    ('default=Path(__file__).resolve().parents[2] / "docs/research_log.md"', 'default=Path(__file__).resolve().parents[2] / "docs/research_log.md"'),
]
for old, new in replacements:
    if text.count(old) != 1:
        sys.exit("replacement target not unique: " + old[:60])
    text = text.replace(old, new)
DST.write_text(text, encoding="utf-8", newline="\n")
print(DST, hashlib.sha256(DST.read_bytes()).hexdigest())
