"""Hash-pinned reuse of inert, accepted environment/process/archive helpers.

No old file is edited or imported via its original module name. The bound ZIP
contains only these needed shared sources, not a second copy of the old kit.
"""
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PINS = json.loads((HERE / 'reference_pins.json').read_text(encoding='utf-8'))
PREFIX = 'tools/lfm_colab_nomount_probe_v1/'


def load(name):
    path = ROOT / (PREFIX + name + '.py')
    if hashlib.sha256(path.read_bytes()).hexdigest() != PINS[PREFIX + name + '.py']:
        raise ValueError('Frozen shared reference changed: ' + name)
    spec = importlib.util.spec_from_file_location('_pilot_shared_' + name, path)
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    try:
        sys.dont_write_bytecode = True
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


RUNTIME = Path('/content/lfm_colab_pilot')
STATE = Path('/content/lfm_colab_pilot_state')
CONFIG = 'configs/colab/lfm_colab_pilot_v1/config.json'
INPUTS = 'configs/colab/lfm_colab_pilot_v1/inputs.jsonl'
PROTOCOL = 'lfm_colab_pilot_v1'
GEN_SHA = 'd5789e325a89fac23ddb50983d157ffe5d2f18486ff0c7dd812a42cd9df0ba63'
INPUT_SHA = '65c9390817c399aa99f046a03c57f3eeed1e6be778c0ed8e3c8ed01b86684aaf'
WHEEL_SHA = 'd7f007736f67749ae9490c4f8cb5d30b452ae2d68c8675e50ba8d63ea7feb107'
WHEEL_URL = 'https://files.pythonhosted.org/packages/d8/43/81355710a4c84e9420e11a86d41a5364deb561f2ef36dfdf254a07371bbb/transformers-5.15.0-py3-none-any.whl'


def registration_sections(text, experiment_id, setup_id):
    """Select each exact entry once, never a prefix or a second same-ID entry."""
    def section(entry_id):
        if not re.fullmatch(r'(?:EXP|SETUP)-\d{4}', entry_id or ''):
            raise ValueError('Invalid registration entry ID')
        headings=list(re.finditer(r'(?m)^### '+re.escape(entry_id)+r'(?=[ \t\r\n]|$)[^\r\n]*', text))
        if len(headings)!=1:
            raise ValueError('Registration entry must occur exactly once: '+entry_id)
        start=headings[0].start(); tail=text[headings[0].end():]
        following=re.search(r'(?m)^### (?:EXP|SETUP|DEC|DATA)-\d{4}(?=[ \t\r\n]|$)',tail)
        end=headings[0].end()+(following.start() if following else len(tail))
        return text[start:end]
    return section(setup_id),section(experiment_id)


def validate_registration(text, experiment_id, setup_id, *, config_sha256,
                          inputs_sha256, review_sha256, chunk_size, chunk_wall_seconds):
    """One dedicated physical line per field, exact complete value, no duplicates.

    Canonical syntax is ``name: value`` (optional indentation / Markdown bullet).
    Broader name/colon detection counts malformed or duplicate declarations too;
    it does not let an indented conflicting field hide behind one valid line.
    generation.py is a separate non-field presence marker. This is shared by
    the offline binder and runtime plan validation; the frozen generator is inert
    here and remains byte-identical with its original registration gate.
    """
    setup,exp=registration_sections(text,experiment_id,setup_id)
    expected={'calibration_config_sha256':config_sha256,
              'calibration_inputs_sha256':inputs_sha256,
              'pilot_protocol':PROTOCOL,'chunk_size':str(chunk_size),
              'chunk_wall_seconds':str(chunk_wall_seconds),
              'independent_review_sha256':review_sha256}
    declarations={name:[] for name in expected}
    for line in exp.splitlines():
        match=re.fullmatch(r'[ \t]*(?:-[ \t]+)?([A-Za-z0-9_]+)[ \t]*:[ \t]*(.*)',line)
        if match and match[1] in declarations:
            declarations[match[1]].append(line)
    for name,value in expected.items():
        lines=declarations[name]
        if len(lines)!=1:
            raise ValueError('Registration field must occur exactly once: '+name)
        if not re.fullmatch(r'[ \t]*(?:-[ \t]+)?'+re.escape(name)+': '+re.escape(value),lines[0]):
            raise ValueError('Registration field value/syntax differs: '+name)
    if not re.search(r'(?<![\w.])generation\.py(?![\w.])',exp):
        raise ValueError('Registration generation.py presence marker absent')
    return setup,exp
