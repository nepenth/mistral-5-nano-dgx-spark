# AGENTS.md — Coding Agent Guide for `mistral-5-nano-dgx-spark`

This repository documents and packages our **Hyperflare TP2 RoCEv2** serving recipe for **Mistral 5 Nano (`mistralai/NemoChonk-Nano-95B-A7B-Preview`)** on **2× NVIDIA DGX Spark / ASUS Ascent GX10 (GB10 SM121)** clusters connected over dual-rail 200GbE ConnectX-7 RoCEv2.

## Quick Orientation

- **Primary Model:** Official stock `mistralai/NemoChonk-Nano-95B-A7B-Preview` (unmodified MXFP4 routed experts + MXFP8 dense/attention + BF16 Pixtral ViT, BF12 `lm_head` `#552`, MXFP8 GDP + depth-7 MTP draft head, 1M context).
- **Target Platform Note:** 2× GB10 SM121 over dual-rail RoCEv2 TP2 is a community-validated setup (upstream `hyperflare-recipes#513` targets SM120 PCIe). Only add upstream's `unqualified` tag inside upstream Hyperflare PRs if reviewers expect it.
- **Zero External Comparisons:** Keep this repo standalone. Do not add comparative tables, claims, or references to other community recipes, engines, or quantization labs.

## Core Architecture & Serving Invariants

1. **Unmodified Official Stock Target Weights + Lossless Draft Head:** Never re-quantize routed MoE or attention target weights; draft-head quantization (`mxfp8` in depth-7 MTP, or `nvfp4` in depth-3 MTP) is mathematically lossless under speculative rejection sampling.
2. **Recipe v3.7 Stack (`MTP-7 + MXFP8 dense + CSF` on `flare-nano-v37`):**
   - **Core (`#552` + `#538` + `#558` + `#812` + CSF):** `--lm-head-quantization bf12 --gdp-quantization mxfp8 --draft-head-quantization mxfp8 --dense-quantization mxfp8 --expert-scale-compression csf --mtp-draft-tokens 7 --speculative-token-capacity 128 --packed-prefill --mixed-prefill`, with `grammar_delivery_enabled() -> True` (`#1364` merged) and `CUDA_DEVICE_MAX_CONNECTIONS=32`.
   - **Runtime (`flare-nano-v37`):** Retains merged `#1518`/`#1504`/`#1486`/`#1493`+`#1502`/`#1482`/`#1364`/`#1264` and cherry-picked `#1521`/`#1516`/`#1509`/`#1407`/`#1490`/`#1488`/`#1190`/`#880` (with `#1508` still intentionally excluded).
   - **DFlash2-v12 ablation (`local-inference-lab/hyperflare-blackwell-recipes#884`):** Validated end-to-end (`24/24` strict JSON exact, `131.4 / 135.1 tok/s` JSON, `43.22 GiB/node`, `0` Xids), but held back from default production after `spark-eval-v2` scored `0.9248` (`0.9348` degen, `0.70` coding, worse mixed ITL tail) vs promoted MTP-7 v3.7.
   - **Intentionally excluded (`#1508`):** Controlled A/B proved `NVIDIA/hyperflare-inference#1508` regresses `tool-eval-bench` `safety_gate` and `TC-60`/`TC-73`/`TC-108` on Mistral 5 Nano; do **not** cherry-pick `#1508` without re-verifying `tool-eval-bench` Hard Mode.
   - **Verified v3.7 headline results:** **`0.9352`** `spark-eval-v2` composite (new high · **`0.9441`** empirical **`+0.0247`** vs v3.6 · **`0.8000`** `lane4_coding` first time >0.70 · **`0.9643`** `lane2_structured` · `0.9565` degen · `0.9143` judge), **`92/100`** `tool-eval-bench` (`201/218`, `10/16` @ `100%`, `91%` Hard Mode, `85` deployability, `1` safety warning vs `2` on v3.6), **`82.1 / 78.9 tok/s`** Prose 1k/8k `C=1`, **`109.5 tok/s`** Code 8k `C=1`, **`229.0 / 231.9 / 469.3 tok/s`** `C=4` Prose/Code/Count, **`107.7 / 112.2 tok/s`** strict JSON (`24/24` exact), **`6,762 / 6,785 tok/s`** 32k/64k cold prefill, **`58 / 61 ms`** warm 32k/64k TTFT (`-30%` vs v3.6 bench).
3. **Runtime Storage & Memory Budget:**
   - **In-RAM prefix cache only (`NVIDIA/hyperflare-inference#740`):** Do not enable `--prefix-cache-disk` on GB10 until concurrent NVMe restore Xids are resolved upstream. Always export fresh cores without `--reuse-weights`.
   - **Memory Budget:** Loaded model footprint is `33.20 GiB/node` (`-1.03 GiB` vs v3.6; `34.06 GiB` reported at serve startup). Setting `--memory-limit -14G --max-concurrency 32 --kv-cache-limit 4194304` allocates **`13.1 GiB/node`** under DCP (`4.19M` hot KV tokens = `4×` full 1M contexts, `580` snapshot slots), leaving **`66+ GiB/node`** free (ample headroom for co-hosted native Hyperflare voice services with `0 B` swap).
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
