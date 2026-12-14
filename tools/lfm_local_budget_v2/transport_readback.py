"""Verify approved Drive transport bytes from authenticated references on stdin."""
import hashlib
import json
import os
from pathlib import Path
import sys
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
EXPECTED = {
    'EXP-0122_launch.zip': (999868, '969aa2d9b9f2fe4eb7d9c5823de75ddbb7ce3a4739467861f196c7976b1d1d8a'),
    'EXP-0122_colab.ipynb': (12060, '427a2aea24f9d033fe928001908fde88b87896707c962ef7c12e7bc8169da431'),
}

def main():
    request = json.loads(sys.stdin.readline())
    if set(request) != set(EXPECTED):
        raise ValueError('Exactly the two approved file references are required')
    output = ROOT / 'outputs/coordination/lfm_colab_budget_probe_v1/transport_readback'
    output.mkdir(parents=True, exist_ok=True)
    receipt = {}
    for name, url in request.items():
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme != 'https' or not (parsed.hostname or '').endswith('.oaiusercontent.com'):
            raise ValueError('Expected authenticated connector file reference')
        with urllib.request.urlopen(url, timeout=45) as response:
            raw = response.read(2 * 1024 * 1024 + 1)
        size, expected_sha = EXPECTED[name]
        actual_sha = hashlib.sha256(raw).hexdigest()
        if len(raw) != size or actual_sha != expected_sha:
            raise ValueError('Transport bytes differ: ' + name)
        target = output / name
        if target.exists():
            if target.read_bytes() != raw:
                raise ValueError('Prior local readback differs')
        else:
            with target.open('xb') as stream:
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
        receipt[name] = {'bytes': len(raw), 'sha256': actual_sha, 'matches_frozen': True}
    (output / 'receipt.json').write_text(json.dumps(receipt, sort_keys=True, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(receipt))

if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        # Authenticated URLs are never echoed, including on transport failures.
        print(json.dumps({'status': 'failed', 'error_type': type(error).__name__}))
        raise SystemExit(1)
