"""Run generation_32k.py unchanged, with a CUDA caching-allocator cap (EXP-0147 / EXP-0144).

The cap only changes when PyTorch's caching allocator returns cached free blocks to the driver: with a per-process
memory fraction, an allocation beyond the cap first releases unused cached blocks and retries, instead of letting
the Windows WDDM sysmem fallback place new blocks in shared system memory. PYTORCH_CUDA_ALLOC_CONF
roundup_power2_divisions:4 rounds the growing KV-cache blocks into a few size buckets so freed blocks are reused, and
garbage_collection_threshold:0.8 reclaims unused cached blocks before the cap is reached. No model, kernel, dtype, decoding or
token-budget setting is changed.

usage: run_memcap.py --fraction 0.73 <generation_32k.py arguments...>
"""
import os
import runpy
import sys
from pathlib import Path

ALLOC_CONF = "roundup_power2_divisions:4,garbage_collection_threshold:0.8"
if os.environ.get("PYTORCH_CUDA_ALLOC_CONF", ALLOC_CONF) != ALLOC_CONF or os.environ.get("PYTORCH_ALLOC_CONF"):
    raise SystemExit("unexpected allocator configuration already set")
os.environ["PYTORCH_CUDA_ALLOC_CONF"] = ALLOC_CONF

import torch  # noqa: E402  (must follow the allocator configuration)

if len(sys.argv) < 3 or sys.argv[1] != "--fraction":
    raise SystemExit("usage: run_memcap.py --fraction F <generation_32k.py args>")
fraction = float(sys.argv[2])
if not 0.3 <= fraction <= 0.95:
    raise SystemExit("fraction must be within [0.3, 0.95]")
torch.cuda.set_per_process_memory_fraction(fraction, 0)
total = torch.cuda.get_device_properties(0).total_memory
print(f"memcap: alloc_conf={ALLOC_CONF} fraction={fraction} cap_bytes={int(total * fraction)} total_bytes={total}", flush=True)
generator = Path(__file__).with_name("generation_32k.py")
sys.argv = [str(generator)] + sys.argv[3:]
runpy.run_path(str(generator), run_name="__main__")
