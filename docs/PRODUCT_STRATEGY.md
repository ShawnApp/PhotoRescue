# PhotoRescue product strategy

## Position

**PhotoRescue is a local-first migration integrity auditor for Google Photos Takeout → local libraries / Immich.**

It is not a general photo recovery product and cannot prove that Google exported every cloud item. It compares only the supplied Takeout archives with the destination content visible to the selected scanner.

## User promise

"Show what matched, what did not, what could not be checked, and why — without uploading photos or deleting originals."

The product should produce an evidence-based audit, not a binary "migration successful" badge.

## Result taxonomy

- Exact match: byte-level SHA-1 matches a destination item visible to the scanner.
- Duplicate in source: identical bytes appear more than once in the supplied archives.
- Unmatched candidate: no exact byte match was found in the scanned destination.
- Needs review: evidence conflicts or metadata hints differ.
- Not checked: unsupported format, unreadable item, missing metadata, or incomplete scan.

Never equate unmatched with lost, or index match with recoverable backup.

## Current beta boundaries

The current scanner supports JPG, JPEG, JFIF, PNG and MP4 byte-level matching. Immich mode uses a simulated API in tests; real deployments are not verified. The current metadata check is narrow and does not validate albums, GPS, Live Photos, RAW workflows, or full sidecar restoration. The application has no payment, license enforcement, or telemetry.

## Differentiation hypothesis

Existing importers focus on getting files into a destination. PhotoRescue can focus on independent, explainable post-migration verification:
1. Inventory every archive member and explicitly account for unsupported entries.
2. Compare exact content without modifying source files.
3. Explain ambiguous cases and preserve human review.
4. Produce a local, reproducible report.
5. Help copy selected originals to a separate staging directory, then re-audit after manual import.

This is a hypothesis to validate, not a proven moat.

## Target users

1. Immich self-hosters migrating from Google Photos.
2. NAS owners maintaining long-lived personal archives.
3. Users with large Takeout exports who distrust "import complete" messages.

## Validation questions

Ask users about their last actual migration, not hypothetical interest:
- How many files and how many GB/TB?
- Which source and destination?
- What failed or looked suspicious?
- How did they discover missing items?
- What did they do to verify completeness?
- What evidence would they trust?
- Would they run a local tool against private archives?
- Would they pay for an audit report? At what price, after seeing a working report?

Do not count likes, stars or "sounds useful" as willingness to pay. Strong evidence is a completed test, a repeat use, or a paid pilot.

## Suggested experiment

Recruit 5–10 Immich/Takeout users. Give them a synthetic demo first; then invite opt-in testing on copies of their own data. Collect only redacted outcomes (counts, format classes, duration, error categories), never photos, API keys, raw paths or server addresses.

Success criteria for continuing:
- At least 5 completed real-world test sessions.
- No silent omission of supported files.
- Every skipped or unverified file accounted for.
- At least 3 users independently report the audit answered a real concern.
- At least 2 users accept a concrete paid pilot offer.

If these criteria fail, narrow the scope or stop feature expansion before spending on marketing.
