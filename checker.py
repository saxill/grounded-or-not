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


def content_words(sentence):
    text = re.sub(r"\b(?:cannot|\w+n['’]t)\b", "not", sentence.casefold())
    words = []
    for token in TOKENS.findall(text):
        if token in {"week", "weeks"} and words and words[-1].isdecimal():
            words[-1] = str(int(words[-1]) * 7)
            token = "days"
        words.append(NUMBER_WORDS.get(token, token))
    return set(words) - STOPWORDS


def numbers(words):
    return {word for word in words if word[0].isdigit()}


def judge(claim, references):
    words = content_words(claim)
    evidence, ref = max(
        references, key=lambda pair: len(words & pair[1]), default=("", set())
    )
    matches = len(words & ref)
    score = matches / len(words) if words else 0
    ref_numbers = numbers(ref)
    reason = f"{matches}/{len(words)} content words matched"

    if matches == 0:
        verdict = "unsupported"
        evidence = ""
        if not words:
            reason = "No content words"
    elif ref_numbers and not numbers(words).issubset(ref_numbers):
        verdict, reason = "unsupported", "Conflicting numbers"
    elif bool(words & NEGATIONS) != bool(ref & NEGATIONS):
        verdict, reason = "unsupported", "Conflicting negation"
    elif score == 1:
        verdict = "supported"
    elif score >= PARTIAL_THRESHOLD:
        verdict = "partial"
    else:
        verdict = "unsupported"

    return {"claim": claim, "verdict": verdict, "evidence": evidence, "reason": reason}


def check(reference, answer, required=""):
    references = [(s, content_words(s)) for s in sentences(reference)]
    answer_sentences = sentences(answer)
    claims = [judge(claim, references) for claim in answer_sentences]
    facts = [line.strip() for line in required.splitlines() if line.strip()]
    if not facts:
        return claims

    # For coverage the answer supplies the evidence, not the policy.
    evidence = [(s, content_words(s)) for s in answer_sentences]
    coverage = []
    for fact in facts:
        result = judge(fact, evidence)
        status = "covered" if result["verdict"] == "supported" else "missing"
        coverage.append({"fact": fact, "status": status, "reason": result["reason"]})
    return {"claims": claims, "required_facts": coverage}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("answer", type=Path)
    parser.add_argument("--required", type=Path, metavar="FILE", help="One required fact per line")
    args = parser.parse_args()
    reference = args.reference.read_text(encoding="utf-8")
    answer = args.answer.read_text(encoding="utf-8")
    required = args.required.read_text(encoding="utf-8") if args.required else ""
    results = check(reference, answer, required)
    print(json.dumps(results, ensure_ascii=False, indent=2))
