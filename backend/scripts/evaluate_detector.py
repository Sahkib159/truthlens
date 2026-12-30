import argparse
import json
from pathlib import Path

from app.services.detector_evaluation import evaluate_file


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate a fixed AI-image detector revision on a held-out split.")
    parser.add_argument("--predictions", required=True, type=Path)
    parser.add_argument("--threshold", required=True, type=float, help="Threshold selected on a separate validation set.")
    parser.add_argument("--split", default="test", choices=["test"])
    parser.add_argument("--calibration-bins", default=10, type=int)
    parser.add_argument("--minimum-group-size", default=1, type=int)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    report = evaluate_file(
        args.predictions,
        threshold=args.threshold,
        split=args.split,
        calibration_bins=args.calibration_bins,
        minimum_group_size=args.minimum_group_size,
    )
    rendered = json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)


if __name__ == "__main__":
    main()
