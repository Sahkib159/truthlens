# AI-image detector evaluation and selection

Status: research and evaluation gate. No model is enabled in the user-facing application.

## Decision

Do not select a detector solely from a model-card accuracy claim. Build a reproducible, CPU-aware evaluation before exposing any inference result to users. Treat every detector output as an experimental signal, never as proof that an image is real or AI-generated.

## Candidate review (30 December 2026)

| Candidate | Published license / size | Initial assessment |
|---|---|---|
| [Imagers/Imager-1](https://huggingface.co/Imagers/Imager-1) | Apache-2.0; 50M parameters | Smallest promising first candidate. Its card describes a binary detector and specifically calls out DALL-E 2; the reported validation accuracy is not evidence of coverage for current generators or social-media transformations. Verify exact weight files, inference code, provenance of evaluation data and CPU latency before adoption. |
| [abacusai/Smaug-AI-Image-Detector](https://huggingface.co/abacusai/Smaug-AI-Image-Detector) | Apache-2.0; about 439M parameters | Interesting reported real-world benchmark result, but likely too large for a low-cost CPU-first deployment. Reassess if a hosted inference budget or capable worker becomes available. |
| [oscaritocyber/is-it-ai](https://huggingface.co/oscaritocyber/is-it-ai) | DINOv3 license; model card states non-commercial | Exclude from a commercial product path unless legal review confirms the intended use is permitted. Its author-reported tests are not independent validation. |
| [aaronkantrowitz/ai-image-detection](https://huggingface.co/aaronkantrowitz/ai-image-detection) | Apache-2.0; ViT-Base, 86M parameters | CIFAKE-based baseline only. Model card itself warns modern-generator performance may vary; do not treat as production coverage. |

Model cards are author-supplied claims. Re-check the current license text, exact revision, dependency licenses, model weights and model card immediately before integration.

## Evaluation design

### Dataset governance
- Use only datasets with documented provenance, redistribution/use permissions and consent or a valid research basis.
- Keep a dataset manifest with stable sample ID, source, class, generator/manipulation family, capture context, license, collection date and transformation history.
- Avoid storing personal or sensitive images in CI. Use synthetic, public, licensed, or explicitly consented evaluation samples.
- Deduplicate exact and near-duplicate images before splitting.
- Split by source, generator family and collection session where possible. Do not allow near-duplicates or derivatives of one original across train/tuning/test.
- Keep a final held-out test set untouched until candidate and threshold decisions are frozen.

### Coverage matrix
Include, at minimum:
- Real camera photographs from varied devices and scenes.
- AI-generated images from multiple independent generator families and versions.
- Edited/manipulated real photographs.
- Screenshots, memes and graphics as a separate class; do not force these into real-vs-AI labels if ground truth is ambiguous.
- JPEG recompression at several quality levels, resizing, cropping, messaging-app recompression, screenshots and format conversion.
- Portraits, landscapes, documents, food, indoor/outdoor scenes and low-light photos.
- Inputs outside the training distribution to measure abstention and failure behavior.

### Metrics
Report per-slice and aggregate:
- Precision, recall, false-positive rate and false-negative rate.
- AUROC and AUPRC where class balance makes them meaningful.
- Calibration error / reliability plots only if the model output is a meaningful probability and calibration is fitted on a separate validation split.
- Coverage versus error when the system abstains on uncertain or out-of-distribution inputs.
- CPU inference latency, peak memory, model download size and cold-start cost.
- Confidence intervals and sample counts for every metric.

Do not choose a threshold from the held-out test set. Set thresholds on validation data against an explicit false-positive tolerance. For a family-facing product, false accusations about genuine family photos are especially harmful; prioritize conservative abstention over forcing a label.

## Product integration contract

If a candidate passes review:
- Keep the adapter optional and disabled by default until a signed-off evaluation report exists.
- Return model ID, immutable revision, preprocessing version, runtime, evaluation report version and a bounded experimental signal.
- Use user-facing language such as “This model found some patterns often associated with AI-generated images” and “This check is experimental.”
- Always show “This result cannot prove whether an image is real or AI-generated.”
- Never return a universal authenticity percentage or categorical real/fake verdict.
- Never let model inference override C2PA/provenance evidence or source/context evidence; display evidence classes separately.
- If model load fails, input is unsupported, or confidence is outside the validated operating region, return INCONCLUSIVE without blocking metadata/provenance checks.

## Release gate

A model can be enabled only after:
1. License and dependency review is recorded.
2. Reproducible evaluation runs against a documented held-out set.
3. False-positive and false-negative rates are reviewed by slice, including compressed images.
4. CPU latency and memory fit the deployment budget.
5. The Bengali report copy and limitations are reviewed with family testers.
6. Model and evaluation versions are pinned, with a rollback path.

## Research references

- AIGIBench / NeurIPS 2025: https://papers.nips.cc/paper_files/paper/2025/hash/fb693c67f61e5321746ffce8b6fdd2d0-Abstract-Datasets_and_Benchmarks_Track.html
- AI-GenBench: https://arxiv.org/abs/2504.20865
- A Sanity Check for AI-generated Image Detection (ICLR 2025): https://proceedings.iclr.cc/paper_files/paper/2025/file/b0303773962ea1b5393c4a83cc7dd066-Paper-Conference.pdf
