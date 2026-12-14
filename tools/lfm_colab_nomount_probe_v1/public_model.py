"""Acquire only twelve publicly pinned files; no model/tokenizer construction.

Run only in the registered Colab acquisition stage. Never reads a Hugging Face
token, queries a mutable branch, installs code, or silently replaces a partial.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import urllib.request

REVISION = '40ebe0aa6662c9d40389c2f5d565b6a2c6aebacd'
NAMES = {'LICENSE', 'README.md', 'chat_template.jinja', 'config.json',
         'configuration_lfm3.py', 'generation_config.json', 'lfm3_conv.py',
         'model.safetensors', 'modeling_lfm3.py', 'special_tokens_map.json',
         'tokenizer.json', 'tokenizer_config.json'}


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''): h.update(block)
    return h.hexdigest()


def validate_inventory(value):
    if value.get('model_id') != 'LiquidAI/LFM3-1.7B' or value.get('revision') != REVISION:
        raise ValueError('Only the accepted exact public model revision is allowed')
    files = value['verified_files']
    if set(files) != NAMES: raise ValueError('Exactly the twelve accepted file names required')
    for name, pin in files.items():
        if pin['source'] != 'https://huggingface.co/LiquidAI/LFM3-1.7B/resolve/' + REVISION + '/' + name:
            raise ValueError('Mutable/unknown public source refused')
        if type(pin['size']) is not int or pin['size'] <= 0 or len(pin['sha256']) != 64 or any(c not in '0123456789abcdef' for c in pin['sha256']):
            raise ValueError('Invalid known byte-size/hash pin')
    return files


class HTTPSOnly(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # HF storage redirects are permitted; the final bytes must match the
        # pre-existing SHA256. Never send credentials or permit HTTP downgrade.
        if not newurl.startswith('https://'): raise ValueError('Non-HTTPS model redirect refused')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def acquire(inventory, destination, opener=None):
    files = validate_inventory(inventory)
    destination = Path(destination)
    if destination.exists() and (destination.is_symlink() or any(p.name not in NAMES for p in destination.iterdir())):
        raise ValueError('Unexpected/partial public model cache; no automatic adoption')
    destination.mkdir(parents=True, exist_ok=True)
    opener = opener or urllib.request.build_opener(urllib.request.ProxyHandler({}), HTTPSOnly())
    records = {}
    for name, pin in files.items():
        path = destination / name
        if path.exists():
            if path.is_symlink() or not path.is_file() or path.stat().st_size != pin['size'] or sha(path) != pin['sha256']:
                raise ValueError('Existing public file differs; no replacement: ' + name)
            reused = True
        else:
            partial = destination / (name + '.partial')
            size = 0; h = hashlib.sha256()
            request = urllib.request.Request(pin['source'], headers={'User-Agent': 'lfm-fixed-public-probe/1'})
            # No retry: interruptions leave evidence and prohibit next stages.
            with opener.open(request, timeout=30) as response, partial.open('xb') as stream:
                if getattr(response, 'status', 200) != 200: raise ValueError('Public artifact HTTP status differs')
                for block in iter(lambda: response.read(1024 * 1024), b''):
                    size += len(block)
                    if size > pin['size']: raise ValueError('Public artifact exceeds fixed size')
                    h.update(block); stream.write(block)
                stream.flush(); os.fsync(stream.fileno())
            if size != pin['size'] or h.hexdigest() != pin['sha256']:
                raise ValueError('Downloaded public artifact size/hash differs: ' + name)
            os.replace(partial, path); reused = False
        if sha(path) != pin['sha256']: raise ValueError('Public file readback differs')
        records[name] = {'source': pin['source'], 'bytes': pin['size'], 'sha256': pin['sha256'],
                         'cached': str(path), 'reused_verified_public_bytes': reused}
    return {'model_id': inventory['model_id'], 'revision': REVISION, 'verified_files': records,
            'public_unauthenticated': True, 'mutable_api_query': False, 'model_calls': 0}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inventory', required=True, type=Path)
    parser.add_argument('--destination', required=True, type=Path)
    parser.add_argument('--receipt', required=True, type=Path)
    parser.add_argument('--run', action='store_true', required=True)
    args = parser.parse_args()
    if args.receipt.exists(): raise ValueError('Acquisition receipt exists; no automatic repeat')
    result = acquire(json.loads(args.inventory.read_text(encoding='utf-8')), args.destination)
    with args.receipt.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, ensure_ascii=False, sort_keys=True); stream.write('\n'); stream.flush(); os.fsync(stream.fileno())
