#!/usr/bin/env bash
# Assemble and build the Mistral 5 Nano (NemoChonk-Nano-95B-A7B-Preview) Hyperflare Recipe v3.7 stack
# (BF12 LM + MXFP8 dense/GDP/draft + CSF + MTP-7 + packed/mixed prefill; #1508 omitted)
# on a DGX Spark / GB10 (SM121) node. Run on Rank 0, then sync the tree + .venv + binary
# to Rank 1 so source_identity() is bit-for-bit identical across both nodes.
set -euo pipefail

DEST="${DEST:-/opt/flare/src/hyperflare-nano-v37}"

mkdir -p "${DEST}"
cd "${DEST}"

echo "=== 1. Clone upstream repositories ==="
test -d hyperflare-inference || git clone https://github.com/NVIDIA/hyperflare-inference.git
test -d hyperflare-recipes   || git clone https://github.com/local-inference-lab/hyperflare-blackwell-recipes.git hyperflare-recipes
test -d flashinfer           || git clone https://github.com/local-inference-lab/flashinfer.git

echo "=== 2. Assemble hyperflare-inference (main 8b41e5f59da2 + #1521 #1516 #1509 #1407 #1490 #1488 #1190 #880) ==="
pushd hyperflare-inference >/dev/null
git fetch origin
git checkout -B mistral5-v37 8b41e5f59da2
for pr in 1521 1516 1509 1407 1490 1488 1190 880; do
  git fetch origin "pull/${pr}/head:pr-${pr}"
  git merge --no-edit "pr-${pr}"
done
popd >/dev/null

echo "=== 3. Assemble flashinfer (main a6abb9fe + submodules) ==="
pushd flashinfer >/dev/null
git fetch origin
git checkout -B mistral5-v37 a6abb9fe
git submodule update --init --depth 1 3rdparty/cccl 3rdparty/cutlass 3rdparty/spdlog
mkdir -p flashinfer/data
ln -sfn "${DEST}/flashinfer/3rdparty/cutlass" flashinfer/data/cutlass
ln -sfn "${DEST}/flashinfer/3rdparty/spdlog"  flashinfer/data/spdlog
ln -sfn "${DEST}/flashinfer/3rdparty/cccl"    flashinfer/data/cccl
popd >/dev/null

echo "=== 4. Assemble hyperflare-blackwell-recipes (main + #632 #619 #629 #630 #631 #628 #543 #561; optional #884 for DFlash2-v12) ==="
pushd hyperflare-recipes >/dev/null
git fetch origin
git checkout -B mistral5-v37 main
for pr in 632 619 629 630 631 628 543 561; do
  git fetch origin "pull/${pr}/head:pr-${pr}"
  git merge --no-edit "pr-${pr}" || true
done
popd >/dev/null

echo "=== 5. Build Rust release binary (flare-nano-v37) ==="
pushd hyperflare-inference/flare-cli >/dev/null
cargo build --release
sudo install -o root -g flare -m 0755 target/release/flare /opt/flare/bin/flare-nano-v37
popd >/dev/null

echo "Done! Sync ${DEST} and /opt/flare/bin/flare-nano-v37 to <WORKER_HOST> before exporting (without --reuse-weights)."
