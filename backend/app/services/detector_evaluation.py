import csv
import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Any


PREDICTION_COLUMNS = {
    "sample_id", "split", "label", "score", "source_type",
    "generator", "transform_chain", "model_id", "model_revision",
    "preprocessing_version",
}


def load_predictions(path: str | Path, *, split: str = "test") -> tuple[list[dict[str, Any]], dict[str, str]]:
    records: list[dict[str, Any]] = []
    metadata: set[tuple[str, str, str]] = set()
    seen: set[str] = set()

    with Path(path).open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = PREDICTION_COLUMNS - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"Prediction CSV is missing columns: {', '.join(sorted(missing))}")

        for row in reader:
            if row.get("split", "").strip() != split:
                continue
            sample_id = row.get("sample_id", "").strip()
            if not sample_id:
                raise ValueError("Every prediction row needs a sample_id.")
            if sample_id in seen:
                raise ValueError(f"Duplicate sample_id in selected split: {sample_id}")
            seen.add(sample_id)

            try:
                label = int(row["label"])
                score = float(row["score"])
            except (TypeError, ValueError) as exc:
                raise ValueError(f"Invalid label or score for sample {sample_id}.") from exc
            if label not in (0, 1):
                raise ValueError(f"Label for sample {sample_id} must be 0 or 1.")
            source_type = row["source_type"].strip()
            if source_type not in LABEL_BY_SOURCE or LABEL_BY_SOURCE[source_type] == "":
                raise ValueError(f"Source type {source_type!r} is not eligible for binary AI-image evaluation.")
            if str(label) != LABEL_BY_SOURCE[source_type]:
                raise ValueError(f"Label/source_type mismatch for prediction sample {sample_id}.")
            if source_type == "ai_generated" and not row["generator"].strip():
                raise ValueError(f"AI-generated sample {sample_id} needs a generator label or 'unknown'.")
            if not math.isfinite(score) or not 0.0 <= score <= 1.0:
                raise ValueError(f"Score for sample {sample_id} must be finite and between 0 and 1.")

            model = (
                row["model_id"].strip(),
                row["model_revision"].strip(),
                row["preprocessing_version"].strip(),
            )
            if not all(model):
                raise ValueError("Model ID, immutable revision and preprocessing version are required.")
            metadata.add(model)
            records.append({
                "sample_id": sample_id,
                "label": label,
                "score": score,
                "source_type": source_type,
                "generator": row["generator"].strip() or "unspecified",
                "transform_chain": row["transform_chain"].strip() or "none",
            })

    if not records:
        raise ValueError(f"No prediction rows found for split '{split}'.")
    if len(metadata) != 1:
        raise ValueError("A predictions file must contain exactly one model revision and preprocessing version.")
    model_id, model_revision, preprocessing_version = next(iter(metadata))
    return records, {
        "model_id": model_id,
        "model_revision": model_revision,
        "preprocessing_version": preprocessing_version,
    }


def _auc(records: list[dict[str, Any]]) -> float | None:
    positives = sum(row["label"] == 1 for row in records)
    negatives = len(records) - positives
    if positives == 0 or negatives == 0:
        return None

    ordered = sorted(records, key=lambda row: row["score"])
    positive_rank_sum = 0.0
    index = 0
    while index < len(ordered):
        end = index + 1
        while end < len(ordered) and ordered[end]["score"] == ordered[index]["score"]:
            end += 1
        average_rank = ((index + 1) + end) / 2.0
        positive_rank_sum += average_rank * sum(
            ordered[position]["label"] == 1 for position in range(index, end)
        )
        index = end

    return (
        positive_rank_sum - positives * (positives + 1) / 2.0
    ) / (positives * negatives)


def _wilson_interval(successes: int, trials: int, *, z: float = 1.96) -> list[float] | None:
    if trials == 0:
        return None
    proportion = successes / trials
    denominator = 1.0 + z * z / trials
    center = (proportion + z * z / (2.0 * trials)) / denominator
    margin = z * math.sqrt(
        proportion * (1.0 - proportion) / trials + z * z / (4.0 * trials * trials)
    ) / denominator
    return [max(0.0, center - margin), min(1.0, center + margin)]


def compute_metrics(
    records: list[dict[str, Any]],
    *,
    threshold: float,
    calibration_bins: int = 10,
) -> dict[str, Any]:
    if not records:
        raise ValueError("Cannot evaluate an empty prediction set.")
    if not math.isfinite(threshold) or not 0.0 <= threshold <= 1.0:
        raise ValueError("Threshold must be finite and between 0 and 1.")
    if calibration_bins < 2:
        raise ValueError("At least two calibration bins are required.")

    tp = fp = tn = fn = 0
    brier_sum = 0.0
    bin_counts = [0] * calibration_bins
    bin_confidence = [0.0] * calibration_bins
    bin_accuracy = [0.0] * calibration_bins

    for row in records:
        label = row["label"]
        score = row["score"]
        predicted = score >= threshold
        if predicted and label == 1:
            tp += 1
        elif predicted and label == 0:
            fp += 1
        elif not predicted and label == 0:
            tn += 1
        else:
            fn += 1

        brier_sum += (score - label) ** 2
        bucket = min(int(score * calibration_bins), calibration_bins - 1)
        bin_counts[bucket] += 1
        bin_confidence[bucket] += score
        bin_accuracy[bucket] += label

    total = len(records)
    positives = tp + fn
    negatives = tn + fp
    accuracy = (tp + tn) / total
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / positives if positives else None
    specificity = tn / negatives if negatives else None
    fpr = fp / negatives if negatives else None
    fnr = fn / positives if positives else None
    balanced = (
        (recall + specificity) / 2.0
        if recall is not None and specificity is not None
        else None
    )

    ece = 0.0
    for count, confidence_sum, accuracy_sum in zip(
        bin_counts, bin_confidence, bin_accuracy
    ):
        if count:
            ece += (count / total) * abs(
                confidence_sum / count - accuracy_sum / count
            )

    return {
        "sample_count": total,
        "positive_count": positives,
        "negative_count": negatives,
        "threshold": threshold,
        "confusion_matrix": {"true_positive": tp, "false_positive": fp, "true_negative": tn, "false_negative": fn},
        "accuracy": accuracy,
        "balanced_accuracy": balanced,
        "precision": precision,
        "recall": recall,
        "specificity": specificity,
        "false_positive_rate": fpr,
        "false_positive_rate_95ci": _wilson_interval(fp, negatives),
        "false_negative_rate": fnr,
        "recall_95ci": _wilson_interval(tp, positives),
        "roc_auc": _auc(records),
        "brier_score": brier_sum / total,
        "expected_calibration_error": ece,
        "calibration_bins": calibration_bins,
    }


def grouped_metrics(
    records: list[dict[str, Any]],
    *,
    field: str,
    threshold: float,
    minimum_group_size: int = 1,
) -> dict[str, Any]:
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in records:
        groups[row.get(field) or "unspecified"].append(row)
    return {
        name: compute_metrics(rows, threshold=threshold)
        for name, rows in sorted(groups.items())
        if len(rows) >= minimum_group_size
    }


def evaluate_file(
    path: str | Path,
    *,
    threshold: float,
    split: str = "test",
    calibration_bins: int = 10,
    minimum_group_size: int = 1,
) -> dict[str, Any]:
    records, model = load_predictions(path, split=split)
    return {
        "evaluation_split": split,
        "model": model,
        "overall": compute_metrics(records, threshold=threshold, calibration_bins=calibration_bins),
        "by_source_type": grouped_metrics(records, field="source_type", threshold=threshold, minimum_group_size=minimum_group_size),
        "by_generator": grouped_metrics(records, field="generator", threshold=threshold, minimum_group_size=minimum_group_size),
        "by_transform_chain": grouped_metrics(records, field="transform_chain", threshold=threshold, minimum_group_size=minimum_group_size),
        "limitations": [
            "Metrics describe only this dataset, model revision, preprocessing version and selected split.",
            "The decision threshold must be selected on a separate validation set, never optimized on this test set.",
            "A detector score is model-inference evidence, not proof that an image is authentic or fabricated.",
            "AUC and calibration metrics do not replace false-positive review on representative non-AI screenshots, documents, diagrams and camera photos.",
        ],
    }


MANIFEST_COLUMNS = {
    "sample_id", "source_asset_id", "sha256", "split", "label",
    "source_type", "generator", "transform_chain", "license", "consent_basis",
}
VALID_SPLITS = {"train", "calibration", "validation", "test"}
LABEL_BY_SOURCE = {
    "camera_photo": "0",
    "screenshot": "0",
    "document": "0",
    "diagram": "0",
    "ai_generated": "1",
    "ai_edited": "",
    "unknown": "",
}


def validate_manifest(path: str | Path) -> dict[str, int]:
    sample_ids: set[str] = set()
    hashes: set[str] = set()
    asset_splits: dict[str, str] = {}
    counts: dict[str, int] = defaultdict(int)

    with Path(path).open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = MANIFEST_COLUMNS - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"Manifest is missing columns: {', '.join(sorted(missing))}")

        for row_number, row in enumerate(reader, start=2):
            sample_id = row["sample_id"].strip()
            asset_id = row["source_asset_id"].strip()
            digest = row["sha256"].strip().lower()
            split = row["split"].strip()
            source_type = row["source_type"].strip()
            label = row["label"].strip()

            if not sample_id or sample_id in sample_ids:
                raise ValueError(f"Missing or duplicate sample_id on row {row_number}.")
            sample_ids.add(sample_id)
            if len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest):
                raise ValueError(f"Invalid SHA-256 digest on row {row_number}.")
            if digest in hashes:
                raise ValueError(f"Duplicate file SHA-256 on row {row_number}.")
            hashes.add(digest)
            if split not in VALID_SPLITS:
                raise ValueError(f"Invalid split on row {row_number}: {split}.")
            if source_type not in LABEL_BY_SOURCE:
                raise ValueError(f"Unknown source_type on row {row_number}: {source_type}.")
            if label != LABEL_BY_SOURCE[source_type]:
                raise ValueError(
                    f"Label/source_type mismatch on row {row_number}; "
                    f"{source_type} requires label '{LABEL_BY_SOURCE[source_type]}'."
                )
            if not asset_id:
                raise ValueError(f"Missing source_asset_id on row {row_number}.")
            previous_split = asset_splits.setdefault(asset_id, split)
            if previous_split != split:
                raise ValueError(f"Source asset {asset_id} leaks across dataset splits.")
            if source_type == "ai_generated" and not row["generator"].strip():
                raise ValueError(f"AI-generated sample on row {row_number} needs a generator label or unknown.")
            if not row["license"].strip() or not row["consent_basis"].strip():
                raise ValueError(f"Missing license or consent basis on row {row_number}.")
            counts[split] += 1

    if not sample_ids:
        raise ValueError("Manifest is empty.")
    return dict(counts)
