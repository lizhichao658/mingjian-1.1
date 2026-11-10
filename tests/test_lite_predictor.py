from __future__ import annotations

import hashlib
import json

import pytest
from PIL import Image

torch = pytest.importorskip("torch")

from mingjian.data.tokenization import CharTokenizer
from mingjian.inference import LitePredictor
from mingjian.models.lite import LiteFusionClassifier, LiteModelConfig


def _write_checkpoint(tmp_path):
    config = LiteModelConfig(
        vocab_size=12,
        text_embed_dim=8,
        text_num_filters=4,
        text_kernel_sizes=(2, 3),
        image_widths=(8, 16),
        image_feature_dim=16,
        hidden_dim=12,
        dropout=0.0,
    )
    model = LiteFusionClassifier(config)
    tokenizer = CharTokenizer(("<pad>", "<unk>", "a", "b", "c", "d"), max_length=8)
    tokenizer.save(tmp_path / "tokenizer.json")
    checkpoint = tmp_path / "model.pt"
    torch.save(
        {
            "config": config.to_dict(),
            "state_dict": model.state_dict(),
            "threshold": 0.4,
            "tokenizer_file": "tokenizer.json",
            "git_commit": "test",
        },
        checkpoint,
    )
    return checkpoint


def test_lite_predictor_loads_checkpoint_and_explains_missing_image(tmp_path) -> None:
    predictor = LitePredictor.from_checkpoint(
        _write_checkpoint(tmp_path),
        device="cpu",
        image_size=16,
    )
    result = predictor.analyze("abc", sample_id="missing-image")

    assert result["model"]["image_provided"] is False
    assert result["model"]["checkpoint_threshold"] == 0.4
    assert result["model"]["decision_threshold"] == 0.5
    assert result["decision"]["threshold"] == 0.5
    assert result["model"]["metadata"]["git_commit"] == "test"
    assert json.dumps(result, ensure_ascii=False)

    override = predictor.analyze("abc", decision_threshold=0.4)
    assert override["model"]["checkpoint_threshold"] == 0.4
    assert override["model"]["decision_threshold"] == 0.4
    assert override["decision"]["threshold"] == 0.4

    custom = predictor.analyze(
        "abc",
        min_strength=0.2,
        min_coherence=0.3,
    )
    assert custom["model"]["evidence_card_thresholds"] == {
        "min_strength": 0.2,
        "min_coherence": 0.3,
    }
    assert custom["evidence_card"]["cross_modal"]["min_strength"] == 0.2
    assert custom["evidence_card"]["cross_modal"]["min_coherence"] == 0.3


def test_lite_predictor_loads_local_image(tmp_path) -> None:
    checkpoint = _write_checkpoint(tmp_path)
    image_path = tmp_path / "sample.png"
    Image.new("RGB", (20, 24), color=(64, 128, 192)).save(image_path)

    predictor = LitePredictor.from_checkpoint(checkpoint, device="cpu", image_size=16)
    result = predictor.analyze("abcd", image_path=image_path)

    assert result["model"]["image_provided"] is True
    assert result["modalities"]["has_image"] is True
    assert result["image_evidence"]["grid_shape"] == [4, 4]


def test_predictor_reports_actual_unicode_encoding_scope(tmp_path) -> None:
    predictor = LitePredictor.from_checkpoint(_write_checkpoint(tmp_path), device="cpu", image_size=16)
    text = "\u0085 abc\u001c  def😀ghi \u3000"
    result = predictor.analyze(text)
    scope = result["input_scope"]
    assert scope["original_characters"] == len(text)
    assert scope["model_max_characters"] == 8
    assert scope["analyzed_text"] == "abc def😀"
    assert scope["unprocessed_text"] == "ghi"
    assert scope["encoded_characters"] == 8
    assert scope["normalized_characters"] == 11
    assert scope["truncated"] is True


def _calibration_report(checkpoint):
    return {"kind": "binary_logit_temperature", "schema_version": 1, "fit_split": "val",
            "adoption_supported": True, "label_contract": {"0": "real", "1": "fake"},
            "checkpoint_sha256": hashlib.sha256(checkpoint.read_bytes()).hexdigest(), "temperature": 2.0}


def test_calibration_applies_to_probability_and_preserves_binary_direction(tmp_path):
    checkpoint = _write_checkpoint(tmp_path)
    payload = torch.load(checkpoint, weights_only=True)
    payload["state_dict"]["classifier.3.weight"].zero_()
    payload["state_dict"]["classifier.3.bias"].fill_(3)
    torch.save(payload, checkpoint)
    path = tmp_path / "calibration.json"
    path.write_text(json.dumps(_calibration_report(checkpoint)))
    raw = LitePredictor.from_checkpoint(checkpoint, device="cpu", image_size=16).analyze("abc")
    calibrated = LitePredictor.from_checkpoint(checkpoint, device="cpu", image_size=16, calibration_path=path).analyze("abc")
    assert .5 < calibrated["decision"]["probability_fake"] < raw["decision"]["probability_fake"]
    assert calibrated["decision"]["label"] == raw["decision"]["label"] == "fake"
    assert calibrated["decision"]["uncalibrated_probability_fake"] == raw["decision"]["probability_fake"]
    assert calibrated["model"]["probability_calibration"]["applied"] is True
    assert calibrated["evidence_card"]["cross_modal"]["reason_code"] == "missing_image"


@pytest.mark.parametrize("field,value", [
    ("temperature", 0), ("temperature", float("nan")), ("temperature", float("inf")),
    ("checkpoint_sha256", "another-checkpoint"), ("fit_split", "test"),
    ("adoption_supported", False), ("label_contract", {"0": "fake", "1": "real"}),
])
def test_calibration_rejects_wrong_model_invalid_values_and_test_fitting(tmp_path, field, value):
    checkpoint = _write_checkpoint(tmp_path)
    report = _calibration_report(checkpoint)
    report[field] = value
    path = tmp_path / "invalid.json"
    path.write_text(json.dumps(report))
    with pytest.raises(ValueError):
        LitePredictor.from_checkpoint(checkpoint, device="cpu", calibration_path=path)

