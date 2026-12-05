#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
python3 -B blind_check.py .. repair-run
python3 -B blind_check.py ../.. original-run
