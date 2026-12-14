"""Adapter contract checks using fakes only; no ML package import or inference."""

from __future__ import annotations

from contextlib import nullcontext
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from research_harness.adapters import TransformersAdapter


class FakeTensor:
    def __init__(self, values):
        self.values = values

    def __len__(self):
        return len(self.values)

    def __getitem__(self, index):
        return FakeTensor(self.values[index])

    def tolist(self):
        return self.values


class FakeGenerationConfig:
    def __init__(self, **kwargs):
        self.values = {"forced_eos_token_id": None, "min_length": 0, **kwargs}
        self.__dict__.update(self.values)

    def to_dict(self):
        return dict(self.values)


class FakeTokenizer:
    pad_token_id = None
    bos_token_id = 1
    model_max_length = 1000

    def __init__(self):
        self.input_ids = [10, 11]
        self.rendered = "<user>Q</user><assistant><think>\n"
        self.template_calls = []
        self.tokenize_calls = []
        self.decode_calls = []

    def get_chat_template(self):
        return "native-template-with-enable_thinking"

    def apply_chat_template(self, messages, **kwargs):
        self.template_calls.append((messages, kwargs))
        return self.rendered

    def __call__(self, rendered, **kwargs):
        self.tokenize_calls.append((rendered, kwargs))
        return {"input_ids": list(self.input_ids)}

    def decode(self, ids, **kwargs):
        self.decode_calls.append((ids, kwargs))
        vocabulary = {2: "<eos>", 3: "<think>", 4: "A is tempting", 5: "</think>", 6: "B"}
        return "".join(vocabulary[token] for token in ids)


class FakeModel:
    dtype = "float32"
    device = "cpu"

    def __init__(self):
        self.config = SimpleNamespace(max_position_embeddings=1000, is_encoder_decoder=False)
        # A checkpoint default must not leak into the experiment.
        self.generation_config = FakeGenerationConfig(forced_eos_token_id=999, min_length=100)
        self.new_tokens = [6, 2]
        self.calls = []

    def to(self, device):
        self.device = device
        return self

    def eval(self):
        return self

    def generate(self, **kwargs):
        self.calls.append(kwargs)
        return FakeTensor([kwargs["input_ids"].values[0] + self.new_tokens])


class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.tokenizer = FakeTokenizer()
        self.model = FakeModel()
        self.torch = SimpleNamespace(
            float32="float32", float16="float16", bfloat16="bfloat16", long="long",
            tensor=lambda values, **kwargs: FakeTensor(values),
            ones_like=lambda tensor: FakeTensor([[1] * len(tensor.values[0])]),
            inference_mode=nullcontext,
            cuda=SimpleNamespace(is_available=lambda: False, is_bf16_supported=lambda: False),
            version=SimpleNamespace(cuda=None),
        )
        self.transformers = SimpleNamespace(
            AutoTokenizer=SimpleNamespace(from_pretrained=Mock(return_value=self.tokenizer)),
            AutoModelForCausalLM=SimpleNamespace(from_pretrained=Mock(return_value=self.model)),
            GenerationConfig=FakeGenerationConfig,
            set_seed=Mock(),
        )
        self.config = {
            "model_id": "example/model", "revision": "a" * 40,
            "tokenizer_id": "example/model", "tokenizer_revision": "b" * 40,
            "dtype": "float32", "device": "cpu", "thinking": "enabled",
            "context_limit": 100, "trust_remote_code": False,
            "package_versions": {"torch": "test-torch", "transformers": "test-transformers"},
            "eos_token_ids": [2], "local_files_only": True,
            "quantization": "none",
        }
        self.generation = {"max_new_tokens": 5, "do_sample": False, "seed": 42}
        self.version_patch = patch(
            "research_harness.adapters.importlib_metadata.version",
            side_effect=lambda name: self.config["package_versions"][name],
        )
        self.import_patch = patch(
            "research_harness.adapters.importlib.import_module",
            side_effect=lambda name: {"torch": self.torch, "transformers": self.transformers}[name],
        )
        self.version_mock = self.version_patch.start()
        self.import_mock = self.import_patch.start()
        self.addCleanup(self.version_patch.stop)
        self.addCleanup(self.import_patch.stop)

    def make_adapter(self):
        return TransformersAdapter(self.config, self.generation)

    def test_package_mismatch_fails_before_backend_import_or_load(self):
        self.version_mock.side_effect = None
        self.version_mock.return_value = "wrong"
        with self.assertRaisesRegex(RuntimeError, "version mismatch"):
            self.make_adapter()
        self.import_mock.assert_not_called()
        self.transformers.AutoModelForCausalLM.from_pretrained.assert_not_called()

    def test_extra_pinned_packages_are_checked_and_recorded(self):
        self.config["package_versions"]["tokenizers"] = "test-tokenizers"
        adapter = self.make_adapter()
        self.version_mock.assert_any_call("tokenizers")
        self.assertEqual(adapter.metadata()["package_versions"]["tokenizers"], "test-tokenizers")
        self.import_mock.reset_mock()
        self.version_mock.side_effect = lambda name: (
            "wrong-tokenizers" if name == "tokenizers" else self.config["package_versions"][name]
        )
        with self.assertRaisesRegex(RuntimeError, "version mismatch for tokenizers"):
            self.make_adapter()
        self.import_mock.assert_not_called()

    def test_native_template_is_explicit_and_special_tokens_are_not_duplicated(self):
        self.config["thinking"] = "disabled"
        adapter = self.make_adapter()
        prepared = adapter.prepare([{"role": "user", "content": "Q"}])
        self.assertFalse(self.tokenizer.template_calls[0][1]["enable_thinking"])
        self.assertFalse(self.tokenizer.template_calls[0][1]["tokenize"])
        self.assertFalse(self.tokenizer.tokenize_calls[0][1]["add_special_tokens"])
        self.assertFalse(self.tokenizer.tokenize_calls[0][1]["truncation"])
        # Requested mode and actual prompt suffix are independent observations.
        self.assertTrue(prepared["reasoning_prefix_open"])
        self.assertEqual(prepared["input_token_ids"], [10, 11])
        tokenizer_load = self.transformers.AutoTokenizer.from_pretrained.call_args.kwargs
        self.assertEqual(tokenizer_load["revision"], "b" * 40)
        self.assertEqual(tokenizer_load["code_revision"], "b" * 40)
        model_load = self.transformers.AutoModelForCausalLM.from_pretrained.call_args.kwargs
        self.assertEqual(model_load["revision"], "a" * 40)
        self.assertEqual(model_load["torch_dtype"], "float32")
        self.assertNotIn("device_map", model_load)

    def test_context_checks_include_reserved_output_without_truncating(self):
        self.config["context_limit"] = 6
        adapter = self.make_adapter()
        with self.assertRaisesRegex(ValueError, "was not truncated"):
            adapter.prepare([{"role": "user", "content": "Q"}])
        self.assertEqual(self.tokenizer.input_ids, [10, 11])
        self.assertEqual(self.model.calls, [])

    def test_eos_on_last_allowed_token_is_eos_not_budget_cutoff(self):
        self.generation["max_new_tokens"] = 2
        adapter = self.make_adapter()
        result = adapter.generate(adapter.prepare([{"role": "user", "content": "Q"}]))
        self.assertEqual(result["generated_tokens"], 2)
        self.assertEqual(result["termination_reason"], "eos")
        self.assertTrue(result["ended_with_eos"])
        self.assertEqual(result["raw_output"], "B<eos>")
        self.assertEqual(result["output_text"], "B")

    def test_budget_exhaustion_and_unknown_early_stop_are_distinct(self):
        self.generation["max_new_tokens"] = 2
        self.model.new_tokens = [4, 6]
        adapter = self.make_adapter()
        prepared = adapter.prepare([{"role": "user", "content": "Q"}])
        result = adapter.generate(prepared)
        self.assertEqual(result["termination_reason"], "max_new_tokens")
        self.assertFalse(result["ended_with_eos"])
        self.model.new_tokens = [6]
        self.assertEqual(adapter.generate(prepared)["termination_reason"], "unknown")

    def test_reasoning_markers_survive_decode_and_only_terminal_eos_is_removed(self):
        self.model.new_tokens = [3, 4, 5, 6, 2]
        adapter = self.make_adapter()
        result = adapter.generate(adapter.prepare([{"role": "user", "content": "Q"}]))
        self.assertEqual(result["output_text"], "<think>A is tempting</think>B")
        self.assertEqual(result["raw_output"], "<think>A is tempting</think>B<eos>")
        for _, kwargs in self.tokenizer.decode_calls:
            self.assertFalse(kwargs["skip_special_tokens"])
            self.assertFalse(kwargs["clean_up_tokenization_spaces"])

    def test_fresh_generation_config_drops_checkpoint_defaults_and_trial_state(self):
        adapter = self.make_adapter()
        prepared = adapter.prepare([{"role": "user", "content": "Q"}])
        adapter.generate(prepared)
        adapter.generate(prepared)
        self.assertIsNone(self.model.generation_config.forced_eos_token_id)
        self.assertEqual(self.model.generation_config.min_length, 0)
        for call in self.model.calls:
            self.assertEqual(set(call), {"input_ids", "attention_mask", "generation_config"})
            config = call["generation_config"]
            self.assertIsNone(config.forced_eos_token_id)
            self.assertEqual(config.num_beams, 1)
            self.assertEqual(config.repetition_penalty, 1.0)
            self.assertTrue(config.use_cache)
        self.assertIsNot(
            self.model.calls[0]["generation_config"], self.model.calls[1]["generation_config"]
        )
        self.assertEqual(self.transformers.set_seed.call_count, 2)
        metadata = adapter.metadata()
        self.assertFalse(metadata["checkpoint_generation_defaults_used"])
        self.assertEqual(metadata["native_context_limit"], 1000)
        self.assertIsNone(metadata["resolved_generation_config"]["forced_eos_token_id"])

    def test_cuda_and_bf16_preflight_refuses_silent_fallback(self):
        self.config["device"] = "cuda"
        with self.assertRaisesRegex(RuntimeError, "no CPU fallback"):
            self.make_adapter()
        self.torch.cuda.is_available = lambda: True
        self.config["dtype"] = "bfloat16"
        with self.assertRaisesRegex(RuntimeError, "no FP16 fallback"):
            self.make_adapter()
        self.transformers.AutoModelForCausalLM.from_pretrained.assert_not_called()

    def test_quantization_is_explicit_and_detected_state_is_rejected_before_to(self):
        self.model.to = Mock(wraps=self.model.to)
        self.model.is_quantized = True
        self.model.is_loaded_in_4bit = True
        self.model.config.quantization_config = {"quant_method": "bitsandbytes", "load_in_4bit": True}
        with self.assertRaisesRegex(RuntimeError, "Unsupported or uninspectable quantization state") as failure:
            self.make_adapter()
        self.assertIn('"model.is_quantized"', str(failure.exception))
        self.model.to.assert_not_called()

    def test_unquantized_state_is_recorded_and_non_none_config_is_refused(self):
        metadata = self.make_adapter().metadata()
        self.assertEqual(metadata["quantization"], "none")
        self.assertFalse(metadata["quantization_inspection"]["detected"])
        self.assertTrue(metadata["quantization_inspection"]["inspection_complete"])
        self.import_mock.reset_mock()
        for value in ("int8", None):
            self.config["quantization"] = value
            with self.assertRaisesRegex(ValueError, "quantization='none'"):
                self.make_adapter()
        self.import_mock.assert_not_called()

    def test_tokenizer_only_recovery_does_not_import_torch_or_load_model(self):
        decoder = TransformersAdapter(self.config, self.generation, load_model=False)
        self.assertEqual(self.import_mock.call_args_list, [unittest.mock.call("transformers")])
        self.transformers.AutoModelForCausalLM.from_pretrained.assert_not_called()
        prepared = {"input_token_ids": [10, 11], "input_tokens": 2,
                    "template_sha256": decoder.metadata()["template_sha256"]}
        capture = {"capture_schema_version": 1, "backend_sequences": [[10, 11, 6, 2]], "generation_seconds": 0.0}
        self.assertEqual(decoder.decode_tokens(prepared, capture)["output_text"], "B")
        with self.assertRaisesRegex(RuntimeError, "cannot generate"):
            decoder.generate_tokens(prepared)
        self.assertEqual(self.model.calls, [])


if __name__ == "__main__":
    unittest.main()
