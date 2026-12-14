"""Collect an authenticated research-artifact reference; never execute its content."""
import hashlib
import json
from pathlib import Path
import sys
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[2]

def main():
    item = json.loads(sys.stdin.readline())
    url = urllib.parse.urlparse(item['url'])
    target = (ROOT / item['output']).resolve()
    if url.scheme != 'https' or not (url.hostname or '').endswith('.oaiusercontent.com'):
        raise ValueError('Authenticated connector reference required')
    if not target.is_relative_to(ROOT / 'outputs') or target.exists():
        raise ValueError('Fresh output under research outputs required')
    expected = int(item['bytes'])
    maximum = int(item.get('max_bytes', 20 * 1024 * 1024))
    if not 0 < maximum <= 32 * 1024 * 1024 or not 0 < expected <= maximum:
        raise ValueError('Artifact size outside collection bound')
    expected_sha = item.get('sha256')
    if maximum > 20 * 1024 * 1024 and not (
        isinstance(expected_sha, str) and len(expected_sha) == 64
        and all(c in '0123456789abcdef' for c in expected_sha)
    ):
        raise ValueError('Larger readback requires an independently retained SHA256')
    with urllib.request.urlopen(item['url'], timeout=45) as response:
        raw = response.read(expected + 1)
    if len(raw) != expected:
        raise ValueError('Artifact size differs from connector metadata')
    actual_sha = hashlib.sha256(raw).hexdigest()
    if expected_sha is not None and actual_sha != expected_sha:
        raise ValueError('Artifact SHA256 differs from independently retained bytes')
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open('xb') as stream:
        stream.write(raw)
    report = {'path': str(target), 'bytes': len(raw), 'sha256': actual_sha}
    target.with_suffix(target.suffix + '.receipt.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report))

if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print(json.dumps({'status': 'failed', 'error_type': type(error).__name__}))
        raise SystemExit(1)
