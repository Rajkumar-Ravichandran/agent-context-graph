#!/bin/sh
set -e
acg init "${ACG_DB}"
if [ -f /seed/nodes.jsonl ]; then
  acg ingest --db "${ACG_DB}" --namespace "${ACG_NAMESPACE}" --strict-edges /seed/nodes.jsonl
fi
exec acg serve --db "${ACG_DB}" --namespace "${ACG_NAMESPACE}" --host 0.0.0.0 --port 8791