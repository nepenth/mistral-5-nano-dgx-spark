# AGENTS.md — Coding Agent Guide for `mistral-5-nano-dgx-spark`

This repository documents and packages our **Hyperflare TP2 RoCEv2** serving recipe for **Mistral 5 Nano (`mistralai/NemoChonk-Nano-95B-A7B-Preview`)** on **2× NVIDIA DGX Spark / ASUS Ascent GX10 (GB10 SM121)** clusters connected over dual-rail 200GbE ConnectX-7 RoCEv2.

## Quick Orientation

- **Primary Model:** Official stock `mistralai/NemoChonk-Nano-95B-A7B-Preview` (unmodified MXFP4 routed experts + MXFP8 dense/attention + BF16 GDP/latent/Pixtral ViT/`lm_head`, 1M context, depth-3 MTP, lossless NVFP4 draft head).
- **Qualification Label (REQUIRED):** Always label 2× GB10 NemoChonk TP2 benchmarks and configs **`SM121 / RoCE TP2 unqualified`** (upstream `hyperflare-recipes#513` targets SM120 PCIe).
- **Zero External Comparisons:** Keep this repo standalone. Do not add comparative tables, claims, or references to other community recipes, engines, or quantization labs.

## Core Architecture & Serving Invariants

1. **Unmodified Official Stock Weights + NVFP4 Draft Head:** Never re-quantize target weights; `--draft-head-quantization nvfp4` is mathematically lossless under speculative rejection sampling and cuts MTP draft latency to `0.97 ms/step` (`233 GB/s`).
2. **Multi-Host TP2 RoCE Fixes:**
   - `vision.py`: stream Pixtral weights via `Mistral5WeightLoader` so Rank 1 does not look for local checkpoint safetensors.
   - `decoder.py`: accept RoCE collective runtime (`_roce(vocab_rt)`) for TP vocabulary gather.
   - `grammar_delivery.py` / `hyperflare-inference#1223`: async multi-rank grammar delivery (`+81%` strict JSON, `85.7–87.7 tok/s`), with `mistral5-nano-sync-flare` retained as the 24/7 production default while the `#1223` cold-`prefill512` multi-host RoCE `two-shot` timeout is resolved upstream.
3. **Runtime Storage & Memory Budget:**
   - **Zero NFS at runtime:** Exported cores + `50G` ZKV1 persistent NVMe prefix cache live on local NVMe on both nodes (`TimeoutStopSec=105` paired with `--prefix-cache-drain-on-shutdown=90s`).
   - **Memory Budget:** Loaded footprint is `37.6 GiB/node`. Setting `--memory-limit -14G --kv-cache-limit 4194304` allocates `25.3 GiB/node` (`4.19M` hot KV tokens = `4×` full 1M contexts), leaving `35–37 GiB/node` available even with a co-hosted voice stack. Dedicated clusters removing `--kv-cache-limit` auto-cap at `8.39M` hot KV tokens (`50.5 GiB/node`, `8×` full 1M contexts) with `23–24 GiB/node` free.
   - **Startup Ordering (Co-Hosted):** Always start `flare-rank1` + `flare-cluster` *before* co-hosted GPU services, and always pass `--tensor-parallel 2` on Rank 0.
   - **Think-Off Enforcement:** Pair `FLARE_ALLOW_GREEDY=1` with `FLARE_CHAT_TEMPLATE_OVERRIDE=/opt/flare/templates/mistral5-thinkoff.jinja` so `enable_thinking=false` and `reasoning_effort="none"` prefill `[THINK][/THINK]` (`reasoning_tokens == 0`).

## Public Repo Hygiene (MANDATORY)

- **Never commit personal or internal identifiers:** no private domains, local usernames, `/home/<real-user>` paths, internal hostnames, public IPs, or real link-local IPv6 GIDs. Use `<user>`, `<WORKER_HOST>`, `<EXPORT_TAG>`, and RFC-1918 lab subnets (`192.168.100.x`).
- **Always run the privacy guard before committing:**
  ```bash
  ./scripts/check-privacy.sh --all
  ```
- **Git Author Identity:** Ensure repo-local `user.name` and `user.email` use the public GitHub noreply identity before committing.
