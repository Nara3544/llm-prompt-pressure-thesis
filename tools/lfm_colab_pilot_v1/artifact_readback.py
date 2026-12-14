"""Read saved pilot probe artifacts only; no model or code execution."""
import argparse
import json
from pathlib import Path
import generation as g


def validate_layout(output, rows, count):
    """Only quiescent, completely committed prefixes may resume.

    Incomplete journals, orphan prompt directories, locks, errors and temporary
    files are evidence of interruption, never invitations to reconstruct rows.
    """
    expected = {'manifest.json', 'status.json', 'results.jsonl', 'events.jsonl',
                'adapter_identity.json', 'chat_template.json'}
    for row in rows[:count]:
        expected.update('prompts/' + g.prompt_stem(row) + '/' + name
                        for name in ('prepared.json', 'hidden.json', 'hidden.npy', 'tokens.json'))
    actual = {p.relative_to(output).as_posix() for p in output.rglob('*') if p.is_file()}
    if actual != expected or any(p.is_symlink() for p in output.rglob('*')):
        raise ValueError('Uncommitted/orphan/unknown saved artifacts or lock; refuse resume')
    from pathlib import PurePosixPath
    dirs = {str(parent) for name in expected for parent in PurePosixPath(name).parents if str(parent) != '.'}
    if {p.relative_to(output).as_posix() for p in output.rglob('*') if p.is_dir()} != dirs:
        raise ValueError('Orphan prompt directory; refuse resume')
    events = g.read_jsonl(output / 'events.jsonl')
    journal = [(e['stage'], e.get('prompt_id')) for e in events if e.get('stage') in ('prompt_started', 'prompt_completed')]
    wanted = [(stage, row['prompt_id']) for row in rows[:count] for stage in ('prompt_started', 'prompt_completed')]
    if journal != wanted:
        raise ValueError('Incomplete/duplicate/out-of-order prompt journal; refuse resume')


def validate(output, inputs, count):
    import numpy as np
    output = Path(output)
    rows = g.read_jsonl(inputs)
    expected = [row['prompt_id'] for row in rows]
    validate_layout(output, rows, count)
    if len(expected) != 120 or len(set(expected)) != 120: raise ValueError('120 unique input identities required')
    completed = g.verify_completed(output, rows)
    by_input = {row['prompt_id']: row for row in rows}
    if type(count) is not int or not 1 <= count <= 120 or list(completed) != expected[:count]: raise ValueError('Probe does not have the exact completed prefix')
    status = json.loads((output / 'status.json').read_text(encoding='utf-8'))
    if status.get('status') != ('partial' if count < 120 else 'completed') or status.get('completed_prompts') != count: raise ValueError('Probe saved stage status differs')
    import hashlib
    template = json.loads((output / 'chat_template.json').read_text(encoding='utf-8'))
    identity = json.loads((output / 'adapter_identity.json').read_text(encoding='utf-8'))
    if hashlib.sha256(template['template'].encode()).hexdigest() != template['sha256'] or identity['template_sha256'] != template['sha256']:
        raise ValueError('Saved template identity differs')
    checked = []
    for pid in expected[:count]:
        row = completed[pid]
        path = output / row['hidden_path']
        vector = np.load(path, allow_pickle=False)
        if vector.shape != (2048,) or vector.dtype != np.float32 or not np.isfinite(vector).all(): raise ValueError('Hidden shape/dtype/finiteness differs')
        folder = path.parent
        prepared = json.loads((folder / 'prepared.json').read_text(encoding='utf-8'))
        hidden = json.loads((folder / 'hidden.json').read_text(encoding='utf-8'))
        capture = json.loads((folder / 'tokens.json').read_text(encoding='utf-8'))
        if prepared['input_row_sha256'] != row['input_row_sha256'] or row['input_row_sha256'] != g.digest(by_input[pid]): raise ValueError('Prepared/input/result row seals differ')
        if row['hidden_shape'] != hidden['shape'] or hidden['shape'] != [2048] or row['hidden_dtype'] != hidden['dtype'] or hidden['dtype'] != 'float32' or hidden['sha256'] != row['hidden_sha256']: raise ValueError('Hidden metadata shape/dtype/hash differs')
        if prepared['input_tokens'] != row['input_tokens'] or len(prepared['input_token_ids']) != row['input_tokens']: raise ValueError('Prepared input count differs')
        if prepared.get('template_sha256') != template['sha256'] or not prepared.get('reasoning_prefix_open') or prepared.get('input_truncated') is not False:
            raise ValueError('Prepared template/thinking/truncation differs')
        pdigest = g.digest({k:v for k,v in prepared.items() if k != 'input_row_sha256'})
        if capture['prepared_sha256'] != pdigest or hidden['prepared_sha256'] != pdigest or capture['capture_sha256'] != g.digest(capture['capture']): raise ValueError('Saved stage seals differ')
        sequences = capture['capture']['backend_sequences']
        if len(sequences) != 1 or sequences[0][:row['input_tokens']] != prepared['input_token_ids'] or len(sequences[0]) - row['input_tokens'] != row['output_tokens']: raise ValueError('Input/output token prefix or counts differ')
        if hidden['module'] != 'model.embedding_norm' or hidden['timing'] != 'input_end_before_generation' or hidden['position'] != row['input_tokens'] - 1: raise ValueError('Hidden measurement position differs')
        checked.append({key: row[key] for key in ('prompt_id', 'input_tokens', 'output_tokens', 'generation_seconds',
                        'tokens_per_second', 'finish_reason', 'extraction_status', 'hidden_shape', 'hidden_dtype',
                        'hidden_sha256', 'peak_cuda_allocated_bytes', 'peak_cuda_reserved_bytes')})
    return {'rows': count, 'row_input_hidden_token_seals': 'verified', 'hidden_finite_fp32_2048': True,
            'results': checked, 'model_calls': 0, 'generated_code_execution': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--inputs', required=True, type=Path)
    parser.add_argument('--count', required=True, type=int)
    args = parser.parse_args()
    print(json.dumps(validate(args.output, args.inputs, args.count), ensure_ascii=False, allow_nan=False))
