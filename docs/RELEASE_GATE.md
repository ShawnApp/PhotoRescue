# PhotoRescue beta release gate

This checklist is the acceptance contract for the next public beta. A checkbox is not complete until evidence is attached to the release record.

## P0 — correctness and safety

- [ ] Corrupt ZIP member: the scan aborts with the archive and member identified. A partial scan must never be labelled complete.
- [ ] Missing split volume: numbered Takeout sequences with a gap are rejected. Also manually verify unnumbered exports because filenames cannot prove Google exported every cloud item.
- [ ] Unsupported media: every skipped entry is visible in the report with its extension and reason. Unsupported is never counted as matched or absent.
- [ ] Empty and zero-byte files: classify explicitly; do not silently omit.
- [ ] Duplicate content: distinguish duplicate source entries from a destination match.
- [ ] Same-name/different-content: keep as unmatched/review; never overwrite.
- [ ] ZIP path traversal and symlink entries: export only safe generated names into a user-selected directory outside the destination library.
- [ ] Destination stability: abort if source archive changes after scan; verify copied bytes against the recorded digest.
- [ ] Immich API: use HTTPS remotely, require least-privilege read-only key, reject redirects, test pagination, and never put credentials in reports.
- [ ] Reports: warn that paths and checksums may be sensitive; do not transmit telemetry.

## P1 — metadata correctness

- [ ] Test Google Takeout JSON variants, including edited photos and supplemental metadata.
- [ ] Compare timestamp parsing with timezone and daylight-saving edge cases.
- [ ] Distinguish metadata mismatch from byte mismatch.
- [ ] Do not claim album, GPS, Live Photo, RAW, HEIC or video-sidecar preservation until each has dedicated fixtures and tests.

## P2 — scale and usability

- [ ] Benchmark 10k, 100k and 1m media entries on documented hardware.
- [ ] Report bytes read, elapsed time, supported formats, unsupported formats and errors.
- [ ] Support resumable scans only after cache invalidation and archive identity are designed.
- [ ] Keep report export local and make JSON schema versioned.

## Release evidence

For each release attach:
1. Exact commit SHA and build environment.
2. Unit-test output.
3. Synthetic fixture manifest and expected results.
4. Real-world test matrix with private paths, hostnames, names and images removed.
5. Known limitations and rollback instructions.

Do not publish a release as production-ready while any P0 item is unchecked. The current beta has only synthetic tests and a simulated Immich API; live-server and multi-terabyte validation remain outstanding.
