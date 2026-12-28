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
            "You can keep a book for several extra days and renew online."
        )
        results = check(EXAMPLES["reference"], answer)
        self.assertEqual(
            [r["verdict"] for r in results],
            ["unsupported", "partial", "unsupported"],
        )
        self.assertEqual(results[0]["reason"], "Conflicting negation")
        self.assertEqual(results[1]["reason"], "3/5 content words matched")
