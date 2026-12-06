#!/usr/bin/env bash
set -euo pipefail

echo "Checking mobile/ directory for MIT App Inventor source (.aia) or APK..."

if [ ! -d "mobile" ]; then
  echo "ERROR: mobile/ directory is missing."
  exit 1
fi

AIA_COUNT=$(find mobile -maxdepth 2 -name "*.aia" | wc -l)
APK_COUNT=$(find mobile -maxdepth 2 -name "*.apk" | wc -l)

echo "Found .aia files: $AIA_COUNT"
echo "Found .apk files: $APK_COUNT"

if [ "$AIA_COUNT" -gt 0 ]; then
  for file in mobile/*.aia; do
    echo "Validating archive integrity for $file..."
    python3 -m zipfile -t "$file"
  done
  echo "[PASS] MIT App Inventor .aia project archive validated."
else
  echo "[INFO] No .aia exported yet. Follow mobile/README_MIT_APP_INVENTOR.md to export BiteBox.aia."
fi
