import csv

import pytest

from app.services.detector_evaluation import (
    compute_metrics,
    evaluate_file,
    load_predictions,
    validate_manifest,
)


def sample(label, score, **extra):
    return {
        "label": label,
        "score": score,
        "source_type": extra.get("source_type", "camera_photo"),
        "generator": extra.get("generator", "none"),
        "transform_chain": extra.get("transform_chain", "none"),
    }


def test_metrics_report_confusion_calibration_and_auc():
    rows = [
        sample(0, 0.1),
        sample(1, 0.9),
        sample(0, 0.7),
        sample(1, 0.2),
    ]
    result = compute_metrics(rows, threshold=0.5)
    assert result["confusion_matrix"] == {
        "true_positive": 1,
        "false_positive": 1,
        "true_negative": 1,
        "false_negative": 1,
    }
    assert result["accuracy"] == 0.5
    assert result["balanced_accuracy"] == 0.5
    assert result["roc_auc"] == 0.75
    assert result["brier_score"] == pytest.approx(0.2875)
    assert result["false_positive_rate_95ci"][0] <= 0.5 <= result["false_positive_rate_95ci"][1]
    assert result["recall_95ci"][0] <= 0.5 <= result["recall_95ci"][1]


def test_auc_handles_tied_scores_as_half_credit():
    rows = [sample(0, 0.5), sample(1, 0.5)]
    assert compute_metrics(rows, threshold=0.5)["roc_auc"] == 0.5


def test_metrics_reject_invalid_threshold_and_empty_data():
    with pytest.raises(ValueError):
        compute_metrics([], threshold=0.5)
    with pytest.raises(ValueError):
        compute_metrics([sample(0, 0.2)], threshold=1.1)


def test_load_predictions_requires_one_immutable_model_revision(tmp_path):
    path = tmp_path / "predictions.csv"
    columns = [
        "sample_id", "split", "label", "score", "source_type",
        "generator", "transform_chain", "model_id", "model_revision",
        "preprocessing_version",
    ]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerow(dict(zip(columns, ["s1", "test", "0", "0.1", "camera_photo", "none", "none", "detector-a", "abc123", "v1"])))
        writer.writerow(dict(zip(columns, ["s2", "test", "1", "0.9", "ai_generated", "gen-a", "jpeg85", "detector-a", "def456", "v1"])))

    with pytest.raises(ValueError, match="exactly one model revision"):
        load_predictions(path)


def test_evaluate_file_groups_by_source_type_and_uses_test_split_only(tmp_path):
    path = tmp_path / "predictions.csv"
    columns = [
        "sample_id", "split", "label", "score", "source_type",
        "generator", "transform_chain", "model_id", "model_revision",
        "preprocessing_version",
    ]
    rows = [
        ["v1", "validation", "1", "0.99", "ai_generated", "gen-x", "none", "model", "rev1", "prep1"],
        ["t1", "test", "0", "0.05", "camera_photo", "none", "jpeg", "model", "rev1", "prep1"],
        ["t2", "test", "1", "0.95", "ai_generated", "gen-x", "jpeg", "model", "rev1", "prep1"],
        ["t3", "test", "0", "0.10", "document", "none", "screenshot", "model", "rev1", "prep1"],
    ]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(columns)
        writer.writerows(rows)

    report = evaluate_file(path, threshold=0.5)
    assert report["overall"]["sample_count"] == 3
    assert set(report["by_source_type"]) == {"camera_photo", "ai_generated", "document"}
    assert report["model"]["model_revision"] == "rev1"


def write_manifest(path, rows):
    columns = [
        "sample_id", "source_asset_id", "sha256", "split", "label",
        "source_type", "generator", "transform_chain", "license", "consent_basis",
    ]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def manifest_row(sample_id, asset_id, digest, split, label, source_type):
    return {
        "sample_id": sample_id,
        "source_asset_id": asset_id,
        "sha256": digest,
        "split": split,
        "label": label,
        "source_type": source_type,
        "generator": "generator-a" if source_type == "ai_generated" else "none",
        "transform_chain": "none",
        "license": "CC-BY-4.0",
        "consent_basis": "public-license",
    }


def test_manifest_validates_source_classes_and_split_counts(tmp_path):
    path = tmp_path / "manifest.csv"
    write_manifest(path, [
        manifest_row("a", "asset-a", "a" * 64, "train", "0", "camera_photo"),
        manifest_row("b", "asset-b", "b" * 64, "test", "1", "ai_generated"),
        manifest_row("c", "asset-c", "c" * 64, "test", "", "ai_edited"),
    ])
    assert validate_manifest(path) == {"train": 1, "test": 2}


def test_manifest_rejects_source_asset_leakage_across_splits(tmp_path):
    path = tmp_path / "manifest.csv"
    write_manifest(path, [
        manifest_row("a", "same-asset", "a" * 64, "train", "0", "camera_photo"),
        manifest_row("b", "same-asset", "b" * 64, "test", "0", "camera_photo"),
    ])
    with pytest.raises(ValueError, match="leaks across dataset splits"):
        validate_manifest(path)


def test_manifest_rejects_label_source_mismatch(tmp_path):
    path = tmp_path / "manifest.csv"
    write_manifest(path, [
        manifest_row("a", "asset-a", "a" * 64, "test", "1", "camera_photo"),
    ])
    with pytest.raises(ValueError, match="Label/source_type mismatch"):
        validate_manifest(path)


def test_manifest_rejects_duplicate_file_hashes(tmp_path):
    path = tmp_path / "manifest.csv"
    write_manifest(path, [
        manifest_row("a", "asset-a", "a" * 64, "test", "0", "camera_photo"),
        manifest_row("b", "asset-b", "a" * 64, "test", "0", "camera_photo"),
    ])
    with pytest.raises(ValueError, match="Duplicate file SHA-256"):
        validate_manifest(path)

def test_binary_evaluator_rejects_ai_edited_and_unknown_samples(tmp_path):
    path = tmp_path / "predictions.csv"
    columns = [
        "sample_id", "split", "label", "score", "source_type",
        "generator", "transform_chain", "model_id", "model_revision",
        "preprocessing_version",
    ]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerow(dict(zip(columns, ["edited-1", "test", "0", "0.2", "ai_edited", "model-x", "jpeg", "model", "rev1", "prep1"])))
    with pytest.raises(ValueError, match="not eligible for binary"):
        load_predictions(path)


def test_binary_evaluator_rejects_source_label_mismatch(tmp_path):
    path = tmp_path / "predictions.csv"
    columns = [
        "sample_id", "split", "label", "score", "source_type",
        "generator", "transform_chain", "model_id", "model_revision",
        "preprocessing_version",
    ]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerow(dict(zip(columns, ["bad-1", "test", "1", "0.9", "camera_photo", "none", "none", "model", "rev1", "prep1"])))
    with pytest.raises(ValueError, match="Label/source_type mismatch"):
        load_predictions(path)
