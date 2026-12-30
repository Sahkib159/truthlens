# TruthLens — Product Requirements (v0.1)

## 1. Problem and audience
Families often receive manipulated or AI-generated media through messaging and social platforms. Many people need a simple way to inspect a file and understand what is known, what is uncertain, and what to do next.

Primary audience: families in Bangladesh, including parents and older adults. Initial product: mobile-friendly Bengali-first web app/PWA.

## 2. Product promise
TruthLens helps users examine media and its context by presenting understandable evidence. It does not promise to determine truth with certainty.

## 3. Scope
- Images: metadata/provenance inspection and detector integrations.
- Audio: file properties, provenance where supported, and evaluated synthetic-speech analysis.
- Video: metadata/provenance, sampled-frame analysis and temporal consistency checks.
- Context: source matching and corroboration when reliable sources are available.
- Bengali reports with evidence, limitations and safe next steps.

Out of initial scope: face or voice identity recognition, person identification, automated public accusations, and claims that a detector can conclusively prove authenticity.

## 4. Evidence classes
1. **Provenance evidence:** C2PA credentials, supported watermarks, and metadata. Absence of credentials does not imply fake.
2. **Model inference:** detector outputs with model/version, applicable media type, known limitations and evaluation details.
3. **Source/context evidence:** original-source matches, publication dates and corroborating context.

Do not merge these into an uncalibrated universal percentage.

## 5. Report states
- `AI_EVIDENCE_FOUND`
- `AUTHENTICITY_EVIDENCE_FOUND`
- `SUSPICIOUS_MANIPULATION`
- `INCONCLUSIVE`

These are evidence summaries, not absolute truth labels. Explain conflicting or missing evidence.

## 6. Functional requirements
- Accept supported image, audio and video formats only after validating file signatures, MIME and size/duration limits.
- Create an asynchronous analysis job and expose its state.
- Record each evidence item with its class, source, method, model/version if applicable, timestamp and limitations.
- Generate a plain-language Bengali report and an accessible English option.
- Let authenticated users view and delete their own analyses.
- Keep media private; sharing a report requires explicit user action and clear disclosure.
- Collect optional user feedback for quality evaluation.

## 7. Non-functional requirements
- Mobile-first, responsive and accessible interface.
- Clear progress, failure and retry states.
- Secure transport and private object storage.
- No media content in application logs.
- Auditable detector versions and reproducible evaluation.
- Rate limiting and abuse controls.

## 8. Beta retention proposal
Proposed default: delete original uploaded media within 24 hours after processing. Derived evidence/report retention must be clearly explained and user-controlled. This policy is not considered implemented until storage lifecycle and deletion tests prove it.

## 9. Success measures
- Users correctly understand what the report can and cannot establish.
- Low false-alarm rate on representative evaluation sets.
- Detector precision/recall and calibration reported by media type and dataset.
- Analysis completion time and failure rate.
- Repeat use and user-reported usefulness.

## 10. MVP sequence
Start with upload safety and image evidence/provenance; add evaluated image model adapters; then audio; then video. Do not train large models before benchmarking available models and confirming feasibility.
