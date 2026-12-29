# PhotoRescue beta release gate

This checklist is the acceptance contract for the next public beta. A checkbox is not complete until evidence is attached to the release record.

## P0 — correctness and safety

- [x] Corrupt ZIP member: CRC validation aborts with the archive and member identified; regression coverage includes corrupted supported and unsupported entries. CRC is checked during the single scan pass to avoid decompressing multi-GB archives twice.
- [x] Missing split volume: numbered Takeout sequences reject missing first or middle volumes; regression tests cover both. Unnumbered exports still require manual verification because filenames cannot prove Google exported every cloud item.
- [ ] Unsupported media: unsupported extensions remain visible as unchecked entries with the extension and reason. Verify all report paths and counts.
- [x] Empty and zero-byte files: explicitly marked unchecked; regression test added.
- [x] Duplicate content: distinguish repeated source content from destination matches; synthetic demo asserts a repeated source entry is classified separately.
- [x] Same-name/different-content: remains unmatched; export uses generated names and never overwrites originals; regression test covers this.
- [x] ZIP path traversal: export uses generated sequential names plus the member basename and refuses output inside the destination library; regression test covers a `../../` member.
- [x] ZIP symlink entries: not followed and explicitly marked unchecked; regression test added.
- [x] Duplicate ZIP member paths: scan aborts because duplicate names make sidecar association and member selection ambiguous; regression test added.
- [x] Encrypted ZIP entries: explicitly marked unchecked; readable entries in the same archive are still CRC-validated; regression test added.
- [x] Destination/source stability: selected member identity is rechecked and copied bytes are verified against the recorded digest; regression test covers a changed source archive.
- [ ] Immich API: use HTTPS remotely, require least-privilege read-only key, reject redirects, test pagination, and never put credentials in reports.
- [x] Reports: UI and README warn that paths/checksums are sensitive; report export is local-only and no telemetry is implemented.

## P1 — metadata correctness

- [ ] Test Google Takeout JSON variants, including edited photos and supplemental metadata.
- [ ] Compare timestamp parsing with timezone and daylight-saving edge cases.
- [ ] Distinguish metadata mismatch from byte mismatch.
- [ ] Do not claim album, GPS, Live Photo, RAW, HEIC or video-sidecar preservation until each has dedicated fixtures and tests.

## P2 — scale and usability

- [ ] Benchmark 10k, 100k and 1m media entries on documented hardware.
- [ ] Report bytes read, elapsed time, supported formats, unsupported formats and errors.
- [ ] Support resumable scans only after cache invalidation and archive identity are designed.
- [x] Keep report export local and make JSON schema versioned (`schema_version: 1`); session token is excluded.

## Release evidence

For each release attach:
1. Exact commit SHA and build environment.
2. Unit-test output.
3. Synthetic fixture manifest and expected results.
4. Real-world test matrix with private paths, hostnames, names and images removed.
5. Known limitations and rollback instructions.

Do not publish a release as production-ready while any P0 item is unchecked. The current beta has only synthetic fixtures and a simulated Immich API; live-server and multi-terabyte validation remain outstanding. The checks marked complete above are implemented with regression tests, but the CI matrix must pass before they count as release evidence.
