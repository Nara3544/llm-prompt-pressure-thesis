"""Known-signal quantization inspection, using standard-library fakes only."""

from __future__ import annotations

import json
from types import SimpleNamespace
import unittest

from research_harness.quantization import inspect_quantization


class QuantizationInspectionTests(unittest.TestCase):
    def test_absent_optional_attributes_are_complete_known_absence(self):
        result = inspect_quantization(SimpleNamespace())
        self.assertEqual(result["requested"], "none")
        self.assertFalse(result["detected"])
        self.assertTrue(result["inspection_complete"])
        self.assertEqual(result["signals"], [])
        self.assertTrue(all(item["status"] == "absent" for item in result["checks"].values()))

    def test_explicit_false_none_and_zero_flags_and_empty_config_pass(self):
        for false_value in (False, None, 0, 0.0):
            with self.subTest(false_value=false_value):
                model = SimpleNamespace(is_quantized=false_value, is_loaded_in_4bit=false_value,
                                        is_loaded_in_8bit=false_value, hf_quantizer=None,
                                        quantization_method="none",
                                        config=SimpleNamespace(quantization_config={}, text_config=None))
                result = inspect_quantization(model)
                self.assertFalse(result["detected"])
                self.assertTrue(result["inspection_complete"])

    def test_each_affirmative_runtime_flag_is_detected(self):
        for name in ("is_quantized", "is_loaded_in_4bit", "is_loaded_in_8bit"):
            with self.subTest(name=name):
                result = inspect_quantization(SimpleNamespace(**{name: True}))
                self.assertTrue(result["detected"])
                self.assertEqual(result["signals"], [f"model.{name}"])

    def test_opaque_falsey_quantizer_is_detected_without_truth_conversion(self):
        class Opaque:
            def __bool__(self):
                raise AssertionError("custom truth conversion must not be called")

            def __repr__(self):
                raise AssertionError("custom repr must not be called")

        result = inspect_quantization(SimpleNamespace(hf_quantizer=Opaque()))
        self.assertTrue(result["detected"])
        self.assertTrue(result["checks"]["model.hf_quantizer"]["value"]["opaque"])
        json.dumps(result, allow_nan=False)

    def test_nonempty_config_detects_even_when_its_flags_are_false(self):
        result = inspect_quantization(SimpleNamespace(config=SimpleNamespace(
            quantization_config={"load_in_4bit": False})))
        self.assertTrue(result["detected"])
        self.assertIn("model.config.quantization_config", result["signals"])

    def test_opaque_configuration_object_is_detected(self):
        result = inspect_quantization(SimpleNamespace(config=SimpleNamespace(
            quantization_config=SimpleNamespace())))
        self.assertTrue(result["detected"])

    def test_mapping_text_configuration_and_methods_are_inspected(self):
        model = SimpleNamespace(config={"text_config": {"quantization_config": {"bits": 4},
                                                        "quantization_method": "custom"},
                                        "quantization_method": "gptq"}, quantization_method="awq")
        result = inspect_quantization(model)
        self.assertEqual(set(result["signals"]), {
            "model.quantization_method", "model.config.quantization_method",
            "model.config.text_config.quantization_config", "model.config.text_config.quantization_method"})

    def test_unsupported_present_flag_is_conservatively_detected(self):
        result = inspect_quantization(SimpleNamespace(is_quantized="false"))
        self.assertTrue(result["detected"])
        self.assertEqual(result["checks"]["model.is_quantized"]["reason"],
                         "non_boolean_flag_conservatively_detected")

    def test_unreadable_flag_is_inconclusive_and_error_message_is_not_serialized(self):
        class Broken:
            @property
            def is_quantized(self):
                raise RuntimeError("unstable details at 0x1234")

        result = inspect_quantization(Broken())
        self.assertFalse(result["detected"])
        self.assertFalse(result["inspection_complete"])
        self.assertEqual(result["unobservable_checks"], ["model.is_quantized"])
        self.assertEqual(result["checks"]["model.is_quantized"]["reason"], "builtins.RuntimeError")
        self.assertNotIn("0x1234", json.dumps(result))

    def test_declared_property_attribute_error_is_not_known_absence(self):
        class Broken:
            @property
            def is_quantized(self):
                raise AttributeError("failed getter")

        result = inspect_quantization(Broken())
        self.assertFalse(result["inspection_complete"])
        self.assertEqual(result["checks"]["model.is_quantized"]["status"], "unobservable")

    def test_unreadable_parent_propagates_to_nested_checks(self):
        class Broken:
            @property
            def config(self):
                raise RuntimeError("inaccessible config")

        result = inspect_quantization(Broken())
        self.assertFalse(result["inspection_complete"])
        self.assertEqual(result["checks"]["model.config.quantization_config"]["reason"], "parent_unobservable")
        self.assertEqual(result["checks"]["model.config.text_config.quantization_config"]["status"], "unobservable")

    def test_cyclic_nonfinite_and_opaque_values_are_bounded_stable_json(self):
        config = {"nonfinite": float("nan"), "opaque": object(), "large": "x" * 300}
        config["cycle"] = config
        model = SimpleNamespace(config=SimpleNamespace(quantization_config=config))
        result = inspect_quantization(model)
        encoded = json.dumps(result, allow_nan=False, sort_keys=True)
        self.assertEqual(encoded, json.dumps(inspect_quantization(model), allow_nan=False, sort_keys=True))
        self.assertNotIn(" at 0x", encoded)
        self.assertTrue(result["detected"])
        self.assertIs(config["cycle"], config)


if __name__ == "__main__":
    unittest.main()
