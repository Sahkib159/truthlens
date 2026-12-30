# Experimental AI-image detector

TruthLens exposes an opt-in API adapter for the Apache-2.0 RAIW multi-provider source classifier. It is deliberately **disabled by default** and is not part of the normal upload/report flow.

## Why this model is only an experiment

The upstream model card reports CPU inference and benchmark results across camera photos, screenshots, diagrams, documents and generated images. Those numbers are published by the model author and have not been independently reproduced by TruthLens. The model can still miss generated content and produce false alarms. Provider labels are estimates from pixels, not proof of authorship. The upstream project also describes important limitations on heavily transformed social/news images.

Upstream references:
- Model card and quickstart: https://huggingface.co/wiltodelta/raiw-source-classify
- Benchmark article: https://huggingface.co/blog/wiltodelta/ai-image-detector-false-positives-benchmark
- Apache-2.0 source and package: https://github.com/wiltodelta/raiw-source-classify

## Pinned runtime

- Python package: `raiw-source-classify==0.13.0`
- Model: `wiltodelta/raiw-source-classify`
- Hub revision: `2816077edfdd26f201e3d9c41b349c7e1da85f67`
- Expected v12 weights SHA-256: `ea7cae972b4bd300653692a9a2ace5a88e6bd896a473c2424bf70cfdf2d53a77`
- Weight filename: `multi-provider-source-v12.npz`

Install the optional dependency from the backend directory:

```bash
pip install -r requirements-detector.txt
```

Provision the model file out-of-band in a protected local directory, then set:

```env
TRUTHLENS_ENABLE_EXPERIMENTAL_IMAGE_DETECTOR=true
RAIW_SOURCE_CLASSIFY_WEIGHTS=/secure/models/multi-provider-source-v12.npz
```

The service refuses to load the detector unless the file exists and matches the pinned SHA-256. It does not download model weights on the first user request. Do not mount writable user-upload directories as model directories.

## API

`POST /api/v1/analyses/image/ai-signal` accepts the same validated image formats as image inspection. When disabled it returns HTTP 503. It writes the validated bytes to a temporary file for inference and removes that file in a `finally` block. It does not persist the original image or add image bytes to logs/reports.

The response is explicitly `EXPERIMENTAL_SIGNAL`, includes model revision and weight digest, and keeps nullable abstentions. The signal must remain separate from C2PA provenance, metadata and source/context evidence. Do not display it as a truth score, proof, or categorical authentic/fake verdict.

## Activation gate

Before enabling this feature for families or a public deployment, TruthLens must run its own consented/licensed, hash-deduplicated and parent-disjoint evaluation. Include real camera photos, screenshots, scanned documents, diagrams, multiple current generator families, JPEG/WebP recompression, resizing, cropping and screenshots. Choose any operating threshold on a separate calibration split, then publish held-out false-positive and false-negative rates with confidence intervals. Keep the feature disabled if representative negatives or sufficient samples are unavailable.
