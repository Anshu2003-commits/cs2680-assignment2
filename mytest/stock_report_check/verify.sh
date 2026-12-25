#!/bin/bash
HERE="$(dirname "$0")"      # the folder verify.sh is in, so it can find expected.txt

python3 report.py | grep "%" > /tmp/actual.txt

if diff -q /tmp/actual.txt "$HERE/expected.txt" > /dev/null; then
    echo "PASS"
    exit 0
else
    echo "FAIL"
    exit 1
fi