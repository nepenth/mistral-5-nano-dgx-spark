#!/usr/bin/env bash
# Assemble and build the Mistral 5 Nano (NemoChonk-Nano-95B-A7B-Preview) Hyperflare V3.1 stack
# (DCP #538 + #1223 async grammar + #556/#616/#617 SM121 attention + #558 native think-off)
# on a DGX Spark / GB10 (SM121) node. Run on Rank 0, then sync the tree + .venv + binary
# to Rank 1 so source_identity() is bit-for-bit identical across both nodes.
set -euo pipefail

DEST="${DEST:-/opt/flare/src/hyperflare-mistral5}"

mkdir -p "${DEST}"
cd "${DEST}"

echo "=== 1. Clone upstream repositories ==="
test -d hyperflare-inference || git clone https://github.com/NVIDIA/hyperflare-inference.git
test -d hyperflare-recipes   || git clone https://github.com/local-inference-lab/hyperflare-recipes.git
test -d flashinfer           || git clone https://github.com/local-inference-lab/flashinfer.git

echo "=== 2. Assemble hyperflare-inference (main e6ec8ebc + full #1223 incl. ef994bcf) ==="
pushd hyperflare-inference >/dev/null
git fetch origin
git checkout -B mistral5-v31 e6ec8ebc
git fetch origin "pull/1223/head:pr-1223"
git merge --no-edit pr-1223
popd >/dev/null

echo "=== 3. Assemble flashinfer (main 1c73b02dff + #616 + #617 + submodules) ==="
pushd flashinfer >/dev/null
git fetch origin
git checkout -B mistral5-v31 1c73b02dff
for pr in 616 617; do
  git fetch origin "pull/${pr}/head:pr-${pr}"
  git merge --no-edit "pr-${pr}"
done
git submodule update --init --depth 1 3rdparty/cccl 3rdparty/cutlass 3rdparty/spdlog
mkdir -p flashinfer/data
ln -sfn "${DEST}/flashinfer/3rdparty/cutlass" flashinfer/data/cutlass
ln -sfn "${DEST}/flashinfer/3rdparty/spdlog"  flashinfer/data/spdlog
ln -sfn "${DEST}/flashinfer/3rdparty/cccl"    flashinfer/data/cccl
popd >/dev/null

echo "=== 4. Assemble hyperflare-recipes (main 62f71150 + #538 DCP + #556 + #558 native think-off) ==="
pushd hyperflare-recipes >/dev/null
git fetch origin
git checkout -B mistral5-v31 62f71150
for pr in 538 556 558; do
  git fetch origin "pull/${pr}/head:pr-${pr}"
  git merge --no-edit "pr-${pr}"
done
popd >/dev/null

echo "=== 5. Build Rust release binary (flare-mistral5-v30) ==="
pushd hyperflare-inference/flare-cli >/dev/null
cargo build --release
sudo install -o root -g flare -m 0755 target/release/flare /opt/flare/bin/flare-mistral5-v30
popd >/dev/null

echo "Done! Sync ${DEST} and /opt/flare/bin/flare-mistral5-v30 to <WORKER_HOST> before exporting (without --reuse-weights)."
