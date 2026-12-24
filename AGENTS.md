# AGENTS.md — Coding Agent Guide for `mistral-5-nano-dgx-spark`

This repository documents and packages our **Hyperflare TP2 RoCEv2** serving recipe for **Mistral 5 Nano (`mistralai/NemoChonk-Nano-95B-A7B-Preview`)** on **2× NVIDIA DGX Spark / ASUS Ascent GX10 (GB10 SM121)** clusters connected over dual-rail 200GbE ConnectX-7 RoCEv2.

## Quick Orientation

- **Primary Model:** Official stock `mistralai/NemoChonk-Nano-95B-A7B-Preview` (unmodified MXFP4 routed experts + MXFP8 dense/attention + BF16 GDP/latent/Pixtral ViT/`lm_head`, 1M context, depth-3 MTP, lossless NVFP4 draft head).
- **Target Platform Note:** 2× GB10 SM121 over dual-rail RoCEv2 TP2 is a community-validated setup (upstream `hyperflare-recipes#513` targets SM120 PCIe). Only add upstream's `unqualified` tag inside upstream Hyperflare PRs if reviewers expect it.
- **Zero External Comparisons:** Keep this repo standalone. Do not add comparative tables, claims, or references to other community recipes, engines, or quantization labs.

## Core Architecture & Serving Invariants

1. **Unmodified Official Stock Weights + NVFP4 Draft Head:** Never re-quantize target weights; `--draft-head-quantization nvfp4` is mathematically lossless under speculative rejection sampling and cuts MTP draft latency to `0.97 ms/step` (`233 GB/s`).
2. **V3.1 Stack (`hyperflare-recipes#538` DCP + `#1223` `ef994bcf` + `#556`/`#616`/`#617` + `#558`):**
   - `hyperflare-recipes#538` (DCP): shards Sparse MQA and MTP KV/DSA index caches across TP2 ranks (128-token logical pages), cutting 4.19M KV VRAM from `25.3 GiB` to **`12.7 GiB/GPU`** (`-50%`).
   - `hyperflare-inference#1223` (incl. `ef994bcf`): `CUDA_DEVICE_MAX_CONNECTIONS=32` resolves the earlier cold-prefill RoCE `two-shot` timeout (**`20/20`** RoCE stress PASS, **`113.8–118.7 tok/s`** strict JSON).
   - `hyperflare-recipes#558`: native `[THINK][/THINK]` prefill on `enable_thinking=false` / `reasoning_effort="none"` baked into `chat_template.jinja` (`FLARE_CHAT_TEMPLATE_OVERRIDE` no longer required).
3. **Runtime Storage & Memory Budget:**
   - **In-RAM prefix cache only (`NVIDIA/hyperflare-inference#740`):** Do not enable `--prefix-cache-disk` on GB10 until concurrent NVMe restore Xids are resolved upstream. Always export fresh cores without `--reuse-weights`.
   - **Memory Budget:** Loaded model footprint is `34.6 GiB/node`. Setting `--memory-limit -14G --kv-cache-limit 4194304` allocates only **`12.7 GiB/node`** under DCP (`4.19M` hot KV tokens = `4×` full 1M contexts), leaving **`49–66 GiB/node`** available even with a co-hosted voice stack.
   - **Startup Ordering (Co-Hosted):** Always start `flare-rank1` (with NO core ref arg) + `flare-cluster` (with `--tensor-parallel 2`) *before* co-hosted GPU services.

## Public Repo Hygiene (MANDATORY)

- **Never commit personal or internal identifiers:** no private domains, local usernames, `/home/<real-user>` paths, internal hostnames, public IPs, or real link-local IPv6 GIDs. Use `<user>`, `<WORKER_HOST>`, `<EXPORT_TAG>`, and RFC-1918 lab subnets (`192.168.100.x`).
- **Always run the privacy guard before committing:**
  ```bash
  ./scripts/check-privacy.sh --all
  ```
- **Git Author Identity:** Ensure repo-local `user.name` and `user.email` use the public GitHub noreply identity before committing.
