#!/usr/bin/env bash
# Export a 2x GB10 (SM121) multi-host TP2 RoCEv2 Hyperflare core for
# mistralai/NemoChonk-Nano-95B-A7B-Preview (SM121 / RoCE TP2 unqualified).
# Run on Rank 0 after Rank 1 has joined rendezvous on <WORKER_HOST>.
set -euo pipefail

DEST="${DEST:-/opt/flare/src/hyperflare-mistral5}"
RENDEZVOUS="${RENDEZVOUS:-192.168.100.10:29510}"
EXPORT_TAG="${EXPORT_TAG:-gb10-tp2-$(date -u +%Y%m%d%H%M)}"
REUSE_WEIGHTS="${REUSE_WEIGHTS:-}"

export HOME="/var/lib/flare"
export XDG_CACHE_HOME="/var/cache"
export HF_HUB_OFFLINE=1

ARGS=(
  export nemochonk-nano
  --tensor-parallel 2
  --rank 0
  --rendezvous "${RENDEZVOUS}"
  --gpus 0
  --tag "${EXPORT_TAG}"
  --prefill-chunk-size 4096
  --max-concurrency 8
  --draft-head-quantization nvfp4
  --include-no-mtp
  --autotune-effort default
)

if [[ -n "${REUSE_WEIGHTS}" ]]; then
  ARGS+=(--reuse-weights "${REUSE_WEIGHTS}")
fi

echo "Exporting mistralai/NemoChonk-Nano-95B-A7B-Preview@${EXPORT_TAG} ..."
exec "${DEST}/.venv/bin/ignition" "${ARGS[@]}"
