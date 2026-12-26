# AGENTS.md — Coding Agent Guide for `mistral-5-nano-dgx-spark`

This repository documents and packages our **Hyperflare TP2 RoCEv2** serving recipe for **Mistral 5 Nano (`mistralai/NemoChonk-Nano-95B-A7B-Preview`)** on **2× NVIDIA DGX Spark / ASUS Ascent GX10 (GB10 SM121)** clusters connected over dual-rail 200GbE ConnectX-7 RoCEv2.

## Quick Orientation

- **Primary Model:** Official stock `mistralai/NemoChonk-Nano-95B-A7B-Preview` (unmodified MXFP4 routed experts + MXFP8 dense/attention + BF16 Pixtral ViT, BF12 `lm_head` `#552`, MXFP8 GDP + depth-7 MTP draft head, 1M context).
- **Target Platform Note:** 2× GB10 SM121 over dual-rail RoCEv2 TP2 is a community-validated setup (upstream `hyperflare-recipes#513` targets SM120 PCIe). Only add upstream's `unqualified` tag inside upstream Hyperflare PRs if reviewers expect it.
- **Zero External Comparisons:** Keep this repo standalone. Do not add comparative tables, claims, or references to other community recipes, engines, or quantization labs.

## Core Architecture & Serving Invariants

1. **Unmodified Official Stock Target Weights + Lossless Draft Head:** Never re-quantize routed MoE or attention target weights; draft-head quantization (`mxfp8` in depth-7 MTP, or `nvfp4` in depth-3 MTP) is mathematically lossless under speculative rejection sampling.
2. **Recipe v3.4 Stack (`682c09473` + `#1509` + `#1407` + `#1490`/`#1488`/`#1190`/`#880` on Recipe v3.2 Core):**
   - **Core (`#552` + `#538` + `#558` + `#632`/`#619`/`#629`/`#630`/`#631`/`#628`):** `--lm-head-quantization bf12 --gdp-quantization mxfp8 --draft-head-quantization mxfp8 --mtp-draft-tokens 7 --speculative-token-capacity 128 --packed-prefill --mixed-prefill`, with `grammar_delivery_enabled() -> True` (`#1364` merged) and `CUDA_DEVICE_MAX_CONNECTIONS=32`.
   - **Runtime (`flare-nano-v34`, `hyperflare-inference` `682c09473`):** Includes merged `#1486` (host-full VMM demotion & shared-KV eviction), `#1493`+`#1502` (GB10 unified-memory strided bounce), `#1482` (zero-copy GPU prefix-cache split), `#1364` (async multi-rank grammar), and `#1264` (`thinking_token_budget`).
   - **Cherry-picks included:** `#1509` (literal control markers in tool-call JSON args), `#1407` (v2 Vision mixed-prefill guard, `9/9` PASS), `#1490` (`AudioFeatureSlot` cache), `#1488` (`SpeechPromptFormat`), `#1190`, `#880` (`reasoning_effort="none"`).
   - **Intentionally excluded (`#1508`):** Controlled `T=0.0`/`seed=42` A/B proved `NVIDIA/hyperflare-inference#1508` regresses `tool-eval-bench` `safety_gate` and `TC-60`/`TC-73`/`TC-108` on Mistral 5 Nano; do **not** cherry-pick `#1508` without re-verifying `tool-eval-bench` Hard Mode.
   - **Verified v3.4 headline results:** **`96/100`** `tool-eval-bench` (`209/218`, **`95%` Hard Mode w/ `0` fails**, **`1.63 s`** median turn, `safety_gate: PASS`), **`0.9194`** `spark-eval-v2` empirical in **`614.8 s`** (`-16.3%`), **`107.1 / 101.1 tok/s`** Code 8k/1k C=1, **`80.2 / 79.9 tok/s`** Prose 8k/1k C=1, **`482.0 tok/s`** Count C=4, **`109.5–115.9 tok/s`** strict JSON (`24/24` exact), **`32.0 ms`** mean mixed ITL (`-23.1%`).
3. **Runtime Storage & Memory Budget:**
   - **In-RAM prefix cache only (`NVIDIA/hyperflare-inference#740`):** Do not enable `--prefix-cache-disk` on GB10 until concurrent NVMe restore Xids are resolved upstream. Always export fresh cores without `--reuse-weights`.
   - **Memory Budget:** Loaded model footprint is `34.23 GiB/node`. Setting `--memory-limit -14G --max-concurrency 32 --kv-cache-limit 4194304` allocates **`13.1 GiB/node`** under DCP (`4.19M` hot KV tokens = `4×` full 1M contexts, `580` snapshot slots), leaving **`66–67 GiB/node`** free (ample headroom for co-hosted native Hyperflare voice services with `0 B` swap).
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
