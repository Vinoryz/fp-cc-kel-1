#!/usr/bin/env bash
# deploy-app.sh APP IMAGE N : build one PaaS app through the paas CLI
# needs VDC_API, VDC_ADDON, VDC_USER, VDC_PASS in the environment
set -euo pipefail
APP=$1; IMAGE=$2; N=$3
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
paas() { PYTHONPATH="$REPO${PYTHONPATH:+:$PYTHONPATH}" python3 -m paas.cli.paas "$@"; }

# deploy: skip if the app already runs this image
# (workaround until the CLI's own deploy prints 'unchanged' / does rolling updates)
if CUR=$(paas image "$APP" 2>/dev/null); then
  if [ "$CUR" = "$IMAGE" ]; then
    echo "deploy $APP: unchanged"
  else
    paas deploy "$APP" "$IMAGE"      # new image: needs the CLI's rolling update
  fi
else
  paas deploy "$APP" "$IMAGE"
fi

paas scale "$APP" "$N"               # prints 'unchanged' if the count is the same
paas url "$APP"
