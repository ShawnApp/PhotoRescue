#!/bin/bash
set -eu
cd "$(dirname "$0")"
python3 -m PyInstaller --noconfirm --windowed --name PhotoRescue --add-data index.html:. --add-data english.html:. rescue.py
codesign --verify --deep --strict dist/PhotoRescue.app
ditto -c -k --keepParent dist/PhotoRescue.app dist/PhotoRescue-macOS-arm64.zip
