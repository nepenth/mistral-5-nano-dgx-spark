# Build, Export & Deployment Guide (`mistral-5-nano-dgx-spark`)

Complete reproducible instructions to build the **Hyperflare + FlashInfer SM121 + Mistral 5** stack, export a multi-host TP2 RoCEv2 core for **`mistralai/NemoChonk-Nano-95B-A7B-Preview`** (`SM121 / RoCEv2 TP2`), and deploy under FHS `systemd` units across two DGX Spark / ASUS Ascent GX10 nodes.

---

## 1. Upstream Stack & PR Assembly (Recipe v3.7)

| Repository | Notes |
| :--- | :--- |
| `NVIDIA/hyperflare-inference` | `flare-nano-v37` — includes merged `#1518` (Codex Remote Compaction V2), `#1504` (peer completion poll), `#1486` (VMM demotion & shared-KV eviction), `#1493`+`#1502` (GB10 strided bounce), `#1482` (zero-copy prefix split), `#1364` (multi-rank `grammar_delivery`), `#1264` (`thinking_token_budget`), plus cherry-picks `#1521`, `#1516`, `#1509`, `#1407`, `#1490`, `#1488`, `#1190`, `#880` (`#1508` intentionally omitted — see [`BENCHMARKS.md`](BENCHMARKS.md)) |
| `local-inference-lab/flashinfer` | SM121 kernels with submodules `{cccl,cutlass,spdlog}` symlinked under `flashinfer/data/` |
| `local-inference-lab/hyperflare-blackwell-recipes` | `#552` (BF12 `lm_head`), `#538` (DCP), `#558` (native think-off), `#812` (`--dense-quantization mxfp8`), `#638` (`--expert-scale-compression csf`), plus optional DFlash2-v12 support in [`#884`](https://github.com/local-inference-lab/hyperflare-blackwell-recipes/pull/884) |

Run [`scripts/build-stack.sh`](../scripts/build-stack.sh) on Rank 0, verify `flare_heliopause.roce_abi_version() == 15`, then tar-sync the source tree + `.venv` + `/opt/flare/bin/flare-nano-v37` to Rank 1 so `source_identity()` and runtime binaries are bit-for-bit identical across both hosts.

---

## 2. Official Checkpoint Staging (58.94 GiB)

Download official stock **`mistralai/NemoChonk-Nano-95B-A7B-Preview`** (revision `9cd610c3f4de49ebdaed5ca745acee74757713d6`, 4 safetensors shards, `60,861` tensor keys, `params.json` + `tekken.json`) onto local fast storage and symlink into `/var/cache/huggingface/hub/models--mistralai--NemoChonk-Nano-95B-A7B-Preview/snapshots/<rev>` and `/var/lib/flare/.cache/huggingface/hub/...` on Rank 0 (`ignition` looks up alias `nemochonk-nano` in `$HOME/.cache/huggingface/hub` because NemoChonk uses `params.json` rather than `config.json`).

---

## 3. Multi-Host TP2 RoCE Core Export

Use [`scripts/export-core.sh`](../scripts/export-core.sh) (always export fresh cores **without `--reuse-weights`**, with `CUBLAS_WORKSPACE_CONFIG=:4096:8` and `CUDA_DEVICE_MAX_CONNECTIONS=32`):

- **Rank 1 (`<WORKER_HOST>`):** joins rendezvous over dual-rail 200GbE CX7 RoCE (`ignition join --rank 1 --rendezvous 192.168.100.10:29640 ...`).
- **Rank 0 (head):** runs `ignition export nemochonk-nano --ranks 2 --roce-ring --max-concurrency 32 --prefill-chunk-size 4096 --mtp-draft-tokens 7 --speculative-token-capacity 128 --include-no-mtp --lm-head-quantization bf12 --gdp-quantization mxfp8 --draft-head-quantization mxfp8 --dense-quantization mxfp8 --expert-scale-compression csf --packed-prefill --mixed-prefill --autotune-effort default ...`.
- **Important Tuning Findings on 2× GB10 SM121 (Recipe v3.7):**
  - Keep `stream_overlap=true` (default) and export fresh cores **without `--reuse-weights`**.
  - Adding `--dense-quantization mxfp8 --expert-scale-compression csf` cuts model footprint by **`1.03 GiB/node`** (`33.20 GiB` loaded / `46.30 GiB` total with `4.19M` DCP KV), lowers warm 32k/64k TTFT by **`-30%` (`58.1 / 61.4 ms`)**, lifts Code 8k `C=1` to **`109.5 tok/s`**, and sets new highs on `composite_v2` (`0.9352`), `empirical_v2` (`0.9441`), and `lane4_coding` (`0.8000`).
  - Enable `grammar_delivery_enabled() -> True` (paired with merged `NVIDIA/hyperflare-inference#1364` and `CUDA_DEVICE_MAX_CONNECTIONS=32`) for **`107.7–112.2 tok/s`** strict `json_schema` (`24/24` exact).
  - Include `NVIDIA/hyperflare-inference#1407` whenever `--mixed-prefill` is enabled with Pixtral Vision (`1.000` Vision).
  - Include `#1509` and omit `#1508` (see [`BENCHMARKS.md`](BENCHMARKS.md) for the controlled `#1508` A/B exclusion).
  - **Optional DFlash2-v12 (`#884`):** Validated end-to-end (`131.4 / 135.1 tok/s` JSON, `43.22 GiB/node`), held back from production default due to lower `spark-eval-v2` (`0.9248`) and higher mixed ITL tail without `--mixed-prefill`.

---

## 4. Runtime Deployment (FHS `systemd` & Co-Hosting)

1. Install `/opt/flare/bin/flare-nano-v37` (`0755 root:flare`) on both nodes.
2. Install [`systemd/flare-cluster.service`](../systemd/flare-cluster.service) (Rank 0) and [`systemd/flare-rank1.service`](../systemd/flare-rank1.service) (Rank 1), or drop [`profiles/mistral5-nano-flare.conf`](../profiles/mistral5-nano-flare.conf) into `/etc/llm-switch/profiles/` and manage switching with [`nepenth/llm-switch`](https://github.com/nepenth/llm-switch) (`llm-switch validate mistral5-nano-flare`, `llm-switch switch mistral5-nano-flare`, or `llm-switch adopt mistral5-nano-flare`). Setting `COHOSTED_SERVICES=1` pauses co-hosted voice units during startup and resumes them automatically once `:8000` is ready.
3. **Required Rank 0 Flag:** Always pass `--tensor-parallel 2` on Rank 0 when launching a TP2 core with `--gpus 0`.
4. **Memory Budget (DCP `#538`):**
   - Loaded weights + runtime: **`33.20 GiB/node`** (`34.06 GiB` reported at serve startup).
   - **Co-hosted voice / multi-service budget:** `--memory-limit -14G --max-concurrency 32 --kv-cache-limit 4194304` allocates **`13.1 GiB/node`** (`4.19M` hot KV tokens = `4×` full 1M contexts, `32,768` pages, `580` snapshot slots), leaving **`66+ GiB/node` available UMA RAM** idle — plenty of headroom to co-host native Hyperflare voice services with `0 B` swap.
   - **In-RAM prefix cache only (`NVIDIA/hyperflare-inference#740`):** Do not enable `--prefix-cache-disk` on GB10 until concurrent NVMe restore Xids are resolved upstream.
5. **Co-Hosted Startup Ordering:** Always start `flare-rank1` + `flare-cluster` *before* co-hosted GPU services, and keep zero NFS mounts active at runtime.
