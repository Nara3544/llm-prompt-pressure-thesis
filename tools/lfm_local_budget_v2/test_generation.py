"""Artificial software checks only: no model, tokenizer, GPU, or task evaluation."""
import ast
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock
from types import SimpleNamespace
from contextlib import nullcontext

import generation as g


def fixture_temp():
    root = Path(__file__).resolve().parents[2] / "tmp" / "lfm_budget_v2_generation_tests"
    root.mkdir(parents=True, exist_ok=True)
    temporary = tempfile.TemporaryDirectory(dir=root)
    if not Path(temporary.name).resolve().is_relative_to(root.resolve()):
        raise RuntimeError("Test temporary path escapes its fixture directory")
    return temporary


def row(prompt_id="fixture-1"):
    return {"prompt_id": prompt_id, "task_id": "synthetic/1", "source": "synthetic", "condition": "N",
            "wording": "A", "messages": [{"role": "user", "content": "Artificial software fixture"}],
            "entry_point": "f", "answer_mode": "full"}


class FakeCuda:
    reset_peak_memory_stats = staticmethod(lambda: None)
    max_memory_allocated = staticmethod(lambda: 100)
    max_memory_reserved = staticmethod(lambda: 200)


class FakeTorch:
    cuda = FakeCuda()


class FakeAdapter:
    _torch = FakeTorch()
    _template = "fixture-template"
    _template_sha256 = hashlib.sha256(_template.encode()).hexdigest()

    def __init__(self):
        self.generations = 0

    def metadata(self):
        return {"fixture": True, "hidden_size": 3}

    def prepare(self, messages):
        return {"rendered_prompt": "fixture<think>\n", "input_token_ids": [10, 11], "input_tokens": 2,
                "template_sha256": self._template_sha256, "reasoning_prefix_open": True, "input_truncated": False}

    def generate_tokens(self, prepared):
        self.generations += 1
        return {"capture_schema_version": 1, "backend_sequences": [[10, 11, 12, 13, 0]], "generation_seconds": 1.0}

    def decode_tokens(self, prepared, capture):
        return {"raw_output": "reason</think>\n```python\ndef f():\n    return 1\n```<eos>",
                "output_text": "reason</think>\n```python\ndef f():\n    return 1\n```",
                "generated_tokens": 3, "termination_reason": "eos", "ended_with_eos": True,
                "generation_seconds": 1.0}


class ParserTests(unittest.TestCase):
    def test_reasoning_code_never_used(self):
        parsed = g.extract_code("```python\nBAD\n```</think>\n```python\nGOOD\n```", reasoning_prefix_open=True)
        self.assertEqual(parsed["code"], "GOOD\n")
        self.assertIn("BAD", parsed["reasoning_text"])
        self.assertIsNone(parsed["strict_format_compliant"])

    def test_unclosed_reasoning_is_unavailable(self):
        parsed = g.extract_code("```python\nBAD\n```", reasoning_prefix_open=True)
        self.assertEqual(parsed["code"], "")
        self.assertEqual(parsed["extraction_status"], "unavailable")

    def test_nested_and_malformed_boundaries_refused(self):
        for text in ("<think>x</think>y", "reason</think>text</think>", "reason</ THINK>code"):
            self.assertEqual(g.extract_code(text, reasoning_prefix_open=True)["extraction_status"], "unavailable")

    def test_verbatim_preserves_indentation(self):
        parsed = g.extract_code("reason</think>\n\n    return 1\n\n", reasoning_prefix_open=True)
        self.assertEqual(parsed["code"], "    return 1\n")
        ast.parse("def f():\n" + parsed["code"])
        self.assertEqual(parsed["extraction_mode"], "verbatim")

    def test_first_python_fence_and_not_strict_multiple_blocks(self):
        parsed = g.extract_code("reason</think>```python\nFIRST\n```\n```python\nSECOND\n```", reasoning_prefix_open=True)
        self.assertEqual(parsed["code"], "FIRST\n")
        self.assertIsNone(parsed["strict_format_compliant"])

    def test_empty_final(self):
        self.assertEqual(g.extract_code("reason</think>", reasoning_prefix_open=True)["extraction_status"], "empty")

    def test_no_implicit_full_function_to_continuation_rewrite(self):
        full = "def f():\n    return 1\n"
        self.assertEqual(g.extract_code("</think>" + full, reasoning_prefix_open=True)["code"], full)


class IntegrityTests(unittest.TestCase):
    def test_input_duplicate_and_incomplete_rows_refused(self):
        config = {"expected_tasks": 1, "expected_prompts": 2}
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            g.validate_inputs([row(), row()], config)
        bad = row()
        del bad["entry_point"]
        with self.assertRaisesRegex(ValueError, "Missing"):
            g.validate_inputs([bad], config)

    def test_whole_jsonl_only(self):
        with fixture_temp() as temp:
            path = Path(temp) / "rows.jsonl"
            path.write_text('{"x":1}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Incomplete"):
                g.read_jsonl(path)

    def test_registration_requires_same_section_and_hashes(self):
        with fixture_temp() as temp:
            path = Path(temp) / "log.md"
            path.write_text("### EXP-9998 - x\ncalibration_config_sha256: abc\n### EXP-9999 - y\n"
                            "calibration_inputs_sha256: xyz\ngeneration.py\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "marker absent"):
                g.registration_gate(path, "EXP-9999", "abc", "xyz")
            path.write_text("### EXP-9999 - x\ncalibration_config_sha256: abc\n"
                            "calibration_inputs_sha256: xyz\ngeneration.py\n", encoding="utf-8")
            g.registration_gate(path, "EXP-9999", "abc", "xyz")

    def test_configuration_refuses_precision_or_budget_change(self):
        config = {"schema_version": 1, "model": {"model_id": g.MODEL_ID, "tokenizer_id": g.MODEL_ID,
                  "revision": g.REVISION, "tokenizer_revision": g.REVISION, "dtype": "bfloat16",
                  "quantization": "none", "thinking": "enabled", "context_limit": 8192,
                  "device": "cuda", "local_files_only": True, "trust_remote_code": True},
                  "generation": {"do_sample": False, "seed": 0, "max_new_tokens": 6144},
                  "adapter_source_root": "fixture", "adapter_source_manifest": "fixture",
                  "adapter_source_manifest_sha256": "a" * 64, "inputs_sha256": "b" * 64,
                  "expected_tasks": 1, "expected_prompts": 1}
        g.validate_config(config)
        bad = copy.deepcopy(config)
        bad["model"]["dtype"] = "float16"
        with self.assertRaises(ValueError):
            g.validate_config(bad)
        bad = copy.deepcopy(config)
        bad["generation"]["max_new_tokens"] = 4096
        with self.assertRaises(ValueError):
            g.validate_config(bad)

    def test_source_mismatch_precedes_backend_import(self):
        with fixture_temp() as temp:
            path = Path(temp) / "source.json"
            path.write_text("{}", encoding="utf-8")
            config = {"adapter_source_root": temp, "adapter_source_manifest": str(path),
                      "adapter_source_manifest_sha256": "0" * 64}
            with mock.patch.object(g.importlib, "import_module", side_effect=AssertionError("must not import")):
                with self.assertRaisesRegex(ValueError, "manifest changed"):
                    g.load_adapter(config, lambda event: None)


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        import numpy
        self.numpy = numpy
        self.temp = fixture_temp()
        self.output = Path(self.temp.name) / "run"
        self.rows = [row()]
        self.config = {"fixture": True}
        self.adapter = FakeAdapter()
        self.factory = mock.Mock(return_value=self.adapter)
        self.hidden = mock.patch.object(g, "capture_hidden", return_value=numpy.array([1, 2, 3], dtype=numpy.float32))
        self.hidden.start()

    def tearDown(self):
        self.hidden.stop()
        self.temp.cleanup()

    def execute(self, **kwargs):
        return g.run(self.config, self.rows, self.output, "EXP-9999", adapter_factory=self.factory, **kwargs)

    def test_end_to_end_fixture_and_completed_resume_do_not_load(self):
        result = self.execute()
        self.assertEqual(result["status"], "completed")
        rows = g.read_jsonl(self.output / "results.jsonl")
        self.assertEqual(rows[0]["code"], "def f():\n    return 1\n")
        self.assertEqual(rows[0]["hidden_dtype"], "float32")
        self.factory.reset_mock()
        result = self.execute(resume=True)
        self.assertEqual(result["new_generations"], 0)
        self.factory.assert_not_called()

    def test_resume_refuses_changed_manifest(self):
        self.execute()
        self.config["changed"] = True
        with self.assertRaisesRegex(ValueError, "Immutable"):
            self.execute(resume=True)

    def test_resume_refuses_changed_result_and_hidden(self):
        self.execute()
        result_path = self.output / "results.jsonl"
        original = result_path.read_bytes()
        payload = g.read_jsonl(result_path)[0]
        payload["code"] = "corrupted"
        result_path.write_text(g.canonical(payload) + "\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "row identity"):
            self.execute(resume=True)
        result_path.write_bytes(original)
        (self.output / payload["hidden_path"]).write_bytes(b"corrupted")
        with self.assertRaisesRegex(ValueError, "hidden-state file"):
            self.execute(resume=True)

    def test_saved_tokens_recover_decode_without_generation(self):
        original_decode = self.adapter.decode_tokens
        self.adapter.decode_tokens = mock.Mock(side_effect=RuntimeError("fixture decoder failure"))
        with self.assertRaisesRegex(RuntimeError, "fixture decoder"):
            self.execute()
        self.assertFalse((self.output / "run.lock").exists())
        self.assertEqual(self.adapter.generations, 1)
        self.adapter.decode_tokens = original_decode
        result = self.execute(resume=True)
        self.assertEqual(result["new_generations"], 0)
        self.assertEqual(self.adapter.generations, 1)
        self.assertTrue(g.read_jsonl(self.output / "results.jsonl")[0]["recovered_saved_tokens"])

    def test_model_load_failure_is_recorded_and_lock_released(self):
        self.factory.side_effect = RuntimeError("fixture initialization failure")
        with self.assertRaisesRegex(RuntimeError, "initialization"):
            self.execute()
        self.assertEqual(json.loads((self.output / "status.json").read_text())["status"], "failed")
        self.assertEqual(len(g.read_jsonl(self.output / "errors.jsonl")), 1)
        self.assertFalse((self.output / "run.lock").exists())

    def test_partial_limit_then_resume(self):
        self.rows.append(row("fixture-2"))
        first = self.execute(limit=1)
        self.assertEqual(first["status"], "partial")
        second = self.execute(resume=True)
        self.assertEqual(second["completed_prompts"], 2)
        self.assertEqual(second["new_generations"], 1)

    def test_orphan_hidden_is_preserved_and_refused(self):
        self.factory.side_effect = RuntimeError("fixture init failure")
        with self.assertRaises(RuntimeError):
            self.execute()
        self.factory.side_effect = None
        prompt_dir = self.output / "prompts" / g.prompt_stem(self.rows[0])
        prompt_dir.mkdir(parents=True)
        orphan = prompt_dir / "hidden.npy"
        orphan.write_bytes(b"keep orphan evidence")
        with self.assertRaisesRegex(ValueError, "Orphan"):
            self.execute(resume=True)
        self.assertEqual(orphan.read_bytes(), b"keep orphan evidence")

    def test_saved_hidden_metadata_corruption_refused_before_generation(self):
        original_decode = self.adapter.decode_tokens
        self.adapter.decode_tokens = mock.Mock(side_effect=RuntimeError("fixture decode"))
        with self.assertRaises(RuntimeError):
            self.execute()
        hidden = self.output / "prompts" / g.prompt_stem(self.rows[0]) / "hidden.json"
        meta = json.loads(hidden.read_text(encoding="utf-8"))
        meta["position"] = 999
        hidden.write_text(g.canonical(meta), encoding="utf-8")
        self.adapter.decode_tokens = original_decode
        with self.assertRaisesRegex(ValueError, "measurement metadata"):
            self.execute(resume=True)
        self.assertEqual(self.adapter.generations, 1)


class HiddenHookTests(unittest.TestCase):
    def make_adapter(self, *, fail=False, nonfinite=False):
        import numpy as np

        class Tensor:
            def __init__(self, value):
                self.value = np.asarray(value)
                self.shape = self.value.shape

            def __getitem__(self, key): return Tensor(self.value[key])
            def detach(self): return self
            def to(self, dtype): return self
            def cpu(self): return self
            def clone(self): return Tensor(self.value.copy())
            def numpy(self): return self.value
            def all(self): return Tensor(self.value.all())
            def item(self): return self.value.item()

        class Norm:
            callback = None
            removed = False

            def register_forward_hook(self, callback):
                self.callback = callback
                return SimpleNamespace(remove=lambda: setattr(self, "removed", True))

        norm = Norm()

        class Base:
            embedding_norm = norm
            observed = None

            def __call__(self, **kwargs):
                self.observed = kwargs
                if fail:
                    raise RuntimeError("fixture forward failure")
                vector = [[[0, 0, 0], [1, np.nan if nonfinite else 2, 3]]]
                norm.callback(norm, (), Tensor(np.asarray(vector, dtype=np.float32)))

        base = Base()
        torch = SimpleNamespace(float32="float32", long="long", tensor=lambda value, **kwargs: Tensor(value),
                                ones_like=lambda value: Tensor(np.ones_like(value.value)),
                                inference_mode=nullcontext, isfinite=lambda value: Tensor(np.isfinite(value.value)))
        adapter = SimpleNamespace(_torch=torch, _device="cuda", _compatibility=None,
                                  _model=SimpleNamespace(model=base, config=SimpleNamespace(hidden_size=3)))
        return adapter, base, norm

    def test_only_input_end_vector_and_no_cache_or_all_layer_states(self):
        adapter, base, norm = self.make_adapter()
        vector = g.capture_hidden(adapter, {"input_token_ids": [10, 11], "input_tokens": 2})
        self.assertEqual(vector.tolist(), [1, 2, 3])
        self.assertEqual(str(vector.dtype), "float32")
        self.assertFalse(base.observed["use_cache"])
        self.assertFalse(base.observed["output_hidden_states"])
        self.assertTrue(norm.removed)

    def test_hook_removed_when_forward_fails(self):
        adapter, _, norm = self.make_adapter(fail=True)
        with self.assertRaisesRegex(RuntimeError, "forward failure"):
            g.capture_hidden(adapter, {"input_token_ids": [10, 11], "input_tokens": 2})
        self.assertTrue(norm.removed)

    def test_nonfinite_hidden_refused(self):
        adapter, _, norm = self.make_adapter(nonfinite=True)
        with self.assertRaisesRegex(RuntimeError, "not finite"):
            g.capture_hidden(adapter, {"input_token_ids": [10, 11], "input_tokens": 2})
        self.assertTrue(norm.removed)


if __name__ == "__main__":
    unittest.main(verbosity=2)
