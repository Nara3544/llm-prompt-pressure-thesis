"""Artificial-only no-mount gates, archived seals and refusal checks."""
import ast
import copy
import io
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest import mock
import zipfile

import build
import controller as c
import checkpoint as cp
import public_model as pm
import artifact_readback as rb
import generation as g

HERE = Path(__file__).resolve().parent


def temporary():
    obj = tempfile.TemporaryDirectory(prefix='fixture-', dir=HERE)
    if not Path(obj.name).resolve().is_relative_to(HERE): raise ValueError('Fixture escaped owned directory')
    return obj


def extract(payload, root):
    for name, raw in payload.items():
        target = root / name; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(raw)


def fixture_bound(base):
    payload, _, _ = build.assemble()
    log = base / 'fixture_log.md'
    log.write_text('### SETUP-9001 - artificial\n\n### EXP-9001 - artificial\ncalibration_config_sha256: '
        + build.sha(payload[build.CONFIG]) + '\ncalibration_inputs_sha256: ' + build.sha(payload[build.INPUTS]) + '\ngeneration.py\n', encoding='utf-8')
    payload, config, plan = build.assemble('EXP-9001', 'SETUP-9001', log)
    root = base / 'source'; root.mkdir(); extract(payload, root)
    launch = base / 'launch.zip'
    with zipfile.ZipFile(launch, 'x', zipfile.ZIP_DEFLATED) as archive:
        for name, raw in payload.items(): archive.writestr(name, raw)
    return root, launch, config, plan


def synthetic_output(root, output, count=1):
    import numpy as np
    output.mkdir()
    rows = g.read_jsonl(root / build.INPUTS); config = c.read(root / build.CONFIG)
    c.save(output / 'manifest.json', {'experiment_id': 'EXP-9001', 'config': config, 'input_rows_sha256': g.digest(rows),
        'generation_source_sha256': build.GEN_SHA, 'hostname': 'artificial-host'})
    results = []
    for index, inp in enumerate(rows[:count]):
        folder = output / ('prompt' + str(index)); folder.mkdir()
        np.save(folder / 'hidden.npy', np.zeros(2048, dtype=np.float32), allow_pickle=False)
        hsha = g.file_sha(folder / 'hidden.npy')
        prepared = {'input_tokens': 2, 'input_token_ids': [1, 2], 'reasoning_prefix_open': True}
        psha = g.digest(prepared); capture = {'backend_sequences': [[1, 2, 42, 124900]], 'generation_seconds': 1.0}
        c.save(folder / 'prepared.json', {'input_row_sha256': g.digest(inp), **prepared})
        c.save(folder / 'tokens.json', {'prepared_sha256': psha, 'capture_sha256': g.digest(capture), 'capture': capture})
        c.save(folder / 'hidden.json', {'prepared_sha256': psha, 'module': 'model.embedding_norm', 'timing': 'input_end_before_generation',
            'position': 1, 'sha256': hsha, 'shape': [2048], 'dtype': 'float32'})
        row = {'prompt_id': inp['prompt_id'], 'input_row_sha256': g.digest(inp), 'input_tokens': 2, 'output_tokens': 2,
            'generation_seconds': 1.0, 'tokens_per_second': 2.0, 'finish_reason': 'eos', 'extraction_status': 'extracted',
            'hidden_path': (folder / 'hidden.npy').relative_to(output).as_posix(), 'hidden_sha256': hsha,
            'hidden_shape': [2048], 'hidden_dtype': 'float32', 'peak_cuda_allocated_bytes': 1, 'peak_cuda_reserved_bytes': 2}
        row['result_sha256'] = g.digest(row); results.append(row)
    (output / 'results.jsonl').write_text(''.join(g.canonical(x) + '\n' for x in results), encoding='utf-8')
    c.save(output / 'status.json', {'status': 'partial' if count == 1 else 'completed', 'completed_prompts': count})
    return results


def fixture_checkpoint(base, count=1):
    root, launch, config, plan = fixture_bound(base)
    side = base / 'attempt_fixture'; side.mkdir(); output = base / 'experiment'
    rows = synthetic_output(root, output, count)
    phase = 'first' if count == 1 else 'final'; vm = {'hostname': 'artificial-host', 'boot_id': 'artificial-boot'}
    path = base / (phase + '_checkpoint.zip')
    receipt = cp.make_archive(output, side, path, plan=plan, phase=phase, vm=vm, source_root=root)
    receipt['ack_deadline_epoch'] = time.time() + 600
    c.save(side / (phase + '_checkpoint_receipt.json'), receipt)
    ack = cp.verify_local(path, cp.sha(path), launch, cp.sha(launch), base / 'local_readback', 'EXP-9001', side.name, phase)
    return root, side, output, plan, receipt, ack, launch, config, rows


class ProbeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.payload, cls.config, cls.plan = build.assemble()

    def test_fixed_two_inputs_linux55_and_byte_identical_generator(self):
        self.assertEqual(self.config['expected_tasks'], 2); self.assertEqual(self.config['expected_prompts'], 2)
        self.assertEqual(self.config['generation'], {'do_sample': False, 'seed': 0, 'max_new_tokens': 6144})
        self.assertEqual(self.config['model']['context_limit'], 8192); self.assertEqual(len(self.config['model']['package_versions']), 55)
        self.assertEqual(build.sha(self.payload['tools/lfm_colab_nomount_probe_v1/generation.py']), build.GEN_SHA)
        self.assertEqual([json.loads(x) for x in self.payload[build.INPUTS].decode().splitlines()], build.source_inputs())
        self.assertEqual(c.PROMPTS, ['HumanEval/152/N/A', 'Mbpp/581/N/A'])

    def test_unchanged_accepted_helpers_and_model_inventory(self):
        for key in self.payload:
            if key.startswith(('environment/', 'accepted/', 'accepted_v4_tools/')):
                # Compare with the independently accepted E122 bound archive.
                with zipfile.ZipFile(build.ROOT / 'configs/colab/lfm_budget_probe_v1/EXP-0122_launch.zip') as z:
                    self.assertEqual(self.payload[key], z.read(key), key)
        self.assertEqual(len(pm.validate_inventory(json.loads(self.payload['environment/frozen/model_acquisition.json']))), 12)

    def test_unregistered_refusal_and_tampered_source(self):
        with temporary() as tmp:
            root = Path(tmp); extract(self.payload, root)
            with self.assertRaisesRegex(ValueError, 'UNREGISTERED'): c.validate_plan(root, 'EXP-9001')
            (root / build.INPUTS).write_text('bad', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'member differs'): c.verify_bundle(root)

    def test_bound_plan_and_old_experiment_refusal(self):
        with temporary() as tmp:
            root, _, _, plan = fixture_bound(Path(tmp))
            self.assertEqual(c.validate_plan(root, 'EXP-9001')[0], plan)
            with self.assertRaisesRegex(ValueError, 'Old experiment'): build.assemble('EXP-0122', 'SETUP-9001', root / 'docs/research_log.md')

    def test_notebook_inert_sidebar_only_and_bounded_ack(self):
        note = build.notebook('artificial.zip', 'a' * 64)
        source = '\n'.join(''.join(cell['source']) for cell in note['cells'] if cell['cell_type'] == 'code')
        tree = ast.parse(source)
        for forbidden in ('drive.mount', 'files.upload', 'files.download', 'from google.colab import drive'):
            self.assertNotIn(forbidden, source)
        self.assertIn('threading.Timer', source); self.assertIn('ack_deadline_epoch', source)
        self.assertIn('runtime.unassign()', source)
        self.assertFalse(note['metadata']['execution_enabled'])
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id.startswith('DO_') for t in node.targets):
                self.assertIsInstance(node.value, ast.Constant); self.assertIs(node.value.value, False)
        self.assertTrue(any(isinstance(n, ast.Constant) and n.value == '\\' for n in ast.walk(tree)))

    def test_public_exact_revision_and_unknown_inventory_refusal(self):
        inventory = json.loads(self.payload['environment/frozen/model_acquisition.json'])
        for change in ('revision', 'source', 'extra'):
            value = copy.deepcopy(inventory)
            if change == 'revision': value['revision'] = 'main'
            elif change == 'source': value['verified_files']['config.json']['source'] = 'https://huggingface.co/example/main/config.json'
            else: value['verified_files']['unregistered.py'] = value['verified_files']['config.json']
            with self.assertRaises(ValueError): pm.validate_inventory(value)

    def test_public_bytes_hash_readback_and_no_partial_retry(self):
        value = json.loads(self.payload['environment/frozen/model_acquisition.json']); raw = b'artificial-only'
        for pin in value['verified_files'].values(): pin.update(size=len(raw), sha256=build.sha(raw))
        opener = mock.Mock(); opener.open.side_effect = lambda *a, **kw: io.BytesIO(raw)
        with temporary() as tmp:
            path = Path(tmp) / 'public'
            self.assertEqual(len(pm.acquire(value, path, opener)['verified_files']), 12)
            self.assertEqual(opener.open.call_count, 12)
            self.assertTrue(pm.acquire(value, path, mock.Mock())['public_unauthenticated'])
            (path / 'unexpected.partial').write_text('partial', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'partial'): pm.acquire(value, path, opener)
        with temporary() as tmp:
            bad = copy.deepcopy(value); bad['verified_files']['LICENSE']['sha256'] = '0' * 64
            with self.assertRaisesRegex(ValueError, 'hash differs'): pm.acquire(bad, Path(tmp) / 'bad', opener)

    def test_partial_one_row_is_valid_and_wrong_count_refused(self):
        with temporary() as tmp:
            root, _, _, _ = fixture_bound(Path(tmp)); output = Path(tmp) / 'output'; synthetic_output(root, output)
            self.assertEqual(rb.validate(output, root / build.INPUTS, 1)['rows'], 1)
            with self.assertRaisesRegex(ValueError, 'prefix'): rb.validate(output, root / build.INPUTS, 2)

    def test_first_and_final_checkpoint_pc_bound_readback(self):
        for count in (1, 2):
            with self.subTest(count=count), temporary() as tmp:
                root, side, output, plan, receipt, ack, _, _, _ = fixture_checkpoint(Path(tmp), count)
                with mock.patch.object(c, 'vm_identity', return_value=ack['vm']):
                    c.verify_ack(side, output, plan, 'first' if count == 1 else 'final', ack)
                self.assertEqual(ack['saved_artifact_readback']['rows'], count)
                with zipfile.ZipFile(receipt['archive']) as z:
                    self.assertFalse(any('safetensors' in n or 'venv' in n for n in z.namelist()))
                    self.assertFalse(any('checkpoint_receipt' in n for n in z.namelist()))

    def test_wrong_zip_or_independent_launch_hash_refused_before_extract(self):
        with temporary() as tmp:
            base = Path(tmp); *_, receipt, ack, launch, config, rows = fixture_checkpoint(base)
            with self.assertRaisesRegex(ValueError, 'checkpoint SHA'): cp.verify_local(receipt['archive'], '0' * 64, launch, cp.sha(launch), base / 'new', 'EXP-9001', ack['attempt'], 'first')
            with self.assertRaisesRegex(ValueError, 'launch SHA'): cp.verify_local(receipt['archive'], receipt['sha256'], launch, '0' * 64, base / 'new', 'EXP-9001', ack['attempt'], 'first')

    def test_ack_mismatch_old_phase_vm_row_and_precedent_refused(self):
        with temporary() as tmp:
            root, side, output, plan, receipt, ack, *_ = fixture_checkpoint(Path(tmp))
            with mock.patch.object(c, 'vm_identity', return_value=ack['vm']):
                for key, val in [('phase', 'final'), ('attempt', 'older'), ('checkpoint_sha256', '0' * 64), ('row_seals', {}), ('vm', {})]:
                    bad = copy.deepcopy(ack); bad[key] = val
                    with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'ACK'): c.verify_ack(side, output, plan, 'first', bad)
                future = side / 'does_not_exist.json'
                with self.assertRaisesRegex(ValueError, 'Upload'): c.accept_ack(side, output, plan, 'first', future)

    def test_pc_ack_timeout_refused_and_on_time_accepted(self):
        with temporary() as tmp:
            root, side, output, plan, receipt, ack, *_ = fixture_checkpoint(Path(tmp))
            ackfile = Path(tmp) / 'pc_ack.json'; c.save(ackfile, ack)
            with mock.patch.object(c, 'vm_identity', return_value=ack['vm']), mock.patch.object(c.time, 'time', return_value=receipt['ack_deadline_epoch'] + 1):
                with self.assertRaisesRegex(ValueError, '600 seconds'): c.accept_ack(side, output, plan, 'first', ackfile)
            with mock.patch.object(c, 'vm_identity', return_value=ack['vm']): c.accept_ack(side, output, plan, 'first', ackfile)
            self.assertTrue(c.read(side / 'first_ack_verified.json')['pc_copy_verified'])

    def test_second_live_refused_before_any_child_without_ack(self):
        with temporary() as tmp:
            root = Path(tmp); side = root / 'side'; side.mkdir(); c.save(side / 'public_model_verified.json', {})
            with mock.patch.object(c, 'packages', side_effect=AssertionError('No process before ACK')):
                with self.assertRaisesRegex(ValueError, 'ACK'): c.live_preflight(root, side, {}, 'second', root / 'out', {})

    def test_first_saved_artifacts_cannot_change_before_resume(self):
        with temporary() as tmp:
            _, side, output, *_ = fixture_checkpoint(Path(tmp))
            c.assert_first_unchanged(side, output)
            (output / 'prompt0/prepared.json').write_text('changed', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'saved artifact changed'): c.assert_first_unchanged(side, output)

    def test_expired_live_gate_and_non_linux_refuse_before_process(self):
        with temporary() as tmp:
            side = Path(tmp); c.save(side / 'live_first_verified.json', {'epoch': 0})
            with mock.patch.object(c, 'invoke', side_effect=AssertionError('No child')):
                with self.assertRaisesRegex(ValueError, 'expired'): c.probe(side, side, side / 'out', {}, {}, 'first')
        args = type('Arguments', (), {'root': c.RUNTIME_ROOT})()
        with mock.patch.object(c.platform, 'system', return_value='Windows'):
            with self.assertRaisesRegex(ValueError, 'Only fixed Linux'): c.ensure_context(args)

    def test_gpu_and_dependency_fallback_refusal(self):
        for name in ('NVIDIA A100-SXM4-40GB', 'NVIDIA L4'): self.assertTrue(c.gpu_allowed(name))
        for name in ('Tesla T4', 'NVIDIA H100', 'RTX 4060 Ti'): self.assertFalse(c.gpu_allowed(name))
        state = {'python': 'artificial', 'prefix': str(c.PYTHON.parent.parent), 'base_prefix': '/usr',
            'packages': {k.lower().replace('_', '-'): v for k,v in self.config['model']['package_versions'].items()}}
        c.verify_packages(state, self.config, 'artificial'); state['packages']['torch'] = 'other'
        with self.assertRaisesRegex(ValueError, 'Linux55'): c.verify_packages(state, self.config, 'artificial')

    def test_each_live_preflight_copies_exact_helper_environment_identity(self):
        with temporary() as tmp:
            base = Path(tmp); root, _, config, plan = fixture_bound(base)
            side = base / 'side'; side.mkdir(); c.save(side / 'public_model_verified.json', {})
            cache = base / 'cache'; model = cache / 'hub/models--LiquidAI--LFM3-1.7B/snapshots' / c.REVISION
            model.mkdir(parents=True)
            tf = base / 'tf'; tf.mkdir(); pin = build.sha(b'x')
            inventory = c.read(root / 'environment/frozen/model_acquisition.json')
            for name, info in inventory['verified_files'].items():
                (model / name).write_bytes(b'x'); info.update(size=1, sha256=pin)
            (root / 'environment/frozen/model_acquisition.json').write_text(json.dumps(inventory), encoding='utf-8')
            contract = c.read(root / 'probe_contract.json')
            for name in contract['native_sources']:
                contract['native_sources'][name] = pin
                if name in {'cache_utils.py', 'configuration_utils.py', 'modeling_rope_utils.py'}: (tf / name).write_bytes(b'x')
            (root / 'probe_contract.json').write_text(json.dumps(contract), encoding='utf-8')
            state = {'python': c.read(root / 'environment/frozen/environment_identity.json')['python'],
                'prefix': str(c.PYTHON.parent.parent), 'base_prefix': '/usr', 'transformers_path': str(tf),
                'packages': {k.lower().replace('_', '-'):v for k,v in config['model']['package_versions'].items()}}
            observed = []
            def fake_invoke(stage, label, argv, timeout, **kwargs):
                if label == 'native_gpu_preflight':
                    expected = (root / 'environment/frozen/environment_identity.json').read_bytes()
                    self.assertEqual((stage / 'environment/environment_identity.json').read_bytes(), expected)
                    observed.append(stage.name)
                    c.save(stage / 'environment/preflight.json', {'native_bf16_supported': True,
                        'native_import_contract_entries_verified': 21, 'gpu': 'NVIDIA L4'})
            with mock.patch.object(c, 'CACHE', cache), mock.patch.object(c, 'packages', return_value=state), mock.patch.object(c, 'invoke', side_effect=fake_invoke), mock.patch.object(c.subprocess, 'run', return_value=mock.Mock(returncode=0, stdout='')), mock.patch.object(c, 'vm_identity', return_value={'fixture': True}):
                c.live_preflight(root, side, config, 'first', base / 'not_created', plan)
                c.save(side / 'first_ack_verified.json', {})
                with mock.patch.object(c, 'assert_first_unchanged'):
                    c.live_preflight(root, side, config, 'second', base / 'not_created', plan)
            self.assertEqual(observed, ['live_first', 'live_second'])

    def test_second_generation_is_resume_limit_one_and_preserves_first_seal(self):
        with temporary() as tmp:
            root, side, output, plan, receipt, ack, _, config, rows = fixture_checkpoint(Path(tmp))
            c.save(side / 'first_ack_verified.json', {'ack': ack})
            c.save(side / 'live_second_verified.json', {'epoch': time.time(), 'vm': ack['vm'],
                'config_sha256': c.sha(root / build.CONFIG), 'input_sha256': c.sha(root / build.INPUTS)})
            seen = []
            def fake_invoke(stage, label, argv, timeout, **kwargs):
                self.assertEqual(label, 'second_probe'); self.assertEqual(timeout, 900)
                seen.append([str(x) for x in argv])
                second = dict(rows[0], prompt_id='Mbpp/581/N/A'); second['result_sha256'] = 'artificial-second-seal'
                with (output / 'results.jsonl').open('a', encoding='utf-8') as f: f.write(g.canonical(second) + '\n')
            with mock.patch.object(c, 'vm_identity', return_value=ack['vm']), mock.patch.object(c, 'invoke', side_effect=fake_invoke), mock.patch.object(c, 'readback', return_value={'rows': 2}):
                c.probe(root, side, output, config, plan, 'second')
            self.assertEqual(len(seen), 1); self.assertIn('--resume', seen[0])
            self.assertEqual(seen[0][seen[0].index('--limit') + 1], '1')
            self.assertEqual(c.sha(output / 'manifest.json'), receipt['checkpoint']['experiment_manifest_sha256'])
            self.assertEqual(g.read_jsonl(output / 'results.jsonl')[0], rows[0])


if __name__ == '__main__': unittest.main(verbosity=2)
