# AGENTS.md — Coding Agent Guide for `mistral-5-nano-dgx-spark`

This repository documents and packages our **Hyperflare TP2 RoCEv2** serving recipe for **Mistral 5 Nano (`mistralai/NemoChonk-Nano-95B-A7B-Preview`)** on **2× NVIDIA DGX Spark / ASUS Ascent GX10 (GB10 SM121)** clusters connected over dual-rail 200GbE ConnectX-7 RoCEv2.

## Quick Orientation

- **Primary Model:** Official stock `mistralai/NemoChonk-Nano-95B-A7B-Preview` (unmodified MXFP4 routed experts + MXFP8 dense/attention + BF16 Pixtral ViT, BF12 `lm_head` `#552`, MXFP8 GDP + depth-7 MTP draft head, 1M context).
- **Target Platform Note:** 2× GB10 SM121 over dual-rail RoCEv2 TP2 is a community-validated setup (upstream `hyperflare-recipes#513` targets SM120 PCIe). Only add upstream's `unqualified` tag inside upstream Hyperflare PRs if reviewers expect it.
- **Zero External Comparisons:** Keep this repo standalone. Do not add comparative tables, claims, or references to other community recipes, engines, or quantization labs.

## Core Architecture & Serving Invariants

1. **Unmodified Official Stock Target Weights + Lossless Draft Head:** Never re-quantize routed MoE or attention target weights; draft-head quantization (`mxfp8` in depth-7 MTP, or `nvfp4` in depth-3 MTP) is mathematically lossless under speculative rejection sampling.
2. **Recipe v3.8 Stack (`MTP-7 + MXFP8 dense + CSF + fused short_conv #857/#913 + #989` on `flare-nano-v37-prio`):**
   - **Core (`#552` + `#538` + `#558` + `#812` + CSF + `#857`/`#913` + `#989`):** `--lm-head-quantization bf12 --gdp-quantization mxfp8 --draft-head-quantization mxfp8 --dense-quantization mxfp8 --expert-scale-compression csf --mtp-draft-tokens 7 --speculative-token-capacity 128 --prefill-chunk-size 4096 --packed-prefill --mixed-prefill --compile-workers 4`, with `grammar_delivery_enabled() -> True` (`#1364` merged) and `CUDA_DEVICE_MAX_CONNECTIONS=32`.
   - **Why `4096` won over `8192` chunk ablation:** Keeping `--prefill-chunk-size 4096` with fused `short_conv` (`#857` + `#913`) beat `8192` decisively: **`0.9421`** vs `0.9138` `composite_v2`, **`5–1`** blind pairwise (`64.3%`), **`-789 MiB`** VRAM (`46.39 GiB` vs `47.18 GiB`), **`-21/-20 ms`** warm 32k/64k TTFT (`57/64 ms` vs `78/84 ms`), **`-37%`** mixed ITL max (`216.8 ms` vs `345.8 ms`), **`-42%`** `spark-eval-v2` mixed ITL p95 (`112.3 ms` vs `194.4 ms`), **half** the co-hosted voice `>50 ms` ITL under 32k prefill waves (`23.4%` vs `46.0%`), and higher `C=8` throughput (`356.3` vs `342.3 tok/s`).
   - **Runtime (`flare-nano-v37-prio`):** Live v3.7 runtime plus `NVIDIA/hyperflare-inference#1649` (`--cuda-stream-priority`, opt-in for co-hosted real-time TTS). Retains merged `#1518`/`#1504`/`#1486`/`#1493`+`#1502`/`#1482`/`#1364`/`#1264` and cherry-picked `#1521`/`#1516`/`#1509`/`#1407`/`#1490`/`#1488`/`#1190`/`#880` (`#1508` still intentionally excluded).
   - **Unmerged MoE/shortcut patch bundle excluded:** A broader v3.8 trial bundling unmerged `flashinfer#917`/`#820` + `recipes#783`/`#816`/`#817`/`#839` hit deterministic `device error 1` at `C >= 3` (`batch >= 4`, `0` Xids). Restricting Recipe v3.8 strictly to `#857` + `#913` + `#989` eliminated all errors cleanly.
   - **Intentionally excluded (`#1508`):** Controlled A/B proved `NVIDIA/hyperflare-inference#1508` regresses `tool-eval-bench` `safety_gate` and `TC-60`/`TC-73`/`TC-108` on Mistral 5 Nano; do **not** cherry-pick `#1508` without re-verifying `tool-eval-bench` Hard Mode.
   - **Verified v3.8 headline results:** **`0.9421`** `spark-eval-v2` composite (all-time high · **`0.9429`** judge **`+0.0286`** vs v3.7 · **`0.9732`** `lane2_structured` record · `0.9417` empirical · `0.8000` `lane4_coding` · `0.9565` degen), **`6–2` vs v3.7 (`64.3%`)** blind `compare-pairwise`, **`95/100`** `tool-eval-bench` Hard Mode (`207/218`, **`12/16` @ `100%`**, **`safety_gate: PASS` with `0` warnings**, `87` deployability), **`356.3 tok/s`** `C=8` default (`260.1` think-off), **`241.0 / 492.5 tok/s`** `C=4` Code/Count, **`6,850 / 6,878 tok/s`** 32k/64k cold prefill, **`57 / 64 ms`** warm 32k/64k TTFT, **`24/24`** strict JSON exact (`106.1 / 107.6 tok/s`).
3. **Runtime Storage & Memory Budget:**
   - **In-RAM prefix cache only (`NVIDIA/hyperflare-inference#740`):** Do not enable `--prefix-cache-disk` on GB10 until concurrent NVMe restore Xids are resolved upstream. Always export fresh cores without `--reuse-weights`.
   - **Memory Budget:** GPU footprint is **`46,391 MiB/node`** (`-85 MiB` vs v3.7; `34.17 GiB` r1 / `34.45 GiB` r0 loaded + `13.1 GiB` DCP KV for `4.19M` hot tokens / `580` snapshot slots under `--memory-limit -14G --max-concurrency 32 --kv-cache-limit 4194304`), leaving **`66+ GiB/node`** free (and `6.6 GiB` worker `MemAvailable` even with co-hosted native Hyperflare voice stack + CUDA MPS, `Swap: 0 B`, `0` Xids).
   - **Startup Ordering (Co-Hosted):** Always start `nvidia-cuda-mps` (if enabled) → `flare-rank1` (with NO core ref arg, `CUDA_MPS_PIPE_DIRECTORY=/run/nvidia-mps`) → `flare-cluster` (with `--tensor-parallel 2`) *before* co-hosted GPU services.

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
