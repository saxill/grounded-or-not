import json
import unittest
from pathlib import Path

from checker import check, content_words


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

    def test_required_fact_covered(self):
        answer = "The library is open. You can keep a book for two weeks."
        fact = EXAMPLES["supported"]
        result = check(EXAMPLES["reference"], answer, fact)
        self.assertEqual(result["claims"], check(EXAMPLES["reference"], answer))
        self.assertEqual(result["required_facts"][0]["status"], "covered")

    def test_required_facts_missing(self):
        omitted = "Food is not allowed in the reading room."
        partial = EXAMPLES["partial"]
        required = f"{omitted}\n\n{partial}"
        result = check(EXAMPLES["reference"], EXAMPLES["supported"], required)
        self.assertEqual(
            [(r["fact"], r["status"]) for r in result["required_facts"]],
            [(omitted, "missing"), (partial, "missing")],
        )

    def test_required_fact_conflicting_number(self):
        result = check(EXAMPLES["reference"], EXAMPLES["unsupported"], EXAMPLES["supported"])
        fact, = result["required_facts"]
        self.assertEqual(fact["status"], "missing")
        self.assertEqual(fact["reason"], "Conflicting numbers")

    def test_week_range(self):
        for span in ("2 to 3", "2-3", "2–3", "two to three", "between 2 and 3"):
            with self.subTest(span=span):
                policy = f"Processing takes {span} weeks."
                self.assertIn(span, content_words(policy))
                result, = check(policy, "Processing takes 2 to 21 days.")
                self.assertEqual(result["verdict"], "unsupported")

    def test_fractional_week(self):
        for fraction in ("1/2", "1 / 2", "1⁄2", "one-half"):
            with self.subTest(fraction=fraction):
                policy = f"Loans last {fraction} week."
                self.assertIn(fraction, content_words(policy))
                result, = check(policy, "Loans last 14 days.")
                self.assertEqual(result["verdict"], "unsupported")

    def test_compound_number(self):
        for number in ("twenty-one", "twenty one", "one hundred and one"):
            with self.subTest(number=number):
                policy = f"You must wait {number} weeks."
                self.assertIn(number, content_words(policy))
                result, = check(policy, "You must wait 7 days.")
                self.assertEqual(result["verdict"], "unsupported")
