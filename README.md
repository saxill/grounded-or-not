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

The checker still misses rewordings such as “hold on to” for “keep”. It marks “You may hold on to a book for two weeks” as **partial** against “You can keep a book for 14 days”. After conversion, “book”, “14” and “days” match, but “hold” does not (3/4, or 75%).

Word overlap can also miss omitted restrictions and changes in word order.

## Tests

Run `python3 -m unittest -v` to check the three library answers in `examples.json` and the sentence and scoring rules.
