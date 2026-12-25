"""Read an M6B export and optionally run its five-choice LoRA classifier on CPU."""

import hashlib
import json
import re
from pathlib import Path

MODEL = "Qwen/Qwen2.5-0.5B-Instruct"
DATASET = "3869f4f21675af46bcd6bfced592a94115147606f97d9f5deab92e6e7c200252"
CLASSES = dict(
    zip(
        "ABCDE",
        ("liquidity", "reporting", "concentration", "legal", "insufficient_evidence"),
    )
)


def read_json(path):
    return path.read_text(encoding="utf-8-sig")


def check_export(folder):
    """Check consistency of the user's own local export before loading model weights."""
    root = Path(folder)
    exp = json.loads(read_json(root / "experiment.json"))
    audit = json.loads(read_json(root / "verification.json"))
    cfg = json.loads(read_json(root / "adapter/adapter_config.json"))
    if not all(isinstance(d, dict) for d in (exp, audit, cfg)):
        raise ValueError("Malformed model metadata.")
    revision = exp.get("revision")
    if (
        exp.get("model_id") != MODEL
        or exp.get("mode") != "lora"
        or not isinstance(revision, str)
        or not re.fullmatch("[a-f0-9]{40}", revision)
        or exp.get("labels") != CLASSES
        or not isinstance(exp.get("instruction"), str)
        or not exp["instruction"].strip()
        or exp.get("selected_epoch") not in (1, 2, 3)
    ):
        raise ValueError("Unexpected M6B model, prompt, epoch or label map.")
    expected = {
        "status": "passed",
        "adapter_count": 1,
        "validation_labels_matched": 20,
        "test_labels_matched": 25,
        "dataset_sha256": DATASET,
        "revision": revision,
        "selected_epoch": exp["selected_epoch"],
        "mode": "lora",
    }
    if any(audit.get(k) != v for k, v in expected.items()) or any(
        audit.get(k) is not True
        for k in (
            "base_validation_matches",
            "disabled_validation_matches",
            "review_only",
        )
    ):
        raise ValueError(
            "Inconsistent M6B verification. Keep the whole verified run together."
        )
    data = root / "risk_passages_v1.jsonl"
    if (
        exp.get("dataset_sha256") != DATASET
        or hashlib.sha256(data.read_bytes()).hexdigest() != DATASET
    ):
        raise ValueError("M6B dataset changed.")
    if (
        cfg.get("peft_type") != "LORA"
        or cfg.get("base_model_name_or_path") != MODEL
        or cfg.get("r") != 8
        or cfg.get("task_type") != "CAUSAL_LM"
    ):
        raise ValueError("Unexpected LoRA adapter configuration.")
    for filename in (
        "adapter/adapter_model.safetensors",
        "tokenizer/tokenizer.json",
        "tokenizer/tokenizer_config.json",
        "test_predictions.json",
    ):
        if not (root / filename).is_file() or (root / filename).stat().st_size == 0:
            raise ValueError(f"Missing or empty export file: {filename}")
    return exp


class LocalClassifier:
    """One instance per CLI run. Loading is lazy, so offline tools need no ML packages."""

    def __init__(self, root, exp, allow_download):
        import torch
        from peft import PeftModel
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self.torch = torch
        self.instruction = exp["instruction"]
        self.tokenizer = AutoTokenizer.from_pretrained(
            str(root / "tokenizer"), local_files_only=True, trust_remote_code=False
        )
        base = AutoModelForCausalLM.from_pretrained(
            MODEL,
            revision=exp["revision"],
            local_files_only=not allow_download,
            use_safetensors=True,
            trust_remote_code=False,
            dtype=torch.float32,
        )
        self.model = PeftModel.from_pretrained(
            base, str(root / "adapter"), is_trainable=False, local_files_only=True
        )
        self.model.eval()
        token_ids = [
            self.tokenizer.encode(c, add_special_tokens=False) for c in "ABCDE"
        ]
        if any(len(t) != 1 for t in token_ids) or len({t[0] for t in token_ids}) != 5:
            raise ValueError("Expected five unique single-token labels.")
        self.ids = torch.tensor([t[0] for t in token_ids])

    def predict(self, text):
        """Score only A–E, matching the training prompt. Never silently truncate text."""
        messages = [
            {"role": "system", "content": self.instruction},
            {"role": "user", "content": text},
        ]
        prompt = self.tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )
        batch = self.tokenizer([prompt], add_special_tokens=False, return_tensors="pt")
        if batch.input_ids.shape[1] > 768:
            return None
        with self.torch.inference_mode():
            output = self.model(**batch, use_cache=False, logits_to_keep=1)
            scores = output.logits[0, -1].index_select(0, self.ids).float()
            if not self.torch.isfinite(scores).all():
                raise ValueError("Non-finite classifier scores.")
            return list(CLASSES.values())[scores.argmax().item()]


def checked_classifier(folder, allow_download=False, factory=LocalClassifier):
    root = Path(folder)
    exp = check_export(root)
    expected = json.loads(read_json(root / "test_predictions.json"))
    saved = expected.get("tuned") if isinstance(expected, dict) else None
    dataset = [
        json.loads(s) for s in read_json(root / "risk_passages_v1.jsonl").splitlines()
    ]
    test = [r for r in dataset if r["split"] == "test"]
    if not isinstance(saved, list) or len(saved) != len(test) or len(test) != 25:
        raise ValueError("Missing 25 M6B predictions.")
    for item, row in zip(saved, test):
        if (
            not isinstance(item, dict)
            or item.get("id") != row["id"]
            or item.get("text") != row["text"]
            or item.get("expected") != row["label"]
            or item.get("predicted") not in CLASSES.values()
        ):
            raise ValueError("Test passages do not match the reference predictions.")
    net = factory(root, exp, allow_download)
    changed = [r["id"] for r in saved if net.predict(r["text"]) != r["predicted"]]
    if changed:
        raise ValueError(
            f"CPU labels differ from Colab on {changed}. Check precision and model version. Use manual review."
        )
    return net, {
        "model": MODEL,
        "revision": exp["revision"],
        "matched": 25,
        "total": 25,
        "adapter_sha256": hashlib.sha256(
            (root / "adapter/adapter_model.safetensors").read_bytes()
        ).hexdigest(),
    }
