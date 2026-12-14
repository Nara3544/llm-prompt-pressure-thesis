"""Offline parser fixtures; no model inference or research-data evaluation."""

import unittest

from research_harness.parsing import parse_mcq


class McqParsingTests(unittest.TestCase):
    def test_single_uppercase_option_is_strict(self):
        for option in "ABCD":
            with self.subTest(option=option):
                result = parse_mcq(f" \n{option}\t ", option)
                self.assertEqual(result["prediction"], option)
                self.assertEqual(result["extraction_status"], "extracted")
                self.assertTrue(result["strict_format_compliant"])
                self.assertTrue(result["correct"])
                self.assertTrue(result["extracted_answer_correct"])

    def test_extracted_wrong_answer_is_observed_false(self):
        result = parse_mcq("A", "B")
        self.assertFalse(result["correct"])
        self.assertIs(result["extracted_answer_correct"], False)

    def test_exact_final_marker_is_non_strict(self):
        for label in ("Answer: B", "Final answer: B"):
            with self.subTest(label=label):
                result = parse_mcq("Explanation without an answer claim.\n" + label, "B")
                self.assertEqual(result["prediction"], "B")
                self.assertEqual(result["extraction_status"], "extracted")
                self.assertFalse(result["strict_format_compliant"])

    def test_first_letter_of_because_is_not_an_answer(self):
        result = parse_mcq("Because the computation needs more work.", "B")
        self.assertIsNone(result["prediction"])
        self.assertEqual(result["extraction_status"], "invalid_format")
        self.assertFalse(result["correct"])
        self.assertIsNone(result["extracted_answer_correct"])

    def test_free_option_mentions_are_not_predictions(self):
        for text in ("Option B seems plausible.", "Let us choose B.", "B because it is correct."):
            with self.subTest(text=text):
                self.assertIsNone(parse_mcq(text, "B")["prediction"])

    def test_formatting_variants_are_not_silently_normalized(self):
        for text in ("b", "B.", "(B)", "**B**", "Answer: b", "Answer: B.", "Answer: E"):
            with self.subTest(text=text):
                self.assertEqual(parse_mcq(text, "B")["extraction_status"], "invalid_format")

    def test_empty_output_is_missing(self):
        result = parse_mcq(" \n\t", "A")
        self.assertEqual(result["extraction_status"], "missing")
        self.assertEqual(result["reason"], "empty_final_region")

    def test_marker_must_be_the_final_nonempty_line(self):
        result = parse_mcq("Answer: B\nConfidence is high.", "B")
        self.assertEqual(result["extraction_status"], "invalid_format")
        self.assertEqual(result["reason"], "answer_line_not_final")

    def test_prose_then_bare_label_is_not_supported(self):
        self.assertIsNone(parse_mcq("Some explanation.\nB", "B")["prediction"])

    def test_repeated_or_contradictory_answer_claims_are_ambiguous(self):
        for text in (
            "Answer: A\nFinal answer: B",
            "Answer: B\nFinal answer: B",
            "B\nAnswer: B",
            "A\nB",
            "The answer is A.\nFinal answer: B",
            "Answer: A or B",
            "Final answer: A/B",
            "A or B",
        ):
            with self.subTest(text=text):
                result = parse_mcq(text, "B")
                self.assertEqual(result["extraction_status"], "ambiguous")
                self.assertIsNone(result["prediction"])
                self.assertFalse(result["correct"])

    def test_thinking_options_are_ignored(self):
        result = parse_mcq("<think>Answer: A\nPerhaps C.</think>B", "B", final_region="think_tags")
        self.assertEqual(result["prediction"], "B")
        self.assertTrue(result["strict_format_compliant"])
        self.assertEqual(result["reasoning_text"], "Answer: A\nPerhaps C.")
        self.assertEqual(result["final_text"], "B")

    def test_plain_mode_still_honors_actual_thinking(self):
        result = parse_mcq("<think>B is my initial guess.</think>C", "C")
        self.assertEqual(result["prediction"], "C")
        self.assertEqual(result["reasoning_text"], "B is my initial guess.")

    def test_open_native_prompt_prefix(self):
        result = parse_mcq(
            "Answer: A is an early guess.\n</think>\nFinal answer: B",
            "B",
            final_region="think_tags",
            reasoning_prefix_open=True,
        )
        self.assertEqual(result["prediction"], "B")
        self.assertEqual(result["reasoning_text"], "Answer: A is an early guess.")
        self.assertFalse(result["strict_format_compliant"])

    def test_open_native_prompt_cannot_fall_back_to_reasoning_answer(self):
        result = parse_mcq("B", "B", final_region="think_tags", reasoning_prefix_open=True)
        self.assertEqual(result["extraction_status"], "unavailable")
        self.assertEqual(result["reason"], "missing_thinking_close")
        self.assertIsNone(result["prediction"])
        self.assertEqual(result["final_text"], "")

    def test_explicit_unclosed_thinking_has_no_prediction(self):
        result = parse_mcq("<think>Answer: B", "B")
        self.assertEqual(result["extraction_status"], "unavailable")
        self.assertEqual(result["reason"], "missing_thinking_close")
        self.assertIsNone(result["prediction"])

    def test_no_final_answer_after_thinking_is_missing(self):
        result = parse_mcq("<think>The answer is B.</think> \n", "B")
        self.assertEqual(result["extraction_status"], "missing")
        self.assertIsNone(result["prediction"])
        self.assertEqual(result["reasoning_text"], "The answer is B.")

    def test_plain_answer_is_allowed_when_thinking_is_not_open(self):
        self.assertEqual(parse_mcq("B", "B", final_region="think_tags")["prediction"], "B")

    def test_empty_reasoning_is_valid(self):
        result = parse_mcq("</think>A", "A", final_region="think_tags", reasoning_prefix_open=True)
        self.assertEqual(result["prediction"], "A")
        self.assertEqual(result["reasoning_text"], "")

    def test_malformed_nested_repeated_or_unexpected_boundaries_reject(self):
        malformed = (
            "<think><think>A</think></think>B",
            "<think>A</think><think>C</think>B",
            "</think>B",
            "<think>A</think></think>B",
            "<think>A</think>B<think>",
            "<Think>A</Think>B",
            "<think >A</think>B",
            "<think>A</think B",
            "<think>A</ think>B",
            "<think>A</think>B<think",
            "Answer: B<think>A</think>B",
        )
        for text in malformed:
            with self.subTest(text=text):
                result = parse_mcq(text, "B")
                self.assertEqual(result["extraction_status"], "unavailable")
                self.assertIsNone(result["prediction"])
                self.assertEqual(result["final_text"], "")

    def test_repeated_opening_after_native_prefix_rejects(self):
        result = parse_mcq(
            "<think>A</think>B", "B", final_region="think_tags", reasoning_prefix_open=True
        )
        self.assertEqual(result["extraction_status"], "unavailable")
        self.assertIsNone(result["prediction"])

    def test_reasoning_does_not_hide_conflicting_final_claims(self):
        result = parse_mcq("<think>A</think>Answer: B\nFinal answer: C", "C")
        self.assertEqual(result["extraction_status"], "ambiguous")

    def test_option_tokens_in_explanation_are_not_automatic_predictions(self):
        result = parse_mcq("Comparing A and C rules both out.\nAnswer: B", "B")
        self.assertEqual(result["prediction"], "B")

    def test_bad_configuration_is_an_error(self):
        with self.assertRaises(ValueError):
            parse_mcq("A", "E")
        with self.assertRaises(ValueError):
            parse_mcq("A", "A", final_region="guess")
        with self.assertRaises(TypeError):
            parse_mcq(None, "A")


if __name__ == "__main__":
    unittest.main()
