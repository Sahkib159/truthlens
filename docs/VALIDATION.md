# Validation plan

## Discovery
Conduct 20 interviews: 10 parents/older adults, 5 university students and 5 other family members. Test whether users understand the evidence/uncertainty distinction and what actions they need after receiving suspicious media.

## Concierge prototype
With informed consent, evaluate 30 representative samples using available provenance tools, detector baselines and manual context research. Include authentic, generated and manipulated media plus compressed, cropped and re-encoded examples.

## Closed beta
Run a small beta with 15 family testers. Measure report comprehension, task completion, repeat use, false alarms, missed manipulations, latency and failure rate.

## Technical evaluation
- Maintain separate datasets for image, audio and video.
- Include multiple generators, manipulation methods, languages, accents and compression pipelines.
- Prevent train/test leakage and document dataset provenance/consent.
- Report precision, recall, false-positive and false-negative rates, and calibration where scores support it.
- Evaluate out-of-distribution inputs and abstention behavior.
- Version every model and evaluation dataset.

## Experiment targets (not demand evidence)
A landing-page test may target 100 visitors, 30 early-access registrations and 15 willing testers. These are hypotheses to test, not validated market demand.
