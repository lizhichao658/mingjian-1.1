"""Fit temperature on validation, freeze it, then evaluate the held-out test split.

Only aggregate results are written. Research data and weights remain local.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

import numpy as np
import torch
from torch.utils.data import DataLoader

from mingjian.data.dataset import read_jsonl
from mingjian.data.torch_dataset import Weibo17TorchDataset
from mingjian.evaluation.calibration import calibration_metrics, probabilities, select_temperature
from mingjian.evaluation.metrics import binary_classification_metrics
from mingjian.inference import LitePredictor


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--threads", type=int, default=8)
    args = parser.parse_args()
    output = args.out.resolve()
    if output.is_relative_to(REPO) or output.exists() or args.threads <= 0:
        parser.error("use a new output file outside the checkout and positive thread count")
    torch.set_num_threads(args.threads)
    started = time.perf_counter()
    predictor = LitePredictor.from_checkpoint(args.checkpoint, device="cpu")

    def collect(split: str, expected: int):
        samples = read_jsonl(args.data_dir / f"{split}.jsonl")
        if len(samples) != expected:
            raise ValueError("official full split required")
        dataset = Weibo17TorchDataset(samples, root=args.data_dir, tokenizer=predictor.tokenizer, augment=False)
        logits, labels = [], []
        with torch.no_grad():
            for batch in DataLoader(dataset, batch_size=64, num_workers=0):
                raw = predictor.model(input_ids=batch["input_ids"], images=batch["images"], attention_mask=batch["attention_mask"]).logits
                logits.append(raw.cpu().numpy().astype(np.float64))
                labels.append(batch["labels"].cpu().numpy())
        return np.concatenate(logits), np.concatenate(labels)

    val_logits, val_labels = collect("val", 843)
    selected = select_temperature(val_logits, val_labels)
    # Test is first loaded after the temperature and adoption decision are frozen.
    test_logits, test_labels = collect("test", 1465)
    temperature = selected["temperature"]
    report = {
        "kind": "binary_logit_temperature", "schema_version": 1,
        "checkpoint_sha256": hashlib.sha256(args.checkpoint.read_bytes()).hexdigest(),
        "label_contract": {"0": "real", "1": "fake"},
        **selected,
        "samples": {"val": 843, "test": 1465},
        "test_before": calibration_metrics(test_logits, test_labels),
        "test_after": calibration_metrics(test_logits, test_labels, temperature),
        "test_classification_before": binary_classification_metrics(test_labels, probabilities(test_logits)),
        "test_classification_after": binary_classification_metrics(test_labels, probabilities(test_logits, temperature)),
        "elapsed_seconds": round(time.perf_counter() - started, 3),
        "scope": "Same Weibo17 protocol and checkpoint; no claim of cross-domain reliability. Test is reporting only, not model selection.",
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
