#!/bin/bash
set -euo pipefail

IPA="${1:-ipa/BeruXBoss.ipa}"
EXPECTED="${EXPECTED_IPA_SHA256:-}"

if [[ ! -f "$IPA" ]]; then
  echo "ERROR: IPA not found: $IPA" >&2
  exit 2
fi

if [[ -z "$EXPECTED" ]]; then
  echo "ERROR: Set EXPECTED_IPA_SHA256 to an independently approved SHA-256." >&2
  exit 2
fi

ACTUAL="$(shasum -a 256 "$IPA" | awk '{print $1}')"
echo "IPA SHA-256: $ACTUAL"

if [[ "${ACTUAL,,}" != "${EXPECTED,,}" ]]; then
  echo "ERROR: SHA-256 mismatch; refusing release." >&2
  exit 1
fi

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
/usr/bin/ditto -x -k "$IPA" "$TMP/unpacked"

APP="$(find "$TMP/unpacked/Payload" -maxdepth 1 -type d -name '*.app' -print -quit)"
if [[ -z "$APP" ]]; then
  echo "ERROR: No .app found under Payload." >&2
  exit 1
fi

echo "Verifying Apple code signature..."
/usr/bin/codesign --verify --deep --strict --verbose=2 "$APP"
/usr/bin/codesign -dv --verbose=2 "$APP" 2>&1 | sed -n '1,24p'

echo "PASS: approved hash and code signature verified."
