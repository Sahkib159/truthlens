# TruthLens AI-image detector model card

## Model identity
- Display name:
- Model repository:
- Immutable model revision / commit:
- Weight file SHA-256:
- License:
- Model architecture:
- Input resolution:
- Preprocessing version:

## Intended use
- Target: distinguish wholly AI-generated images from non-AI camera images.
- Intended users:
- Out-of-scope: AI-edited real images, unknown-origin files, person identification, claims about depicted events.

## Training and evaluation data
- Training datasets and licenses:
- Generator families represented:
- Calibration dataset:
- Validation dataset:
- Held-out test dataset:
- Source-asset leakage check:
- Bangladesh-relevant sample coverage:

## Evaluation results
- Operating threshold and how it was selected:
- Sample count by source type:
- False-positive rate with 95% interval:
- Recall with 95% interval:
- ROC AUC:
- Brier score:
- Expected calibration error:
- Results by generator:
- Results by transformation chain:
- Non-AI false-positive review:

## Limitations and failure modes
- Unseen generator behavior:
- Resize/compression/screenshot behavior:
- Low-resolution or heavily edited inputs:
- Domain/language/content biases:
- Known false positives and false negatives:

## Deployment decision
- Reviewer:
- Decision date:
- Approved environments:
- User-facing wording:
- Monitoring and rollback plan:

No detector score proves authenticity or falsity. Missing provenance is not evidence of fakery.
