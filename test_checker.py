import json
import unittest
from pathlib import Path

from checker import check


EXAMPLES = json.loads(Path(__file__).with_name("examples.json").read_text(encoding="utf-8"))


class CheckerTests(unittest.TestCase):
    def test_examples(self):
        for expected in ("supported", "unsupported", "partial"):
            with self.subTest(expected=expected):
                results = check(EXAMPLES["reference"], EXAMPLES[expected])
                self.assertEqual([r["verdict"] for r in results], [expected])

    def test_sentence_rules(self):
        answer = (
            "Food is allowed in the reading room. "
            "You can keep a book for several extra days. "
            "You can keep a book for several extra days and renew online. "
            "You can keep a book for two weeks."
        )
        results = check(EXAMPLES["reference"], answer)
        self.assertEqual(
            [r["verdict"] for r in results],
            ["unsupported", "partial", "unsupported", "supported"],
        )
        self.assertEqual(results[0]["reason"], "Conflicting negation")
        self.assertEqual(results[1]["reason"], "3/5 content words matched")

    def test_contradiction(self):
        result, = check(EXAMPLES["reference"], "You cannot keep a book for two weeks.")
        self.assertEqual(result["verdict"], "unsupported")
        self.assertEqual(result["reason"], "Conflicting negation")

    def test_off_topic(self):
        result, = check(EXAMPLES["reference"], "The bus leaves at noon.")
        self.assertEqual(result["verdict"], "unsupported")
        self.assertEqual(result["evidence"], "")
