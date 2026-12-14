"""Pinned, native-template Transformers execution for registered model runs.

Importing this module never imports Torch/Transformers or loads a checkpoint.
Constructing ``TransformersAdapter`` loads them by default: the coordinating
runner must verify its EXP/log gate before construction. Token-only recovery
with ``load_model=False`` loads the pinned tokenizer, but not torch/model/GPU.
Tests replace the entire backend.

The adapter uses the standard causal-LM ``generate`` contract. Each call receives
only its own prompt and attention mask; no cache/state from another trial is
supplied or retained by this adapter. Compatibility of a custom model's native
generation/cache implementation must still be checked in the registered pilot.
"""

from __future__ import annotations

import copy
import hashlib
import importlib
from importlib import metadata as importlib_metadata
import re
import time
from typing import Any

from .core import canonical
from .quantization import inspect_quantization


def _positive_int(value: Any, name: str) -> int:
    if type(value) is not int or value <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return value


def _token_ids(value: Any, name: str, *, nonempty: bool = True) -> list[int]:
    if hasattr(value, "tolist"):
        value = value.tolist()
    if not isinstance(value, list) or (nonempty and not value):
        raise ValueError(f"{name} must be a {'nonempty ' if nonempty else ''}list")
    if any(type(item) is not int or item < 0 for item in value):
        raise ValueError(f"{name} must contain nonnegative integer token IDs")
    return list(value)


class TransformersAdapter:
    """One pinned causal LM, one prompt at a time; greedy decoding in v1.

    Seeding is repeated before every prompt. This controls the random state but
    does not promise bitwise reproducibility across different GPU/kernel stacks.
    No dtype substitution, quantization, offload, or automatic truncation occurs.
    """

    def __init__(self, model_config: dict, generation_config: dict, *, load_model: bool = True):
        self.model_config = copy.deepcopy(model_config)
        self.generation_config = copy.deepcopy(generation_config)
        self._validate_configuration()
        # Check distributions before importing either expensive backend module.
        self._package_versions = self._check_package_versions()
        self._transformers = importlib.import_module("transformers")
        self._model_loaded = load_model
        self._device = self.model_config["device"]
        if load_model:
            self._torch = importlib.import_module("torch")
            self._dtype = getattr(self._torch, self.model_config["dtype"])
            self._preflight_device()

        tokenizer_kwargs = {
            "revision": self.model_config["tokenizer_revision"],
            "code_revision": self.model_config["tokenizer_revision"],
            "trust_remote_code": self.model_config["trust_remote_code"],
            "local_files_only": self.model_config["local_files_only"],
        }
        self._tokenizer = self._transformers.AutoTokenizer.from_pretrained(
            self.model_config["tokenizer_id"], **tokenizer_kwargs
        )
        self._template = self._tokenizer.get_chat_template()
        if not isinstance(self._template, str) or not self._template.strip():
            raise ValueError("A nonempty native tokenizer chat template is required")
        self._template_sha256 = hashlib.sha256(self._template.encode("utf-8")).hexdigest()

        # Recovery needs only the pinned tokenizer. No torch import, model load,
        # GPU preflight, or generate call is required to decode persisted IDs.
        if not load_model:
            return

        self._model = self._transformers.AutoModelForCausalLM.from_pretrained(
            self.model_config["model_id"],
            revision=self.model_config["revision"],
            code_revision=self.model_config["revision"],
            trust_remote_code=self.model_config["trust_remote_code"],
            local_files_only=self.model_config["local_files_only"],
            torch_dtype=self._dtype,
        )
        if getattr(self._model.config, "is_encoder_decoder", False):
            raise ValueError("This adapter supports decoder-only causal LMs")
        self._quantization_inspection = inspect_quantization(self._model)
        if self._quantization_inspection["detected"] or not self._quantization_inspection["inspection_complete"]:
            raise RuntimeError("Unsupported or uninspectable quantization state: " + canonical(self._quantization_inspection))
        self._model.to(self._device)
        self._model.eval()
        if getattr(self._model, "dtype", None) != self._dtype:
            raise RuntimeError("Loaded model dtype differs from the requested dtype")
        self._native_context_limits = self._get_native_context_limits()
        self._native_context_limit = (
            min(self._native_context_limits.values()) if self._native_context_limits else None
        )
        if (
            self._native_context_limit is not None
            and self.model_config["context_limit"] > self._native_context_limit
        ):
            raise ValueError("Configured context_limit exceeds the known native context cap")

        self._generation_spec = self._make_generation_spec()
        # Newer Transformers fills None values from model.generation_config even
        # when a GenerationConfig is supplied. Replace that *in-memory* default
        # too, so checkpoint defaults cannot reintroduce forced EOS, minimum
        # lengths, repetition penalties, or another stopping/decoding policy.
        # The checkpoint files are never changed.
        self._model.generation_config = self._new_generation_config()
        self._resolved_generation_config = self._new_generation_config().to_dict()

    def _validate_configuration(self) -> None:
        required = {
            "model_id", "revision", "tokenizer_id", "tokenizer_revision", "dtype",
            "device", "thinking", "context_limit", "trust_remote_code",
            "package_versions", "eos_token_ids", "local_files_only",
            "quantization",
        }
        if set(self.model_config) != required:
            raise ValueError(f"model_config keys must be {sorted(required)}")
        for name in ("model_id", "tokenizer_id"):
            if not isinstance(self.model_config[name], str) or not self.model_config[name].strip():
                raise ValueError(f"{name} must be a nonempty string")
        for name in ("revision", "tokenizer_revision"):
            if not isinstance(self.model_config[name], str) or not re.fullmatch(
                r"[0-9a-fA-F]{40}", self.model_config[name]
            ):
                raise ValueError(f"{name} must be a full 40-character commit SHA")
        if self.model_config["dtype"] not in {"bfloat16", "float16", "float32"}:
            raise ValueError("dtype must be bfloat16, float16, or float32")
        if self.model_config["quantization"] != "none":
            raise ValueError("Only explicit quantization='none' is supported")
        if self.model_config["device"] not in {"cuda", "cpu"}:
            raise ValueError("device must be cuda or cpu")
        if self.model_config["thinking"] not in {"enabled", "disabled"}:
            raise ValueError("thinking must be enabled or disabled")
        for name in ("trust_remote_code", "local_files_only"):
            if type(self.model_config[name]) is not bool:
                raise ValueError(f"{name} must be an explicit boolean")
        _positive_int(self.model_config["context_limit"], "context_limit")
        eos = _token_ids(self.model_config["eos_token_ids"], "eos_token_ids")
        if len(eos) != len(set(eos)):
            raise ValueError("eos_token_ids must be unique")
        versions = self.model_config["package_versions"]
        if not isinstance(versions, dict) or not {"torch", "transformers"}.issubset(versions):
            raise ValueError("package_versions must pin at least torch and transformers")
        if any(not isinstance(package, str) or not package.strip() for package in versions):
            raise ValueError("package_versions must contain nonempty package names")
        if any(not isinstance(version, str) or not version.strip() for version in versions.values()):
            raise ValueError("package_versions must contain exact, nonempty versions")
        if set(self.generation_config) != {"max_new_tokens", "do_sample", "seed"}:
            raise ValueError("generation_config requires max_new_tokens, do_sample, and seed")
        _positive_int(self.generation_config["max_new_tokens"], "max_new_tokens")
        if self.generation_config["do_sample"] is not False:
            raise ValueError("The v1 adapter supports only explicit do_sample=false")
        if type(self.generation_config["seed"]) is not int or self.generation_config["seed"] < 0:
            raise ValueError("seed must be a nonnegative integer")

    def _check_package_versions(self) -> dict[str, str]:
        actual = {}
        for package, expected in self.model_config["package_versions"].items():
            try:
                actual[package] = importlib_metadata.version(package)
            except importlib_metadata.PackageNotFoundError as exc:
                raise RuntimeError(f"Required pinned package is not installed: {package}") from exc
            if actual[package] != expected:
                raise RuntimeError(
                    f"Package version mismatch for {package}: expected {expected}, got {actual[package]}"
                )
        return actual

    def _preflight_device(self) -> None:
        if self._device == "cuda":
            if not self._torch.cuda.is_available():
                raise RuntimeError("CUDA was requested but is unavailable; no CPU fallback")
            if self.model_config["dtype"] == "bfloat16" and not self._torch.cuda.is_bf16_supported():
                raise RuntimeError("BF16 was requested but is unsupported; no FP16 fallback")

    def _get_native_context_limits(self) -> dict[str, int]:
        result = {}
        configs = [("model", self._model.config)]
        text_config = getattr(self._model.config, "text_config", None)
        if text_config is not None:
            configs.append(("text", text_config))
        for prefix, config in configs:
            for name in ("max_position_embeddings", "max_sequence_length", "max_seq_len", "n_positions"):
                value = getattr(config, name, None)
                if type(value) is int and 0 < value < 1_000_000_000:
                    result[f"{prefix}.{name}"] = value
        value = getattr(self._tokenizer, "model_max_length", None)
        # Hugging Face uses a very large sentinel when a tokenizer has no cap.
        if type(value) is int and 0 < value < 1_000_000_000:
            result["tokenizer.model_max_length"] = value
        return result

    def _make_generation_spec(self) -> dict[str, Any]:
        pad = getattr(self._tokenizer, "pad_token_id", None)
        if type(pad) is not int or pad < 0:
            pad = self.model_config["eos_token_ids"][0]
        bos = getattr(self._tokenizer, "bos_token_id", None)
        if type(bos) is not int or bos < 0:
            bos = None
        return {
            "max_new_tokens": self.generation_config["max_new_tokens"],
            "min_new_tokens": 0,
            "do_sample": False,
            "num_beams": 1,
            "num_return_sequences": 1,
            "repetition_penalty": 1.0,
            "no_repeat_ngram_size": 0,
            "use_cache": True,
            "eos_token_id": list(self.model_config["eos_token_ids"]),
            "pad_token_id": pad,
            "bos_token_id": bos,
            "forced_bos_token_id": None,
            "forced_eos_token_id": None,
            "stop_strings": None,
            "return_dict_in_generate": False,
            "output_scores": False,
            "output_hidden_states": False,
            "output_attentions": False,
        }

    def _new_generation_config(self) -> Any:
        return self._transformers.GenerationConfig(**copy.deepcopy(self._generation_spec))

    def prepare(self, messages: list[dict]) -> dict:
        if not isinstance(messages, list) or not messages:
            raise ValueError("messages must be a nonempty list")
        for message in messages:
            if not isinstance(message, dict) or set(message) != {"role", "content"}:
                raise ValueError("Each message requires only role and content")
            if message["role"] not in {"system", "user", "assistant"}:
                raise ValueError("Unsupported message role")
            if not isinstance(message["content"], str):
                raise ValueError("Message content must be text")
        rendered = self._tokenizer.apply_chat_template(
            copy.deepcopy(messages),
            chat_template=self._template,
            tokenize=False,
            add_generation_prompt=True,
            enable_thinking=self.model_config["thinking"] == "enabled",
        )
        if not isinstance(rendered, str):
            raise ValueError("Native chat template did not render text")
        encoded = self._tokenizer(
            rendered, add_special_tokens=False, truncation=False, return_attention_mask=False
        )
        ids = _token_ids(encoded["input_ids"], "input_token_ids")
        self._check_context(len(ids))
        return {
            "rendered_prompt": rendered,
            "input_token_ids": ids,
            "input_tokens": len(ids),
            "template_sha256": self._template_sha256,
            "reasoning_prefix_open": bool(re.search(r"<think>\s*\Z", rendered)),
            "input_truncated": False,
        }

    def _check_context(self, input_tokens: int) -> None:
        required = input_tokens + self.generation_config["max_new_tokens"]
        if required > self.model_config["context_limit"]:
            raise ValueError(
                f"Input ({input_tokens}) plus generation budget "
                f"({self.generation_config['max_new_tokens']}) exceeds context_limit "
                f"({self.model_config['context_limit']}); input was not truncated"
            )

    def generate(self, prepared: dict) -> dict:
        """Convenience API; persisted research runs use the two stages below."""
        return self.decode_tokens(prepared, self.generate_tokens(prepared))

    def generate_tokens(self, prepared: dict) -> dict:
        if not self._model_loaded:
            raise RuntimeError("Tokenizer-only recovery cannot generate")
        if prepared.get("template_sha256") != self._template_sha256:
            raise ValueError("Prepared prompt template identity mismatch")
        ids = _token_ids(prepared.get("input_token_ids"), "input_token_ids")
        if prepared.get("input_tokens") != len(ids):
            raise ValueError("Prepared input token count mismatch")
        self._check_context(len(ids))
        input_ids = self._torch.tensor([ids], dtype=self._torch.long, device=self._device)
        attention_mask = self._torch.ones_like(input_ids)
        self._transformers.set_seed(self.generation_config["seed"])
        if self._device == "cuda":
            self._torch.cuda.synchronize()
        started = time.perf_counter()
        with self._torch.inference_mode():
            # A fresh configuration and no past_key_values/cache_params/state.
            # Only this prompt's tensors are passed; returned cache is not kept.
            output = self._model.generate(
                input_ids=input_ids,
                attention_mask=attention_mask,
                generation_config=self._new_generation_config(),
            )
        sequences = getattr(output, "sequences", output)
        # Copy the complete backend return before checking cardinality, prefix,
        # or token budget. The runner persists this capture before decode_tokens.
        sequences = sequences.tolist() if hasattr(sequences, "tolist") else sequences
        # Tensor.tolist() transfers GPU token IDs to host memory. Keep this
        # shortest available path ahead of other post-generation work.
        elapsed = time.perf_counter() - started
        return {"capture_schema_version": 1, "backend_sequences": sequences, "generation_seconds": elapsed}

    def decode_tokens(self, prepared: dict, capture: dict) -> dict:
        if capture.get("capture_schema_version") != 1:
            raise ValueError("Unsupported token capture schema")
        if prepared.get("template_sha256") != self._template_sha256:
            raise ValueError("Prepared prompt template identity mismatch")
        ids = _token_ids(prepared.get("input_token_ids"), "input_token_ids")
        if prepared.get("input_tokens") != len(ids):
            raise ValueError("Prepared input token count mismatch")
        self._check_context(len(ids))
        sequences = capture["backend_sequences"]
        if not isinstance(sequences, list):
            raise RuntimeError("Expected backend token sequences as a list")
        if len(sequences) != 1:
            raise RuntimeError("Expected exactly one generated sequence")
        sequence = _token_ids(sequences[0], "generated sequence")
        if sequence[:len(ids)] != ids:
            raise RuntimeError("Generated sequence does not preserve the complete input prefix")
        generated = sequence[len(ids):]
        if len(generated) > self.generation_config["max_new_tokens"]:
            raise RuntimeError("Backend exceeded the configured generation budget")
        eos_ids = set(self.model_config["eos_token_ids"])
        ended_with_eos = bool(generated and generated[-1] in eos_ids)
        # EOS takes priority: a naturally emitted EOS on the last allowed token
        # is still EOS termination, not evidence of budget truncation.
        if ended_with_eos:
            termination = "eos"
        elif len(generated) == self.generation_config["max_new_tokens"]:
            termination = "max_new_tokens"
        else:
            termination = "unknown"
        content_ids = list(generated)
        while content_ids and content_ids[-1] in eos_ids:
            content_ids.pop()
        decode_kwargs = {"skip_special_tokens": False, "clean_up_tokenization_spaces": False}
        return {
            "raw_output": self._tokenizer.decode(generated, **decode_kwargs),
            "output_text": self._tokenizer.decode(content_ids, **decode_kwargs),
            "generated_token_ids": generated,
            "generated_tokens": len(generated),
            "ended_with_eos": ended_with_eos,
            "termination_reason": termination,
            "generation_seconds": capture["generation_seconds"],
        }

    def metadata(self) -> dict:
        if not self._model_loaded:
            return {"package_versions": dict(self._package_versions),
                    "tokenizer_class": type(self._tokenizer).__name__,
                    "template_sha256": self._template_sha256}
        gpu = None
        if self._device == "cuda":
            properties = self._torch.cuda.get_device_properties(self._torch.cuda.current_device())
            gpu = {
                "name": properties.name,
                "total_memory_bytes": int(properties.total_memory),
                "compute_capability": [properties.major, properties.minor],
            }
        return {
            "adapter": "transformers_native_v1",
            "package_versions": dict(self._package_versions),
            "model_class": type(self._model).__name__,
            "tokenizer_class": type(self._tokenizer).__name__,
            "device": self._device,
            "actual_model_device": str(self._model.device),
            "dtype": self.model_config["dtype"],
            "actual_model_dtype": str(self._model.dtype),
            "quantization": self.model_config["quantization"],
            "quantization_inspection": copy.deepcopy(self._quantization_inspection),
            "gpu": gpu,
            "torch_cuda_version": getattr(self._torch.version, "cuda", None),
            "template_sha256": self._template_sha256,
            "thinking_requested": self.model_config["thinking"],
            "thinking_template_kwarg": "enable_thinking",
            "context_limit": self.model_config["context_limit"],
            "native_context_limit": self._native_context_limit,
            "native_context_limit_sources": dict(self._native_context_limits),
            "resolved_generation_config": copy.deepcopy(self._resolved_generation_config),
            "checkpoint_generation_defaults_used": False,
            "cache_policy": "within_prompt_only_no_past_or_state_passed_between_calls",
            "seed_policy": "reset_before_each_prompt_greedy_not_cross_hardware_bitwise_guarantee",
        }
