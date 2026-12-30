# Security and privacy requirements

- Validate file extension, declared MIME and detected signature; never trust the client filename.
- Enforce byte-size, duration, pixel-count, frame-count and decompression limits.
- Run media parsers and FFmpeg in isolated, resource-limited workers with no unnecessary network access.
- Store uploads in private buckets; use short-lived scoped download URLs only when needed.
- Enforce owner-level authorization on every analysis/report read, update and delete.
- Do not log uploaded media, signed URLs, secrets or sensitive report content.
- Encrypt transport; manage secrets outside source control.
- Rate-limit uploads and analysis requests.
- Implement deletion across originals, derived artifacts, caches and backups according to a documented schedule.
- Obtain consent before sharing reports or media.
- Do not perform face recognition, voice identification or identity attribution.
- Test malicious files, parser failures, cross-user access, oversized uploads and deletion behavior.

The proposed 24-hour original-media retention is a target, not a guarantee until implemented and tested.
