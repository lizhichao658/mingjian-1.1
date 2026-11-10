import numpy as np
import pytest

from mingjian.evaluation.calibration import calibration_metrics, probabilities, select_temperature


def test_temperature_preserves_decision_and_handles_extreme_logits():
    logits = np.array([-1000, -3, 0, 3, 1000], dtype=float)
    softened = probabilities(logits, 2)
    assert np.all(np.isfinite(softened))
    assert np.array_equal(softened >= .5, probabilities(logits) >= .5)
    assert probabilities([3], 2)[0] < probabilities([3])[0]
    assert np.isfinite(calibration_metrics(logits, [0, 1, 0, 1, 1])["nll"])


@pytest.mark.parametrize("temperature", [0, -1, float("nan"), float("inf")])
def test_invalid_temperature_rejected(temperature):
    with pytest.raises(ValueError):
        probabilities([1], temperature)


def test_validation_fit_improves_overconfident_synthetic_predictions():
    logits = np.array([-5] * 20 + [5] * 20)
    labels = np.array([0] * 15 + [1] * 5 + [1] * 15 + [0] * 5)
    result = select_temperature(logits, labels)
    assert result["fit_split"] == "val"
    assert result["adoption_supported"] is True
    assert result["temperature"] > 1
    assert result["validation_candidate"]["nll"] < result["validation_before"]["nll"]


def test_empty_mismatched_or_single_class_calibration_is_rejected():
    with pytest.raises(ValueError):
        calibration_metrics([], [])
    with pytest.raises(ValueError):
        calibration_metrics([1], [0, 1])
    with pytest.raises(ValueError):
        select_temperature([1, 2], [1, 1])
