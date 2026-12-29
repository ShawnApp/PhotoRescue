# PhotoRescue · Takeout migration checker

**macOS · v0.1.0-beta.1 · English / 简体中文**　[中文指南](使用说明.md)

After a Google Photos migration, which originals still need attention? Compare a set of Takeout ZIPs against a folder, a mounted NAS or an Immich index. Review unmatched files, copy selected originals into a separate folder and check again after importing them yourself.

[Download Mac beta](https://github.com/ShawnApp/PhotoRescue/releases/download/v0.1.0-beta.1/PhotoRescue-macOS-arm64.zip) · [Release notes and checksums](https://github.com/ShawnApp/PhotoRescue/releases/tag/v0.1.0-beta.1) · [Report an issue](https://github.com/ShawnApp/PhotoRescue/issues/new)

![Example scan with two unmatched files](preview.svg)

## Try it with sample data

Download the Apple Silicon ZIP from **Releases**, extract it and launch PhotoRescue. The build uses an ad hoc signature and has no Apple notarization. If macOS blocks it, use the source option below. The browser opens a loopback-only session. Choose **English** in the header.

1. Choose **Try demo**. The app creates two synthetic ZIPs and a temporary library.
2. Expect eight entries. Four match, two are unmatched, one is a duplicate and one is unchecked.
3. Choose **Select unmatched on this page**, then **Copy selected originals**.
4. Choose **Simulate import and recheck**. Both candidates should now match.
5. Use **Quit app** to stop the local server. Closing the tab alone leaves the server running.

## Run from source

From the extracted source folder on macOS with Python 3.9+ installed, run `python3 rescue.py`. No pip packages are needed for the source version. Run `python3 -m unittest -v` for the automated tests. To build a standalone application, install PyInstaller 6.22.3 in a virtual environment and run `bash build.sh`.

## Real libraries

- Start with copies of a small export. Include only the independent ZIP parts of one export in the source folder. Check the final part number yourself. No tool reading ZIPs alone can detect photos Google never exported.
- Select a folder of original files, excluding previews and caches. For experimental Immich support, supply a trusted HTTPS server URL and an **asset.read** key. HTTP is accepted on localhost. The client uses paginated metadata search, tested with a simulated Immich 4.0.1 interface. Live-server testing is pending.
- Optional immich-go text logs provide filename hints only. JPEG, JFIF, PNG and MP4 files are compared by SHA-1 to interoperate with the Immich index. A match is evidence about the visible index, not a restore test. Only exact adjacent JSON names support a limited date check against server timestamps.
- **Unmatched does not mean lost.** Edited, transcoded, hidden, offline or inaccessible files may be unmatched. Review candidates before copying. The app prefixes filenames and writes a mapping manifest. It does not merge sidecars, restore album membership or upload anything. Retain independent backups and never delete originals based on this report.
- ZIP CRC is checked as each entry is read during the scan; unsupported entries are streamed to EOF for integrity checking but remain marked unchecked. Duplicate member paths abort the scan because they make file/sidecar selection ambiguous. This avoids a separate full decompression pass over large archives. Scans read entire files and can take hours. Keep the browser session open. Only use trusted archives. Use a separate output directory outside both libraries.

## Privacy and feedback

No analytics or external photo uploads. In Immich mode the key is sent to your specified server. Reports include private paths and checksums. Keep reports local. The demo writes temporary files and simulated imports only in its demo library.

For feedback, open an issue with your macOS and Immich versions, reproduction steps using synthetic files, and expected versus actual counts. Never post API keys, personal images, raw logs or reports. This is an independent project with no affiliation to Google or Immich.
