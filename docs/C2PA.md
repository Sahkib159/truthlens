# C2PA / Content Credentials inspection

TruthLens uses the official Content Authenticity Initiative Python SDK (c2pa-python 0.39.2) as an **optional** dependency for read-only inspection. The version is pinned so the native verifier behavior remains reproducible.

## Enable the optional verifier

~~~bash
cd backend
pip install -r requirements.txt
pip install -r requirements-c2pa.txt
~~~

The core API remains usable without this native SDK. When it is not installed, the provenance endpoint returns VERIFIER_UNAVAILABLE instead of pretending that no credential exists.

## Endpoint

POST /api/v1/analyses/image/provenance

POST /api/v1/analyses/media/provenance

Multipart field: file. Image inspection accepts JPEG, PNG and WebP. Media provenance accepts WAV, MP3, M4A, MP4 and MOV. WebM is explicitly reported as UNSUPPORTED_FORMAT by the C2PA adapter, not as an unsigned asset.

The response separates:
- CREDENTIALS_FOUND: the SDK returned one or more manifests; inspect the validation state and codes.
- NO_CREDENTIALS_FOUND: the SDK successfully returned an empty manifest store.
- VERIFIER_UNAVAILABLE: the optional SDK/native runtime is unavailable.
- VERIFICATION_ERROR: the SDK could not complete a reliable read; this is not treated as absence of credentials.
- UNSUPPORTED_FORMAT: this adapter does not support the supplied media format (currently WebM for audio/video).

The SDK is configured with remote manifest fetching disabled. TruthLens does not sign or modify user media.

## Interpretation

C2PA validation state is not a verdict about the truth of depicted events:
- Trusted indicates validation against the verifier's configured trust policy.
- Valid indicates cryptographic/structural validation but does not necessarily mean the signer is trusted.
- Invalid indicates validation failure.
- Missing Content Credentials are not evidence that an image, audio file or video is fake.
- A valid or trusted credential does not prove every assertion or depicted claim is true.

This initial adapter returns only a bounded summary (manifest count, validation state and status codes). It intentionally does not expose names, email addresses, GPS, full assertions, thumbnails or other potentially identifying metadata.

## Runtime notes

The SDK wraps a native Rust library. Test installation and runtime compatibility on each deployment platform before enabling it publicly. Production deployments still need worker isolation, resource/time limits, rate limiting and a security review.

## Official references

- CAI Python SDK: https://opensource.contentauthenticity.org/docs/sdk-repos/c2pa-python/
- Supported media formats: https://opensource.contentauthenticity.org/docs/sdk-repos/c2pa-python/docs/supported-formats/ (Python SDK currently lists WAV, MP3, M4A, MP4 and MOV; WebM is not listed).
- Manifest validation states: https://opensource.contentauthenticity.org/docs/manifest/reading/manifest-validation/
