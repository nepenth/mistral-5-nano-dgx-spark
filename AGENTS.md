# AGENTS.md — Coding Agent Guide for `mistral-5-nano-dgx-spark`

This repository documents and packages our **Hyperflare TP2 RoCEv2** serving recipe for **Mistral 5 Nano (`mistralai/NemoChonk-Nano-95B-A7B-Preview`)** on **2× NVIDIA DGX Spark / ASUS Ascent GX10 (GB10 SM121)** clusters connected over dual-rail 200GbE ConnectX-7 RoCEv2.

## Quick Orientation

- **Primary Model:** Official stock `mistralai/NemoChonk-Nano-95B-A7B-Preview` (unmodified MXFP4 routed experts + MXFP8 dense/attention + BF16 GDP/latent/Pixtral ViT/`lm_head`, 1M context, depth-3 MTP, lossless NVFP4 draft head).
- **Target Platform Note:** 2× GB10 SM121 over dual-rail RoCEv2 TP2 is a community-validated setup (upstream `hyperflare-recipes#513` targets SM120 PCIe). Only add upstream's `unqualified` tag inside upstream Hyperflare PRs if reviewers expect it.
- **Zero External Comparisons:** Keep this repo standalone. Do not add comparative tables, claims, or references to other community recipes, engines, or quantization labs.

## Core Architecture & Serving Invariants

1. **Unmodified Official Stock Weights + NVFP4 Draft Head:** Never re-quantize target weights; `--draft-head-quantization nvfp4` is mathematically lossless under speculative rejection sampling and cuts MTP draft latency to `0.97 ms/step` (`233 GB/s`).
2. **Recipe v3.2 Stack (`#552` BF12 LM + MXFP8 GDP/Draft + MTP-7 + `#1364` Async Grammar + `#538` DCP + `#1407` Vision Guard + `#632`/`#619`/`#629`/`#630`/`#631`/`#628`):**
   - `hyperflare-recipes#552` (BF12 `lm_head`) + `--gdp-quantization mxfp8 --draft-head-quantization mxfp8 --mtp-draft-tokens 7 --speculative-token-capacity 128 --packed-prefill --mixed-prefill`.
   - `hyperflare-inference#1364` (merged, superseding `#1223`) + `grammar_delivery_enabled() -> True` + `CUDA_DEVICE_MAX_CONNECTIONS=32`: **`103.8–114.8 tok/s`** strict JSON (`24/24` exact), **`136.0 tok/s`** eval JSON, **`20/20`** RoCE stress PASS.
   - `hyperflare-inference#1407`: Vision mixed-prefill guard (**`9/9`** `256×256` RGB PASS with `--mixed-prefill` enabled).
   - `hyperflare-inference#1264` (merged): `thinking_token_budget` enforcement verified (`rtok=128`, counter `0→1`).
   - `hyperflare-recipes#538` (DCP) + `#558`: **`4.19M` KV in `13.1 GiB/node`**, native `[THINK][/THINK]` prefill baked in.
3. **Runtime Storage & Memory Budget:**
   - **In-RAM prefix cache only (`NVIDIA/hyperflare-inference#740`):** Do not enable `--prefix-cache-disk` on GB10 until concurrent NVMe restore Xids are resolved upstream. Always export fresh cores without `--reuse-weights`.
   - **Memory Budget:** Loaded model footprint is `34.23 GiB/node`. Setting `--memory-limit -14G --max-concurrency 32 --kv-cache-limit 4194304` allocates **`13.1 GiB/node`** under DCP (`4.19M` hot KV tokens = `4×` full 1M contexts, `580` snapshot slots), leaving **`66–67 GiB/node`** free (`~50–52 GiB/node` w/ legacy co-hosted voice, or headroom for a `~40 GiB` single-Spark voice model).
   - **Startup Ordering (Co-Hosted):** Always start `flare-rank1` (with NO core ref arg) + `flare-cluster` (with `--tensor-parallel 2`) *before* co-hosted GPU services.

## Release Assets (REQUIRED)

- Every promoted recipe release ships paired `.svg` + `2×` `.png` (`rsvg-convert -z 2`) release assets in `assets/`: `tool-eval-bench-v3x.{svg,png}`, `speed-card-v3x.{svg,png}`, `eval-scorecard-v3x.{svg,png}`, and live 1:1 wall-clock `streaming-demo-v3x.{svg,png}`.
- Label recipe releases distinctly as **`Recipe v3.x`** (not Hyperflare's version), and never include upstream's `unqualified` tag inside this repo or its graphics.

## Public Repo Hygiene (MANDATORY)

- **Never commit personal or internal identifiers:** no private domains, local usernames, `/home/<real-user>` paths, internal hostnames, public IPs, or real link-local IPv6 GIDs. Use `<user>`, `<WORKER_HOST>`, `<EXPORT_TAG>`, and RFC-1918 lab subnets (`192.168.100.x`).
- **Always run the privacy guard before committing:**
  ```bash
  ./scripts/check-privacy.sh --all
  ```
- **Git Author Identity:** Ensure repo-local `user.name` and `user.email` use the public GitHub noreply identity before committing.
