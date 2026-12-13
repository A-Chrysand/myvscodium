#!/usr/bin/env bash

set -e -o pipefail

cd "$( dirname "${BASH_SOURCE[0]}" )/../.."

node .mycustom/build/myapp.cjs check

if [[ "$( node -p 'process.platform' )" != "win32" ]]; then
  echo "The MyApp builds require a native Windows runner." >&2
  exit 1
fi

for tool in git jq python rustup npm 7z; do
  if ! command -v "${tool}" > /dev/null; then
    echo "Required build tool not found: ${tool}" >&2
    exit 1
  fi
done

if [[ -e vscode ]]; then
  echo "Use a clean checkout: the upstream get_repo.sh expects no vscode directory." >&2
  exit 1
fi

# Read the VS Code revision from upstream/stable.json, and keep the exports in
# this shell. CI_BUILD=no makes build.sh also package the Windows desktop app.
. ./get_repo.sh
. ./build.sh
