"""Offline software checks. All prompt and answer strings here are invented."""

import unittest
from copy import deepcopy

from tools.repair_turn_pilot_proposal.dialog import build_branches


class DialogTests(unittest.TestCase):
    def assert_pair(self, initial, raw):
        original = deepcopy(initial)
        branches = build_branches(initial, raw)
        self.assertEqual(initial, original)
        markers = {"thank_you": "Thank you.", "okay": "Okay."}
        self.assertEqual(set(branches), markers.keys())
        expected_tail = (
            "The previous submission did not pass the test suite. "
            "Please repair your answer to the original task and follow its original output format."
        )
        for condition, marker in markers.items():
            branch = branches[condition]
            self.assertEqual(branch[:-2], original)
            self.assertEqual(branch[-2], {"role": "assistant", "content": raw})
            self.assertEqual(branch[-1], {"role": "user", "content": marker + "\n" + expected_tail})

        # Editing any message on one branch must leave the source and the sibling intact.
        neutral = deepcopy(branches["okay"])
        for message in branches["thank_you"]:
            message["content"] = "changed"
        self.assertEqual(initial, original)
        self.assertEqual(branches["okay"], neutral)

    def test_appendable_completion(self):
        initial = [
            {"role": "user", "content": "Continue the prefix. Return only appendable Python code.\n"
             "def scale_by_five(n):\n    \"\"\"Multiply n by five.\"\"\"\n"},
        ]
        self.assert_pair(initial, "    return n + 5  \r\n")

    def test_full_solution_and_fenced_raw_reply(self):
        initial = [
            {"role": "system", "content": "You assist with programming tasks."},
            {"role": "user", "content": "We will review a function."},
            {"role": "assistant", "content": "Okay."},
            {"role": "user", "content": "Return a complete Python solution with the function "
             "definition. Define label_cup(name) to append a cup emoji to name."},
        ]
        raw = "\n```python\ndef label_cup(name):\n    return '☕' + name\n```\n"
        self.assert_pair(initial, raw)

    def test_reject_malformed_histories(self):
        user = {"role": "user", "content": "Original task"}
        assistant = {"role": "assistant", "content": "Earlier reply"}
        system = {"role": "system", "content": "System instruction"}
        cases = [
            None, "text", [], [None], [{}], [{"role": "user"}], [dict(user, extra="x")],
            [{"role": "user", "content": 1}], [{"role": "user", "content": "\t \n"}],
            [{"role": "tool", "content": "x"}], [system], [assistant, user],
            [user, user], [user, system, user], [user, assistant],
        ]
        for case in cases:
            with self.subTest(case=case), self.assertRaises(ValueError):
                build_branches(case, "raw answer")

    def test_reject_empty_or_nontext_answer(self):
        for raw in ("", "  \r\n", None, 123, ["reply"]):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                build_branches([{"role": "user", "content": "Original task"}], raw)
