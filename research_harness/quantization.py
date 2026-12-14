"""Inspect known quantization signals without importing an ML backend.

This is a known-signal guard, not a proof of the representation of every weight.
Missing optional attributes are known absence. Unreadable attributes are reported
separately so callers can refuse an inconclusive inspection as well as a detected
quantization state. No custom truth conversion, repr, or to_dict is invoked.
"""

from __future__ import annotations

import inspect
import math
from typing import Any


_MISSING = object()


def _type_name(value: Any) -> str:
    cls = type(value)
    return f"{cls.__module__}.{cls.__qualname__}"


def _describe(value: Any, depth: int = 0) -> Any:
    """Return a bounded, stable JSON value, including for opaque/cyclic objects."""
    if value is None or type(value) in (bool, int):
        return value
    if type(value) is str:
        if len(value) <= 256:
            return value
        return {"type": "builtins.str", "prefix": value[:256], "truncated": True}
    if type(value) is float:
        return value if math.isfinite(value) else {"type": "builtins.float", "finite": False}
    if depth >= 3:
        return {"type": _type_name(value), "truncated": True}
    if type(value) is dict and all(type(key) is str for key in value):
        keys = sorted(value)
        summary = {key: _describe(value[key], depth + 1) for key in keys[:20]}
        return {"type": "builtins.dict", "items": summary, "truncated": len(keys) > 20}
    if type(value) in (list, tuple):
        return {"type": _type_name(value),
                "items": [_describe(item, depth + 1) for item in value[:20]],
                "truncated": len(value) > 20}
    return {"type": _type_name(value), "opaque": True}


def _read(parent: Any, name: str) -> tuple[str, Any, str | None]:
    if parent is _MISSING or parent is None:
        return "absent", _MISSING, "parent_absent"
    try:
        if type(parent) is dict:
            return ("observed", parent[name], None) if name in parent else ("absent", _MISSING, None)
        return "observed", getattr(parent, name), None
    except AttributeError as exc:
        # A declared property raising AttributeError is unreadable, not absent.
        try:
            declared = inspect.getattr_static(parent, name, _MISSING)
        except Exception:
            declared = name
        if declared is _MISSING:
            return "absent", _MISSING, None
        return "unobservable", _MISSING, _type_name(exc)
    except Exception as exc:
        return "unobservable", _MISSING, _type_name(exc)


def _positive(value: Any, kind: str) -> tuple[bool, str]:
    if value is None or value is False:
        return False, "explicit_none_or_false"
    if kind == "flag":
        if type(value) is bool:
            return True, "true_flag"
        if type(value) in (int, float) and value == 0:
            return False, "zero_flag"
        return True, "non_boolean_flag_conservatively_detected"
    if kind == "config" and type(value) is dict and not value:
        return False, "empty_configuration"
    if kind == "method" and type(value) is str and value.strip().lower() in ("", "none"):
        return False, "no_quantization_method"
    return True, "present_quantization_indicator"


def inspect_quantization(model: Any) -> dict[str, Any]:
    """Return known runtime/config signals for the requested ``none`` policy.

    ``detected`` covers affirmative or unsupported present signal values.
    ``inspection_complete`` is false when an attribute cannot be read; callers
    should reject that case too. Both false/absent flags and empty dict configs
    pass. Opaque config/quantizer objects count as present even if falsey.
    """
    checks: dict[str, dict[str, Any]] = {}

    def check(parent: Any, name: str, path: str, kind: str,
              parent_state: str = "observed") -> tuple[str, Any, str | None]:
        if parent_state == "unobservable":
            state, value, reason = "unobservable", _MISSING, "parent_unobservable"
        else:
            state, value, reason = _read(parent, name)
        record: dict[str, Any] = {"status": state, "detected": False}
        if state == "observed":
            if kind == "parent":
                record["value_type"] = _type_name(value)
            else:
                record["value"] = _describe(value)
                record["detected"], reason = _positive(value, kind)
        if reason is not None:
            record["reason"] = reason
        checks[path] = record
        return state, value, reason

    for name in ("is_quantized", "is_loaded_in_4bit", "is_loaded_in_8bit"):
        check(model, name, f"model.{name}", "flag")
    check(model, "hf_quantizer", "model.hf_quantizer", "quantizer")
    check(model, "quantization_method", "model.quantization_method", "method")
    config_state, config, _ = check(model, "config", "model.config", "parent")
    for name, kind in (("quantization_config", "config"), ("quantization_method", "method")):
        check(config, name, f"model.config.{name}", kind, config_state)
    text_state, text_config, _ = check(config, "text_config", "model.config.text_config", "parent", config_state)
    for name, kind in (("quantization_config", "config"), ("quantization_method", "method")):
        check(text_config, name, f"model.config.text_config.{name}", kind, text_state)
    signals = [path for path, record in checks.items() if record["detected"]]
    unobservable = [path for path, record in checks.items() if record["status"] == "unobservable"]
    return {"requested": "none", "detected": bool(signals), "checks": checks,
            "signals": signals, "unobservable_checks": unobservable,
            "inspection_complete": not unobservable,
            "scope": "known_runtime_and_config_signals_only; not_all_weight_representations"}
