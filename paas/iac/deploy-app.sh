#!/usr/bin/env bash
# deploy-app.sh APP IMAGE N : build one PaaS app through the paas CLI
# needs VDC_API, VDC_ADDON, VDC_USER, VDC_PASS in the environment
set -euo pipefail
APP=$1; IMAGE=$2; N=$3
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
paas() { PYTHONPATH="$REPO${PYTHONPATH:+:$PYTHONPATH}" python3 -m paas.cli.paas "$@"; }
paas deploy "$APP" "$IMAGE"      # 'unchanged' if the app already runs this image
paas scale "$APP" "$N"           # 'unchanged' if the count is the same
paas url "$APP"
