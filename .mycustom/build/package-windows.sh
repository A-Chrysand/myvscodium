#!/usr/bin/env bash

set -e -o pipefail

cd "$( dirname "${BASH_SOURCE[0]}" )/../.."

node .mycustom/build/myapp.cjs check

if [[ ! "${RELEASE_VERSION}" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
  echo "A stable RELEASE_VERSION from the build step is required." >&2
  exit 1
fi

ARCHIVE="${APP_NAME}-win32-x64-${RELEASE_VERSION}.zip"
mkdir -p assets

(
  cd VSCode-win32-x64
  7z a -tzip -mx=5 "../assets/${ARCHIVE}" . '-xr!CodeSignSummary*.md' '-xr!tools'
)

(
  cd assets
  7z t "${ARCHIVE}"
  sha256sum "${ARCHIVE}" > "${ARCHIVE}.sha256"
)

if [[ -n "${GITHUB_STEP_SUMMARY}" ]]; then
  {
    echo "### ${APP_NAME}"
    echo ""
    echo "- Package: ${ARCHIVE}"
    echo "- Main executable: ${APP_NAME}.exe"
    echo "- Architecture: Windows AMD64 (x64)"
    echo "- VS Code source: ${MS_TAG} (${MS_COMMIT})"
    echo "- Official automatic updates: disabled"
  } >> "${GITHUB_STEP_SUMMARY}"
fi
