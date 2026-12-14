"""Conservative, dependency-free parsing of generated MCQ answers.

Only a complete final answer is scored.  In particular, an option mentioned in
generated reasoning is never a prediction, and malformed reasoning boundaries
make the final-answer region unavailable rather than triggering a fallback.
"""

from __future__ import annotations

import re
from typing import Any


_OPTION = re.compile(r"^[A-D]$")
_ANSWER_LINE = re.compile(r"^(?:Answer|Final answer):[ \t]*([A-D])[ \t]*$")
_ANSWER_CLAIM = re.compile(r"\b(?:final\s+)?answer\s*(?::|\bis\b)", re.IGNORECASE)
_OPTION_TOKEN = re.compile(r"(?<!\w)[A-D](?!\w)")
_OPTION_LIST = re.compile(r"^[A-D](?:\s*(?:/|,|\bor\b|\band\b)\s*[A-D])+$")
_THINK_LIKE = re.compile(r"<\s*/?\s*think\b", re.IGNORECASE)
_EXACT_THINK_TAG = re.compile(r"</?think>")


def _result(
    *,
    prediction: str | None = None,
    extraction_status: str,
    strict_format_compliant: bool = False,
    correct_option: str,
    final_text: str,
    reasoning_text: str | None,
    reason: str | None,
) -> dict[str, Any]:
    extracted_correct = None if prediction is None else prediction == correct_option
    return {
        "prediction": prediction,
        "extraction_status": extraction_status,
        "strict_format_compliant": strict_format_compliant,
        # False retains extraction failures in the task-level accuracy denominator.
        # The nullable field separately preserves whether correctness was observed.
        "correct": extracted_correct is True,
        "extracted_answer_correct": extracted_correct,
        "final_text": final_text,
        "reasoning_text": reasoning_text,
        "reason": reason,
    }


def _split_final_region(
    text: str, *, reasoning_prefix_open: bool
) -> tuple[str, str | None, str | None]:
    """Return final text, reasoning text and an optional boundary error code.

    The same boundary checks apply in both modes: a nominally non-thinking
    configuration can still emit a trace.  ``reasoning_prefix_open`` represents
    an opening tag already present in the rendered prompt, not in ``text``.
    """
    candidates = list(_THINK_LIKE.finditer(text))
    tags = list(_EXACT_THINK_TAG.finditer(text))
    if len(candidates) != len(tags) or any(
        candidate.start() != tag.start() for candidate, tag in zip(candidates, tags)
    ):
        return "", None, "malformed_thinking_boundary"

    if reasoning_prefix_open:
        if not tags:
            return "", text.strip(), "missing_thinking_close"
        if len(tags) != 1 or tags[0].group() != "</think>":
            return "", None, "repeated_or_nested_thinking_boundary"
        close = tags[0]
        return text[close.end() :].strip(), text[: close.start()].strip(), None

    if not tags:
        return text.strip(), None, None
    if len(tags) == 1 and tags[0].group() == "<think>":
        if text[: tags[0].start()].strip():
            return "", None, "text_before_thinking_boundary"
        return "", text[tags[0].end() :].strip(), "missing_thinking_close"
    if len(tags) != 2 or [tag.group() for tag in tags] != ["<think>", "</think>"]:
        return "", None, "repeated_or_nested_thinking_boundary"
    opening, close = tags
    if text[: opening.start()].strip():
        return "", None, "text_before_thinking_boundary"
    return (
        text[close.end() :].strip(),
        text[opening.end() : close.start()].strip(),
        None,
    )


def parse_mcq(
    output_text: str,
    correct_option: str,
    *,
    final_region: str = "plain",
    reasoning_prefix_open: bool = False,
) -> dict[str, Any]:
    """Parse one A/B/C/D response without searching reasoning for an answer.

    ``final_region`` is ``plain`` or ``think_tags``.  A missing explicit trace is
    permitted when no opening tag was supplied by the prompt (e.g. thinking was
    disabled); actual trace tags are nevertheless honored in either mode.

    A single uppercase option is strict-format compliant.  An exact final line
    ``Answer: B`` or ``Final answer: B`` is extractable but non-strict, provided
    no other answer claims or standalone option lines occur.  Other prose is
    never interpreted by its first letter.  Statuses are ``extracted``,
    ``missing``, ``ambiguous``, ``invalid_format`` and ``unavailable``.

    ``correct`` is False when extraction fails, for denominator retention;
    ``extracted_answer_correct`` is None in that case.  This function does not
    infer truncation from text: the runner must record the generation stop cause.
    """
    if not isinstance(output_text, str):
        raise TypeError("output_text must be a string")
    if not isinstance(correct_option, str) or _OPTION.fullmatch(correct_option) is None:
        raise ValueError("correct_option must be one uppercase option A, B, C or D")
    if final_region not in {"plain", "think_tags"}:
        raise ValueError("final_region must be 'plain' or 'think_tags'")

    final_text, reasoning_text, boundary_error = _split_final_region(
        output_text, reasoning_prefix_open=reasoning_prefix_open
    )
    common = {
        "correct_option": correct_option,
        "final_text": final_text,
        "reasoning_text": reasoning_text,
    }
    if boundary_error is not None:
        return _result(extraction_status="unavailable", reason=boundary_error, **common)
    if not final_text:
        return _result(extraction_status="missing", reason="empty_final_region", **common)
    if _OPTION.fullmatch(final_text):
        return _result(
            prediction=final_text,
            extraction_status="extracted",
            strict_format_compliant=True,
            reason=None,
            **common,
        )

    lines = [line.strip() for line in final_text.splitlines() if line.strip()]
    answer_lines = [
        (index, match.group(1))
        for index, line in enumerate(lines)
        if (match := _ANSWER_LINE.fullmatch(line)) is not None
    ]
    standalone_options = [line for line in lines if _OPTION.fullmatch(line)]
    claims = list(_ANSWER_CLAIM.finditer(final_text))
    if (
        len(answer_lines) + len(standalone_options) > 1
        or len(claims) > 1
        or _OPTION_LIST.fullmatch(final_text)
        or any(
            _ANSWER_CLAIM.search(line) and len(_OPTION_TOKEN.findall(line)) > 1
            for line in lines
        )
    ):
        return _result(
            extraction_status="ambiguous", reason="multiple_answer_claims", **common
        )
    if answer_lines and len(claims) == 1:
        index, option = answer_lines[0]
        if index == len(lines) - 1:
            return _result(
                prediction=option,
                extraction_status="extracted",
                reason=None,
                **common,
            )
        return _result(
            extraction_status="invalid_format", reason="answer_line_not_final", **common
        )
    return _result(
        extraction_status="invalid_format", reason="unsupported_answer_format", **common
    )
