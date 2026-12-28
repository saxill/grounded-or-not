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


def sentences(text):
    return [s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s]


def content_words(sentence):
    text = re.sub(r"\b(?:cannot|\w+n['’]t)\b", "not", sentence.casefold())
    words = []
    for token in re.findall(r"\d+(?:[.,]\d+)*%?|\w+", text):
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


def check(reference, answer):
    references = [(s, content_words(s)) for s in sentences(reference)]
    return [judge(claim, references) for claim in sentences(answer)]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("answer", type=Path)
    args = parser.parse_args()
    reference = args.reference.read_text(encoding="utf-8")
    answer = args.answer.read_text(encoding="utf-8")
    results = check(reference, answer)
    print(json.dumps(results, ensure_ascii=False, indent=2))
