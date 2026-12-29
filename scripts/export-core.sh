#!/usr/bin/env bash
# Export a 2x GB10 (SM121) multi-host TP2 RoCEv2 Hyperflare Recipe v3.7 core for
# mistralai/NemoChonk-Nano-95B-A7B-Preview (SM121 / RoCEv2 TP2).
# Run on Rank 0 after Rank 1 has joined rendezvous on <WORKER_HOST>.
set -euo pipefail

DEST="${DEST:-/opt/flare/src/hyperflare-nano-v37}"
RENDEZVOUS="${RENDEZVOUS:-192.168.100.10:29640}"
EXPORT_TAG="${EXPORT_TAG:-gb10-tp2-$(date -u +%Y%m%d%H%M)}"

export HOME="/var/lib/flare"
export XDG_CACHE_HOME="/var/cache/flare-nano-v32"
export HF_HUB_OFFLINE=1
export CUBLAS_WORKSPACE_CONFIG=:4096:8
export CUDA_DEVICE_MAX_CONNECTIONS=32

ARGS=(
  export nemochonk-nano
  --ranks 2
  --roce-ring
  --rank 0
  --rendezvous "${RENDEZVOUS}"
  --gpus 0
  --tag "${EXPORT_TAG}"
  --max-concurrency 32
  --prefill-chunk-size 4096
  --mtp-draft-tokens 7
  --speculative-token-capacity 128
  --include-no-mtp
  --lm-head-quantization bf12
  --gdp-quantization mxfp8
  --draft-head-quantization mxfp8
  --dense-quantization mxfp8
  --expert-scale-compression csf
  --packed-prefill
  --mixed-prefill
  --autotune-effort default
)

echo "Exporting mistralai/NemoChonk-Nano-95B-A7B-Preview@${EXPORT_TAG} (Recipe v3.7) ..."
exec "${DEST}/.venv/bin/ignition" "${ARGS[@]}"
