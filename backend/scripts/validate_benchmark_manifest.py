import argparse
import json
from pathlib import Path

from app.services.detector_evaluation import validate_manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate a governed AI-image benchmark manifest.")
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    counts = validate_manifest(args.manifest)
    print(json.dumps({"valid": True, "rows_by_split": counts}, indent=2))


if __name__ == "__main__":
    main()
