# AI-image detector benchmark workflow

TruthLens does not ship an AI-image detector yet. This benchmark harness is a gate for selecting and evaluating candidate models before any model output is shown to families.

## Why this gate exists

Recent independent benchmark work reports unstable detector rankings across datasets and generators, significant degradation after image transformations, and high false-positive risk on non-AI material. No detector should be treated as a universal authenticity oracle.

Research to read:
- [AIGIBench (NeurIPS 2025)](https://papers.nips.cc/paper_files/paper/2025/hash/fb693c67f61e5321746ffce8b6fdd2d0-Abstract-Datasets_and_Benchmarks_Track.html): multi-source generalization, degradation and preprocessing evaluation.
- [Zero-shot benchmark of open-source AI-image detectors (2026)](https://arxiv.org/abs/2602.07814): performance varies across datasets and generator families.
- [WildFakeToolBench (2026)](https://arxiv.org/abs/2610.31152): common web-sourced image processing can undermine detector performance.

These studies motivate the evaluation protocol; their published results are not a guarantee about any TruthLens model.

## Dataset governance

Do not commit private family images or raw media to this repository. Keep benchmark files in an access-controlled location and publish only anonymized IDs and metrics.

Every manifest row must include:
- A random, non-identifying sample ID and stable source-asset ID.
- SHA-256 of the exact evaluated file.
- A fixed split: train, calibration, validation or test.
- Source class, generator where known, and transformation chain.
- License and consent basis.

The validator rejects duplicate file hashes and any source asset that appears in more than one split. Keep all transformed derivatives of one source asset in the same split.

Suggested source classes:
- camera_photo: non-AI camera photograph, label 0.
- screenshot, document, diagram: non-AI false-positive traps, label 0.
- ai_generated: wholly AI-generated image, label 1.
- ai_edited: real image with AI editing; excluded from the binary target and reported separately.
- unknown: origin cannot be established; excluded from the binary target.

Do not label an image as real solely because no Content Credentials were found.

## Collect a representative test set

Use licensed datasets and explicitly consented samples. Include varied real photographs and non-AI screenshots, documents and diagrams. For generated images, record generator family and exact model/version when known. Keep generator families held out for cross-generator testing.

Apply realistic transformation chains to copies: resizing, JPEG/WebP re-encoding at multiple quality levels, cropping, screenshot-like capture, blur and multi-step combinations. Record each chain. Do not place the same original source asset in multiple splits.

## Validate a manifest

From the backend directory:

~~~bash
python -m scripts.validate_benchmark_manifest ../benchmark/manifest.csv
~~~

Start from the header-only template at benchmark/manifest.template.csv. Do not invent hashes, labels, licenses or consent.

## Evaluate predictions

The prediction CSV must contain the fixed model ID, immutable model revision and preprocessing version on every row. Scores must be in [0,1], with 1 meaning AI-generated.

Choose the operating threshold using a separate validation split. Then evaluate the held-out test split:

~~~bash
python -m scripts.evaluate_detector --predictions ../benchmark/predictions.csv --threshold 0.50 --output ../benchmark/report.json
~~~

Replace 0.50 with the threshold selected on validation; the example value is not a recommended operating point. The CLI intentionally evaluates only the test split.

Metrics include confusion matrix, accuracy, balanced accuracy, precision, recall, specificity, false-positive and false-negative rates, ROC AUC, Brier score, expected calibration error, and breakdowns by source type, generator and transformation chain. It also reports Wilson 95% intervals for false-positive rate and recall.

## Deployment gate

No candidate model should be exposed in the user interface until:
1. Model weights, license, immutable revision and preprocessing are reviewed.
2. Train/calibration/validation/test splits are source-asset-disjoint.
3. Test data represents the intended Bangladesh family use cases and contains non-AI false-positive traps.
4. Cross-generator and transformed-image results are reported with sample counts and uncertainty.
5. False positives are manually reviewed, especially for screenshots, documents, diagrams and ordinary camera photos.
6. A reviewer approves the model card, limitations, operating threshold and rollback plan.

A detector result, even when calibrated, is one item of model-inference evidence. It is not proof that an image is authentic or fabricated. Do not convert a model score into a universal authenticity percentage.
