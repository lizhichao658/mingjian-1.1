"""Validation-only temperature selection for binary fake-news logits."""

from __future__ import annotations

import numpy as np

from mingjian.evaluation.metrics import expected_calibration_error


def probabilities(logits, temperature: float = 1.0) -> np.ndarray:
    temperature = float(temperature)
    values = np.asarray(logits, dtype=np.float64).reshape(-1)
    if not np.isfinite(temperature) or temperature <= 0 or not np.all(np.isfinite(values)):
        raise ValueError("finite logits and positive finite temperature required")
    return np.exp(-np.logaddexp(0.0, -values / temperature))


def calibration_metrics(logits, labels, temperature: float = 1.0) -> dict[str, float]:
    values = np.asarray(logits, dtype=np.float64).reshape(-1)
    labels = np.asarray(labels, dtype=np.float64).reshape(-1)
    if values.size == 0 or values.shape != labels.shape or not np.all(np.isin(labels, [0, 1])):
        raise ValueError("aligned nonempty binary labels and logits required")
    probs = probabilities(values, temperature)
    scaled = values / temperature
    return {
        "nll": float(np.mean(np.logaddexp(0.0, scaled) - labels * scaled)),
        "brier": float(np.mean((probs - labels) ** 2)),
        "ece": float(expected_calibration_error(labels, probs)),
    }


def select_temperature(validation_logits, validation_labels) -> dict:
    """Freeze the choice on validation NLL; never accept test-set arguments."""
    labels = np.asarray(validation_labels).reshape(-1)
    if set(labels.tolist()) != {0, 1}:
        raise ValueError("validation must contain both classes")
    baseline = calibration_metrics(validation_logits, labels)
    candidates = sorted({1.0, *np.exp(np.linspace(np.log(0.25), np.log(4.0), 161))})
    fitted = min(candidates, key=lambda t: calibration_metrics(validation_logits, labels, t)["nll"])
    fitted_metrics = calibration_metrics(validation_logits, labels, fitted)
    supported = (
        fitted_metrics["nll"] < baseline["nll"] - 1e-6
        and fitted_metrics["ece"] < baseline["ece"] - 1e-6
    )
    return {
        "fit_split": "val", "selection_rule": "minimum validation NLL on fixed [0.25,4] log grid; adoption also requires lower validation ECE",
        "candidate_temperature": float(fitted), "temperature": float(fitted) if supported else 1.0,
        "adoption_supported": bool(supported), "validation_before": baseline,
        "validation_candidate": fitted_metrics,
    }
