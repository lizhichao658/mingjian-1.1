"""Inference helpers for the self-contained MingJian lite checkpoint."""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import torch

from mingjian.data.tokenization import CharTokenizer, normalize_text
from mingjian.data.torch_dataset import load_image_tensor
from mingjian.explain import LiteExplainer
from mingjian.models.lite import LiteFusionClassifier, LiteModelConfig


def resolve_device(requested: str | torch.device) -> torch.device:
    """Resolve ``auto`` to CUDA when available and validate explicit devices."""

    if isinstance(requested, torch.device):
        device = requested
    elif requested == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    else:
        device = torch.device(requested)
    if device.type == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA was requested but is not available")
    return device


def _validate_threshold(value: float, *, name: str) -> float:
    threshold = float(value)
    if not 0.0 < threshold < 1.0:
        raise ValueError(f"{name} must be in (0, 1)")
    return threshold


def _validate_evidence_fraction(value: float, *, name: str, upper: float, inclusive: bool) -> float:
    fraction = float(value)
    valid = 0.0 <= fraction <= upper if inclusive else 0.0 <= fraction < upper
    if not valid:
        bracket = "[0, 1]" if inclusive else f"[0, {upper})"
        raise ValueError(f"{name} must be in {bracket}")
    return fraction


@dataclass
class LitePredictor:
    """Load one lite checkpoint and expose a compact explanation API."""

    model: LiteFusionClassifier
    tokenizer: CharTokenizer
    threshold: float
    decision_threshold: float
    device: torch.device
    image_size: int
    metadata: dict[str, Any]
    temperature: float = 1.0

    @classmethod
    def from_checkpoint(
        cls,
        checkpoint_path: str | Path,
        *,
        tokenizer_path: str | Path | None = None,
        device: str | torch.device = "auto",
        image_size: int = 128,
        decision_threshold: float = 0.5,
        calibration_path: str | Path | None = None,
    ) -> LitePredictor:
        checkpoint_file = Path(checkpoint_path)
        if not checkpoint_file.is_file():
            raise FileNotFoundError(f"checkpoint not found: {checkpoint_file}")
        if image_size <= 0:
            raise ValueError("image_size must be positive")
        decision_threshold = _validate_threshold(
            decision_threshold,
            name="decision_threshold",
        )

        resolved_device = resolve_device(device)
        try:
            payload = torch.load(checkpoint_file, map_location="cpu", weights_only=True)
        except TypeError:  # pragma: no cover - older torch fallback
            payload = torch.load(checkpoint_file, map_location="cpu")
        if not isinstance(payload, dict):
            raise TypeError("checkpoint must contain a mapping")
        config_raw = payload.get("config")
        state_dict = payload.get("state_dict")
        if not isinstance(config_raw, dict) or not isinstance(state_dict, dict):
            raise TypeError("checkpoint must contain config and state_dict mappings")

        tokenizer_file = (
            Path(tokenizer_path)
            if tokenizer_path is not None
            else checkpoint_file.parent / str(payload.get("tokenizer_file", "tokenizer.json"))
        )
        tokenizer = CharTokenizer.load(tokenizer_file)
        model = LiteFusionClassifier(LiteModelConfig.from_dict(config_raw))
        model.load_state_dict(state_dict)
        model.to(resolved_device)
        model.eval()
        checkpoint_threshold = _validate_threshold(
            payload.get("threshold", 0.5),
            name="checkpoint threshold",
        )
        metadata = {
            key: value
            for key, value in payload.items()
            if key not in {"config", "state_dict", "tokenizer_file"}
        }
        temperature = 1.0
        if calibration_path is not None:
            calibration = json.loads(Path(calibration_path).read_text(encoding="utf-8"))
            if (
                not isinstance(calibration, dict)
                or calibration.get("kind") != "binary_logit_temperature"
                or calibration.get("schema_version") != 1
                or calibration.get("fit_split") != "val"
                or calibration.get("adoption_supported") is not True
                or calibration.get("label_contract") != {"0": "real", "1": "fake"}
                or calibration.get("checkpoint_sha256") != hashlib.sha256(checkpoint_file.read_bytes()).hexdigest()
            ):
                raise ValueError("calibration must be validation-fitted and bound to this checkpoint")
            temperature = float(calibration.get("temperature", float("nan")))
            if not math.isfinite(temperature) or temperature <= 0:
                raise ValueError("calibration temperature must be positive and finite")
        return cls(
            model=model,
            tokenizer=tokenizer,
            threshold=checkpoint_threshold,
            decision_threshold=decision_threshold,
            device=resolved_device,
            image_size=int(image_size),
            metadata=metadata,
            temperature=temperature,
        )

    def analyze(
        self,
        text: str,
        *,
        image_path: str | Path | None = None,
        sample_id: str = "",
        top_k: int = 12,
        decision_threshold: float | None = None,
        min_strength: float = 0.1,
        min_coherence: float = 0.1,
    ) -> dict[str, Any]:
        """Analyze one text/image pair and return JSON-ready evidence."""

        active_threshold = (
            self.decision_threshold
            if decision_threshold is None
            else _validate_threshold(decision_threshold, name="decision_threshold")
        )
        active_min_strength = _validate_evidence_fraction(
            min_strength,
            name="min_strength",
            upper=0.5,
            inclusive=False,
        )
        active_min_coherence = _validate_evidence_fraction(
            min_coherence,
            name="min_coherence",
            upper=1.0,
            inclusive=True,
        )
        image = None
        if image_path is not None and str(image_path).strip():
            image = load_image_tensor(image_path, self.image_size)
        explainer = LiteExplainer(
            self.model,
            self.tokenizer,
            device=self.device,
            image_size=self.image_size,
            threshold=active_threshold,
            temperature=self.temperature,
            top_k=top_k,
            min_strength=active_min_strength,
            min_coherence=active_min_coherence,
        )
        result = explainer.explain(text, image=image, sample_id=sample_id or "adhoc")
        normalized = normalize_text(text)
        limit = self.tokenizer.max_length
        result["input_scope"] = {
            "original_characters": len(text),
            "normalized_characters": len(normalized),
            "model_max_characters": limit,
            "encoded_characters": min(len(normalized), limit),
            "truncated": len(normalized) > limit,
            "analyzed_text": normalized[:limit],
            "unprocessed_text": normalized[limit:],
            "normalization": "collapse_unicode_whitespace",
        }
        result["model"] = {
            "probability_calibration": {
                "applied": self.temperature != 1.0,
                "method": "binary_logit_temperature" if self.temperature != 1.0 else "none",
                "temperature": self.temperature,
                "fit_split": "val" if self.temperature != 1.0 else None,
            },
            "checkpoint_threshold": self.threshold,
            "decision_threshold": active_threshold,
            "device": str(self.device),
            "image_size": self.image_size,
            "image_provided": image is not None,
            "evidence_card_thresholds": {
                "min_strength": active_min_strength,
                "min_coherence": active_min_coherence,
            },
            "metadata": self.metadata,
        }
        return result
