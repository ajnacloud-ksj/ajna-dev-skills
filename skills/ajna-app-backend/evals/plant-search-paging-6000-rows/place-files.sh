#!/usr/bin/env bash
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
cp -R "$here/files/." .
python3 "$here/../../../../tools/ui_fixture.py" "$here/ui-fixture.json" .
