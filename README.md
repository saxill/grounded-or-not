# Grounded or Not

Check each sentence of an AI answer against a policy.

[Try the live demo](https://saxill.github.io/grounded-or-not/). The page loads Pyodide from a CDN and runs the same `checker.py` in your browser. Your policy and answer stay in the browser.

## Run locally

The command-line checker runs offline with Python 3 and the standard library. From the repository root, run the included library examples with one command.

```sh
python3 checker.py examples/reference.txt examples/answers.txt
```

The three verdicts are `supported`, `unsupported` and `partial`, in that order. Each JSON result includes the claim, verdict, closest policy sentence and reason.

To check your own text, replace the two paths with your UTF-8 policy and answer files, in that order.

## Required facts (optional)

Enter one fact per line in the demo's **Required facts** box or save them in a UTF-8 file and pass it with `--required`. Blank lines are ignored.

```sh
python3 checker.py examples/reference.txt examples/answers.txt --required required.txt
```

The checker compares each fact with the answer's sentences using the same rules it uses for claims. Only `supported` counts as `covered`. A partial match, a contradiction or no match counts as `missing`.

With facts, the CLI returns the usual results under `claims` and a `required_facts` list with each fact, status and reason. Omit the file or leave it blank to get the original list of claims.

## Recognize rewordings with `--nli` (CLI only)

The optional flag uses [DeBERTa v3 xsmall](https://huggingface.co/cross-encoder/nli-deberta-v3-xsmall) on your CPU. The first run downloads about 96 MB of model and tokenizer files from Hugging Face. Later runs can use the local cache offline. Your text stays on your machine.

To use the tested Python 3.12 setup, run these commands from the repository root.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-nli.txt
.venv/bin/python checker.py examples/reference.txt examples/answers.txt --nli
```

You can combine `--nli` with `--required`. The browser demo and the CLI without `--nli` use only the original rules and need none of these packages.

After normalizing numbers and weeks, the model checks whether the best matching sentence implies the claim or required fact. Only a top prediction of entailment with at least 90% confidence can upgrade `partial` or `unsupported` to `supported`. Neutral and contradiction predictions leave the verdict unchanged. Conflicting numbers or negation always block an upgrade. Pairs longer than 512 model tokens keep their original verdict.

For example, given “You can keep a book for 14 days”, the model supports “You may hold on to a book for two weeks”. Adding “at any branch” to the original claim remains `partial`, and changing the loan period to 30 days remains `unsupported`.

## Rules

1. Split both texts at a period, question mark or exclamation mark followed by whitespace. Keep clauses together.
2. Ignore case, convert number words from “one” through “twelve” to digits and convert whole weeks to days in both texts. For example, “two weeks” and “14 days” match. Remove the stopwords listed in `checker.py` and count each distinct content word once.
3. Divide the number of shared words by the number of claim words. Use the highest score from any single policy sentence. The first sentence wins ties.
4. A conflict overrides the score. When both sentences contain numbers, any claim number missing from the matched sentence means **unsupported**. Negation in only one sentence also means **unsupported**. The checker recognizes `no`, `not`, `never`, `without`, `neither`, `nor`, `cannot` and contractions ending in `n't`.

| Overlap without a conflict | Verdict |
| --- | --- |
| 100% | supported |
| At least 60% and below 100% | partial |
| Below 60%, no content words or no reference | unsupported |

## Limitations

A reworded fact may be marked `missing` even when the answer includes it.

The checker leaves ranges (“2 to 3 weeks”), fractions (“1/2 week”) and compound number words (“twenty-one weeks”) as written. It compares these expressions literally and does no arithmetic on them. Equivalent wording can therefore get a different verdict.

The default checker misses rewordings such as “hold on to” for “keep”. It marks “You may hold on to a book for two weeks” as **partial** against “You can keep a book for 14 days”. After conversion, “book”, “14” and “days” match, but “hold” does not (3/4, or 75%). The optional model can also make mistakes, even at high confidence.

Word overlap can also miss omitted restrictions and changes in word order.

## Tests

Run `python3 -m unittest -v` for the standard-library tests. To include the real model test for claims and required facts, run `RUN_NLI_TESTS=1 .venv/bin/python -m unittest -v` after the optional setup.
