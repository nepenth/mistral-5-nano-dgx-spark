#!/usr/bin/env bash
# Assemble and build the Mistral 5 Nano (NemoChonk-Nano-95B-A7B-Preview) Hyperflare stack
# on a DGX Spark / GB10 (SM121) node. Run on Rank 0, then tar-sync the tree + .venv + binary
# to Rank 1 so source_identity() is bit-for-bit identical across both nodes.
set -euo pipefail

DEST="${DEST:-/opt/flare/src/hyperflare-mistral5}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PATCH_DIR="$(cd "${SCRIPT_DIR}/../patches" && pwd)"
ENABLE_ASYNC_GRAMMAR="${ENABLE_ASYNC_GRAMMAR:-0}"

mkdir -p "${DEST}"
cd "${DEST}"

echo "=== 1. Clone upstream repositories ==="
test -d hyperflare-inference || git clone https://github.com/NVIDIA/hyperflare-inference.git
test -d hyperflare-recipes   || git clone https://github.com/local-inference-lab/hyperflare-recipes.git
test -d flashinfer           || git clone https://github.com/local-inference-lab/flashinfer.git

echo "=== 2. Assemble hyperflare-inference (main + #1155 #1163 #954 #1223 + local patches) ==="
pushd hyperflare-inference >/dev/null
git fetch origin
git checkout -B mistral5-eval f8be69c0
for pr in 1155 1163 954 1223; do
  git fetch origin "pull/${pr}/head:pr-${pr}"
  git merge --no-edit "pr-${pr}"
done
git am "${PATCH_DIR}/hyperflare-inference-template-override-and-broadcast-order.patch"
popd >/dev/null

echo "=== 3. Assemble flashinfer (#588 + #591 #592 #593 #594 #574 + submodules) ==="
pushd flashinfer >/dev/null
git fetch origin "pull/588/head:pr-588"
git checkout -B mistral5-eval pr-588
for pr in 591 592 593 594 574; do
  git fetch origin "pull/${pr}/head:pr-${pr}"
  git merge --no-edit "pr-${pr}"
done
git submodule update --init --depth 1 3rdparty/cccl 3rdparty/cutlass 3rdparty/spdlog
mkdir -p flashinfer/data
ln -sfn "${DEST}/flashinfer/3rdparty/cutlass" flashinfer/data/cutlass
ln -sfn "${DEST}/flashinfer/3rdparty/spdlog"  flashinfer/data/spdlog
ln -sfn "${DEST}/flashinfer/3rdparty/cccl"    flashinfer/data/cccl
popd >/dev/null

echo "=== 4. Assemble hyperflare-recipes (#513 + #517 #522 #523 #524 #527 + multi-host RoCE fixes) ==="
pushd hyperflare-recipes >/dev/null
git fetch origin "pull/513/head:pr-513"
git checkout -B mistral5-eval pr-513
for pr in 517 522 523 524 527; do
  git fetch origin "pull/${pr}/head:pr-${pr}"
  git merge --no-edit "pr-${pr}"
done
git am "${PATCH_DIR}/hyperflare-recipes-mistral5-multihost-roce.patch"
if [[ "${ENABLE_ASYNC_GRAMMAR}" != "1" ]]; then
  echo "Keeping synchronous grammar_delivery (ENABLE_ASYNC_GRAMMAR=0) for 24/7 production stability."
  git revert --no-edit HEAD
fi
popd >/dev/null

echo "=== 5. Build Rust release binary (flare-mistral5-eval) ==="
pushd hyperflare-inference/flare-cli >/dev/null
cargo build --release
sudo install -o root -g flare -m 0755 target/release/flare /opt/flare/bin/flare-mistral5-eval
popd >/dev/null

echo "Done! Sync ${DEST} and /opt/flare/bin/flare-mistral5-eval to <WORKER_HOST> before exporting."
