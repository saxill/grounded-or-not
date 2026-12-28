"""Optional CPU-only NLI scorer. Imported only by the --nli CLI path."""

import json
from math import exp
from pathlib import Path

from huggingface_hub import hf_hub_download
from onnxruntime import InferenceSession
from tokenizers import Tokenizer


MODEL = "cross-encoder/nli-deberta-v3-xsmall"
REVISION = "a150876415327c80daeff35ca6f68f5ed8cf5c24"


def load_scorer():
    def model_file(name):
        return hf_hub_download(MODEL, name, revision=REVISION, token=False)

    config = json.loads(Path(model_file("config.json")).read_text(encoding="utf-8"))
    labels = config["id2label"]
    tokenizer = Tokenizer.from_file(model_file("tokenizer.json"))
    model = InferenceSession(
        model_file("onnx/model_quint8_avx2.onnx"), providers=["CPUExecutionProvider"]
    )

    def score(premise, hypothesis):
        pair = tokenizer.encode(premise, hypothesis)
        if len(pair.ids) > config["max_position_embeddings"]:
            return {}  # Never decide from a truncated claim or premise.
        inputs = {"input_ids": [pair.ids], "attention_mask": [pair.attention_mask]}
        logits = model.run(["logits"], inputs)[0][0].tolist()
        peak = max(logits)
        weights = [exp(value - peak) for value in logits]
        total = sum(weights)
        return {labels[str(i)]: weight / total for i, weight in enumerate(weights)}

    return score
