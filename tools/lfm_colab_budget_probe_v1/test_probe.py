"""Offline source, gate and synthetic recovery checks; no Colab/ML/network."""
from contextlib import nullcontext
import ast
import copy
import json
from pathlib import Path
import signal
import tempfile
import unittest
from unittest import mock

import build
import controller as c
import artifact_readback as readback
import generation as g

HERE = Path(__file__).resolve().parent


def temporary():
    item = tempfile.TemporaryDirectory(prefix='fixture-', dir=HERE)
    if not Path(item.name).resolve().is_relative_to(HERE): raise ValueError('Fixture escaped owned directory')
    return item


def extract(payload, root):
    for name, raw in payload.items():
        path = root / name; path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(raw)


class ProbeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload, cls.config, cls.plan = build.assemble()

    def test_fixed_two_inputs_linux55_and_byte_identical_generator(self):
        self.assertEqual(self.config['expected_tasks'], 2)
        self.assertEqual(self.config['expected_prompts'], 2)
        self.assertEqual(self.config['generation'], {'do_sample': False, 'seed': 0, 'max_new_tokens': 6144})
        self.assertEqual(self.config['model']['context_limit'], 8192)
        self.assertEqual(len(self.config['model']['package_versions']), 55)
        self.assertEqual(build.sha(self.payload['tools/lfm_colab_budget_probe_v1/generation.py']), build.GEN_SHA)
        inputs = [json.loads(line) for line in self.payload[build.INPUTS].decode().splitlines()]
        self.assertEqual(inputs, build.source_inputs())
        self.assertEqual([row['prompt_id'] for row in inputs], c.PROMPTS)

    def test_unregistered_bundle_verifies_but_execution_gate_refuses(self):
        with temporary() as tmp:
            root = Path(tmp); extract(self.payload, root)
            self.assertFalse(c.verify_bundle(root)['execution_enabled'])
            with self.assertRaisesRegex(ValueError, 'UNREGISTERED'):
                c.validate_plan(root, 'EXP-9001')

    def test_tampered_member_and_extra_directory_are_refused(self):
        with temporary() as tmp:
            root = Path(tmp); extract(self.payload, root)
            (root / 'extra_package').mkdir()
            with self.assertRaisesRegex(ValueError, 'Unregistered directory'): c.verify_bundle(root)
            (root / 'extra_package').rmdir()
            (root / build.INPUTS).write_text('corrupted', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'member differs'): c.verify_bundle(root)

    def test_canonical_bind_markers_and_old_experiment_refusal(self):
        with temporary() as tmp:
            root = Path(tmp); log = root / 'fixture_log.md'
            log.write_text('### SETUP-9001 - artificial setup\n- Status: planned\n\n### EXP-9001 - artificial probe\n'
                           + 'calibration_config_sha256: ' + build.sha(self.payload[build.CONFIG]) + '\n'
                           + 'calibration_inputs_sha256: ' + build.sha(self.payload[build.INPUTS]) + '\ngeneration.py\n', encoding='utf-8')
            payload, _, plan = build.assemble('EXP-9001', 'SETUP-9001', log)
            self.assertTrue(plan['execution_enabled'])
            dest = root / 'bound'; dest.mkdir(); extract(payload, dest)
            actual, _, _ = c.validate_plan(dest, 'EXP-9001')
            self.assertEqual(actual['setup_id'], 'SETUP-9001')
            with self.assertRaisesRegex(ValueError, 'Old experiment'):
                build.assemble('EXP-0113', 'SETUP-9001', log)
            log.write_text('### SETUP-9001\n### EXP-9001\nno hashes\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'missing marker'):
                build.assemble('EXP-9001', 'SETUP-9001', log)

    def test_gpu_contract_explicitly_allows_a100_l4_only(self):
        for name in ('NVIDIA A100-SXM4-40GB', 'NVIDIA A100 80GB PCIe', 'A100-SXM4-80GB', 'NVIDIA L4', 'L4'):
            self.assertTrue(c.gpu_allowed(name), name)
        for name in ('Tesla T4', 'NVIDIA H100', 'CPU', 'RTX 4060 Ti'):
            self.assertFalse(c.gpu_allowed(name), name)

    def test_exact_linux_packages_and_isolation_no_upgrade_fallback(self):
        state = {'python': 'fixture accepted Python', 'prefix': str(c.PYTHON.parent.parent), 'base_prefix': '/usr',
                 'packages': {k.lower().replace('_', '-'): v for k,v in self.config['model']['package_versions'].items()}}
        c.verify_packages(state, self.config, 'fixture accepted Python')
        state['packages']['transformers'] = '9.0.0'
        with self.assertRaisesRegex(ValueError, 'Exact accepted Linux55'): c.verify_packages(state, self.config, 'fixture accepted Python')

    def test_expired_live_marker_refuses_before_child(self):
        with temporary() as tmp:
            root = Path(tmp); side = root / 'side'; side.mkdir()
            c.save(side / 'live_verified.json', {'epoch': 0})
            with mock.patch.object(c, 'invoke', side_effect=AssertionError('No child allowed')):
                with self.assertRaisesRegex(ValueError, 'expired'):
                    c.probe(root, side, root / 'output', {}, {})

    def test_native_actions_refuse_non_linux_before_process(self):
        args = type('Arguments', (), {'root': c.RUNTIME_ROOT})()
        with mock.patch.object(c.platform, 'system', return_value='Windows'), mock.patch.object(c.subprocess, 'Popen', side_effect=AssertionError('No process allowed')):
            with self.assertRaisesRegex(ValueError, 'Only fixed Linux'): c.ensure_context(args)

    def test_notebook_cells_parse_disabled_actions_and_bounded_auth(self):
        notebook = build.notebook('fixture.zip', 'a' * 64)
        code = '\n'.join(''.join(cell['source']) for cell in notebook['cells'] if cell['cell_type'] == 'code')
        for cell in notebook['cells']:
            if cell['cell_type'] == 'code': ast.parse(''.join(cell['source']))
        self.assertIn('timeout_ms=300000', code)
        self.assertIn('runtime.unassign()', code)
        self.assertIn('flush_receipt.json', code)
        self.assertFalse(notebook['metadata']['execution_enabled'])
        for node in ast.walk(ast.parse(code)):
            if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id.startswith('DO_') for t in node.targets):
                self.assertIsInstance(node.value, ast.Constant)
                self.assertIs(node.value.value, False)

    def test_safe_paths_reject_parent_absolute_and_backslash(self):
        for value in ('../x', '/x', 'a/../b', 'C:/x', 'a\\b', 'a//b'):
            with self.assertRaises(ValueError): c.safe_relative(value)

    def test_saved_two_input_readback_and_tampered_token_rejection(self):
        import numpy as np
        with temporary() as tmp:
            root = Path(tmp); output = root / 'synthetic_output'; output.mkdir()
            inputs = root / 'synthetic_inputs.jsonl'; inputs.write_bytes(self.payload[build.INPUTS])
            rows = [json.loads(x) for x in inputs.read_text(encoding='utf-8').splitlines()]
            results = []
            for index, inp in enumerate(rows):
                folder = output / ('prompt' + str(index)); folder.mkdir()
                np.save(folder / 'hidden.npy', np.zeros(2048, dtype=np.float32), allow_pickle=False)
                hidden_sha = g.file_sha(folder / 'hidden.npy')
                prepared = {'input_tokens': 2, 'input_token_ids': [1, 2], 'reasoning_prefix_open': True}
                psha = g.digest(prepared)
                capture = {'backend_sequences': [[1, 2, 42, 124900]], 'generation_seconds': 1.0}
                c.save(folder / 'prepared.json', {'input_row_sha256': g.digest(inp), **prepared})
                c.save(folder / 'tokens.json', {'prepared_sha256': psha, 'capture_sha256': g.digest(capture), 'capture': capture})
                c.save(folder / 'hidden.json', {'prepared_sha256': psha, 'module': 'model.embedding_norm',
                      'timing': 'input_end_before_generation', 'position': 1, 'sha256': hidden_sha, 'shape': [2048], 'dtype': 'float32'})
                row = {'prompt_id': inp['prompt_id'], 'input_row_sha256': g.digest(inp), 'input_tokens': 2, 'output_tokens': 2,
                       'generation_seconds': 1.0, 'tokens_per_second': 2.0, 'finish_reason': 'eos', 'extraction_status': 'extracted',
                       'hidden_path': (folder / 'hidden.npy').relative_to(output).as_posix(), 'hidden_sha256': hidden_sha,
                       'hidden_shape': [2048], 'hidden_dtype': 'float32', 'peak_cuda_allocated_bytes': 1, 'peak_cuda_reserved_bytes': 2}
                row['result_sha256'] = g.digest(row); results.append(row)
            (output / 'results.jsonl').write_text(''.join(g.canonical(x) + '\n' for x in results), encoding='utf-8')
            c.save(output / 'status.json', {'status': 'completed', 'completed_prompts': 2})
            self.assertEqual(readback.validate(output, inputs)['rows'], 2)
            path = output / 'prompt0/tokens.json'; value = c.read(path)
            value['capture']['backend_sequences'][0][0] = 99; value['capture_sha256'] = g.digest(value['capture'])
            path.write_text(g.canonical(value), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'prefix'): readback.validate(output, inputs)

    def test_invoke_success_and_timeout_save_evidence_without_real_process(self):
        with temporary() as tmp:
            side = Path(tmp)
            child = mock.Mock(); child.poll.return_value = 0; child.returncode = 0
            with mock.patch.object(c.subprocess, 'Popen', return_value=child):
                c.invoke(side, 'synthetic_success', ['inert-fixture'], 1)
            self.assertEqual(c.read(side / 'synthetic_success.result.json')['returncode'], 0)
            self.assertTrue(c.read(side / 'synthetic_success.started.json')['argv'] == ['inert-fixture'])
            child = mock.Mock(); state = {'code': None}; child.poll.side_effect = lambda: state['code']
            with mock.patch.object(c.subprocess, 'Popen', return_value=child), mock.patch.object(c.time, 'monotonic', side_effect=[0, 2, 3]), mock.patch.object(c.os, 'killpg', create=True) as kill, mock.patch.object(c.signal, 'SIGKILL', 9, create=True):
                kill.side_effect = lambda pid, sig: state.update(code=-15)
                with self.assertRaises(TimeoutError): c.invoke(side, 'synthetic_timeout', ['inert-fixture'], 1)
            self.assertTrue(kill.called)
            self.assertEqual(c.read(side / 'synthetic_timeout.result.json')['error']['type'], 'TimeoutError')


if __name__ == '__main__': unittest.main(verbosity=2)
