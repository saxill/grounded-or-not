"""Check answer sentences against a plain-text policy."""

import argparse
import json
import re
from pathlib import Path


STOPWORDS = set("""
    a an the and or but if to of for from in on at by with as
    i we you they it my our your their this that these those
    am is are was were be been being do does did have has had can may will
""".split())
NEGATIONS = {"no", "not", "never", "without", "neither", "nor"}
NUMBER_WORDS = {
    word: str(n) for n, word in enumerate(
        "one two three four five six seven eight nine ten eleven twelve".split(), 1
    )
}
PARTIAL_THRESHOLD = 0.60
ENTAILMENT_THRESHOLD = 0.90

# Keep ranges, fractions and compound numbers together as literal tokens.
# Only a standalone number can then trigger the week-to-day conversion.
NUMBER_PART = (
    rf"(?:\d+(?:[.,]\d+)*|{'|'.join(NUMBER_WORDS)}|"
    r"thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|"
    r"twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|"
    r"(?:hundred|thousand|million)(?:\s+and)?|(?:and\s+a\s+)?half|thirds?|quarters?)"
)
RANGE_SEPARATOR = r"(?:\s+weeks?)?(?:\s*[-‐‑–—]\s*|\s+(?:to|through)\s+)"
TOKENS = re.compile(
    rf"\bbetween\s+{NUMBER_PART}(?:\s+weeks?)?\s+and\s+{NUMBER_PART}\b"
    rf"|\b{NUMBER_PART}(?:(?:{RANGE_SEPARATOR}|\s*[/⁄]\s*|\s+){NUMBER_PART})+\b"
    r"|\d+(?:[.,]\d+)*%?|\w+"
)


def sentences(text):
    return [s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s]


def normalize_numbers(tokens):
    words = []
    for token in tokens:
        word = token.casefold()
        if word in {"week", "weeks"} and words and words[-1].isdecimal():
            words[-1] = str(int(words[-1]) * 7)
            token = "days"
        words.append(NUMBER_WORDS.get(word, token))
    return words


def content_words(sentence):
    text = re.sub(r"\b(?:cannot|\w+n['’]t)\b", "not", sentence.casefold())
    return set(normalize_numbers(TOKENS.findall(text))) - STOPWORDS


def nli_text(sentence):
    # Retain word order, punctuation and stopwords for the model.
    parts = re.split(f"({TOKENS.pattern})", sentence, flags=re.IGNORECASE)
    parts[1::2] = normalize_numbers(parts[1::2])
    return "".join(parts)


def numbers(words):
    return {word for word in words if word[0].isdigit()}


def judge(claim, references, nli=None):
    words = content_words(claim)
    candidate, ref = max(
        references, key=lambda pair: len(words & pair[1]), default=("", set())
    )
    matches = len(words & ref)
    evidence = candidate if matches else ""
    score = matches / len(words) if words else 0
    ref_numbers = numbers(ref)
    number_conflict = bool(ref_numbers) and not numbers(words).issubset(ref_numbers)
    negation_conflict = bool(words & NEGATIONS) != bool(ref & NEGATIONS)
    reason = f"{matches}/{len(words)} content words matched"

    if matches == 0:
        verdict = "unsupported"
        if not words:
            reason = "No content words"
    elif number_conflict:
        verdict, reason = "unsupported", "Conflicting numbers"
    elif negation_conflict:
        verdict, reason = "unsupported", "Conflicting negation"
    elif score == 1:
        verdict = "supported"
    elif score >= PARTIAL_THRESHOLD:
        verdict = "partial"
    else:
        verdict = "unsupported"

    if (
        nli is not None and verdict != "supported"
        and words and ref and not (number_conflict or negation_conflict)
    ):
        scores = nli(nli_text(candidate), nli_text(claim))
        if (
            scores and max(scores, key=scores.get) == "entailment"
            and scores["entailment"] >= ENTAILMENT_THRESHOLD
        ):
            verdict, evidence = "supported", candidate
            reason = f"NLI entailment ({scores['entailment']:.1%})"

    return {"claim": claim, "verdict": verdict, "evidence": evidence, "reason": reason}


def check(reference, answer, required="", *, nli=None):
    references = [(s, content_words(s)) for s in sentences(reference)]
    answer_sentences = sentences(answer)
    claims = [judge(claim, references, nli) for claim in answer_sentences]
    facts = [line.strip() for line in required.splitlines() if line.strip()]
    if not facts:
        return claims

    # For coverage the answer supplies the evidence, not the policy.
    evidence = [(s, content_words(s)) for s in answer_sentences]
    coverage = []
    for fact in facts:
        result = judge(fact, evidence, nli)
        status = "covered" if result["verdict"] == "supported" else "missing"
        coverage.append({"fact": fact, "status": status, "reason": result["reason"]})
    return {"claims": claims, "required_facts": coverage}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("answer", type=Path)
    parser.add_argument("--required", type=Path, metavar="FILE", help="One required fact per line")
    parser.add_argument("--nli", action="store_true", help="Check rewordings with a local NLI model")
    args = parser.parse_args()
    reference = args.reference.read_text(encoding="utf-8")
    answer = args.answer.read_text(encoding="utf-8")
    required = args.required.read_text(encoding="utf-8") if args.required else ""
    nli = None
    if args.nli:
        try:
            from local_nli import load_scorer
            nli = load_scorer()
        except ImportError:
            parser.error("--nli needs optional packages. Run python -m pip install -r requirements-nli.txt")
        except OSError as exc:
            parser.error(f"Unable to load the local NLI model: {exc}")
    results = check(reference, answer, required, nli=nli)
    print(json.dumps(results, ensure_ascii=False, indent=2))
