"""Read saved two-input probe artifacts only; no model or code execution."""
import argparse
import json
from pathlib import Path
import generation as g


def validate(output, inputs, count):
    import numpy as np
    output = Path(output)
    rows = g.read_jsonl(inputs)
    expected = ['HumanEval/152/N/A', 'Mbpp/581/N/A']
    if [row['prompt_id'] for row in rows] != expected: raise ValueError('Wrong probe input identities')
    completed = g.verify_completed(output, rows)
    by_input = {row['prompt_id']: row for row in rows}
    if count not in (1, 2) or list(completed) != expected[:count]: raise ValueError('Probe does not have the exact completed prefix')
    status = json.loads((output / 'status.json').read_text())
    if status.get('status') != ('partial' if count == 1 else 'completed') or status.get('completed_prompts') != count: raise ValueError('Probe saved stage status differs')
    checked = []
    for pid in expected[:count]:
        row = completed[pid]
        path = output / row['hidden_path']
        vector = np.load(path, allow_pickle=False)
        if vector.shape != (2048,) or vector.dtype != np.float32 or not np.isfinite(vector).all(): raise ValueError('Hidden shape/dtype/finiteness differs')
        folder = path.parent
        prepared = json.loads((folder / 'prepared.json').read_text())
        hidden = json.loads((folder / 'hidden.json').read_text())
        capture = json.loads((folder / 'tokens.json').read_text())
        if prepared['input_row_sha256'] != row['input_row_sha256'] or row['input_row_sha256'] != g.digest(by_input[pid]): raise ValueError('Prepared/input/result row seals differ')
        if row['hidden_shape'] != hidden['shape'] or hidden['shape'] != [2048] or row['hidden_dtype'] != hidden['dtype'] or hidden['dtype'] != 'float32' or hidden['sha256'] != row['hidden_sha256']: raise ValueError('Hidden metadata shape/dtype/hash differs')
        if prepared['input_tokens'] != row['input_tokens'] or len(prepared['input_token_ids']) != row['input_tokens']: raise ValueError('Prepared input count differs')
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
    parser.add_argument('--count', required=True, type=int, choices=[1, 2])
    args = parser.parse_args()
    print(json.dumps(validate(args.output, args.inputs, args.count), ensure_ascii=False, allow_nan=False))
