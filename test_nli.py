import os
import unittest
from unittest.mock import Mock

from checker import check


POLICY = "You can keep a book for 14 days."
REWORDING = "You may hold on to a book for two weeks."
BRANCH = "You can keep a book for 14 days at any branch."
CONFLICT = "You can keep a book for 30 days."


class NliTests(unittest.TestCase):
    def test_overrides_and_supported_claims_skip_nli(self):
        answer = f"{CONFLICT} You cannot keep a book for 14 days. {POLICY}"
        scorer = Mock(side_effect=AssertionError("NLI must not run"))
        self.assertEqual(check(POLICY, answer, nli=scorer), check(POLICY, answer))

    def test_only_high_confidence_entailment_can_upgrade(self):
        for scores in (
            {"neutral": 0.99, "entailment": 0.01},
            {"contradiction": 0.99, "entailment": 0.01},
            {"entailment": 0.89, "neutral": 0.11},
            {},  # Pair too long for the model.
        ):
            with self.subTest(scores=scores):
                scorer = Mock(return_value=scores)
                self.assertEqual(check(POLICY, BRANCH, nli=scorer), check(POLICY, BRANCH))
                scorer.assert_called_once_with(POLICY, BRANCH)

    def test_unsupported_rewording(self):
        claim = "Borrowing is permitted."
        reference = "You may take books home."
        self.assertEqual(check(reference, claim)[0]["verdict"], "unsupported")
        scorer = Mock(return_value={"entailment": 0.95, "neutral": 0.05})
        result, = check(reference, claim, nli=scorer)
        self.assertEqual(result["verdict"], "supported")
        self.assertEqual(result["evidence"], reference)

    @unittest.skipUnless(os.environ.get("RUN_NLI_TESTS") == "1", "optional model test")
    def test_local_model_claims_and_required_facts(self):
        from local_nli import load_scorer

        scorer = load_scorer()
        cases = [REWORDING, BRANCH, CONFLICT]
        claims = check(POLICY, " ".join(cases), nli=scorer)
        self.assertEqual([r["verdict"] for r in claims], ["supported", "partial", "unsupported"])
        result = check(POLICY, POLICY, "\n".join(cases), nli=scorer)
        statuses = [fact["status"] for fact in result["required_facts"]]
        self.assertEqual(statuses, ["covered", "missing", "missing"])
