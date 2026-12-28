# Build, Export & Deployment Guide (`mistral-5-nano-dgx-spark`)

Complete reproducible instructions to build the **Hyperflare + FlashInfer SM121 + Mistral 5** stack, export a multi-host TP2 RoCEv2 core for **`mistralai/NemoChonk-Nano-95B-A7B-Preview`** (`SM121 / RoCEv2 TP2`), and deploy under FHS `systemd` units across two DGX Spark / ASUS Ascent GX10 nodes.

---

## 1. Upstream Stack & PR Assembly (Recipe v3.6)

| Repository | Base | Merged / Stacked PRs | Notes |
| :--- | :--- | :--- | :--- |
| `NVIDIA/hyperflare-inference` | `8b41e5f59da2` | Merged: `#1518` (Codex Remote Compaction V2), `#1504` (peer completion poll), `#1486` (VMM demotion & shared-KV eviction), `#1493`+`#1502` (GB10 strided bounce), `#1482` (zero-copy prefix split), `#1364` (multi-rank `grammar_delivery`), `#1264` (`thinking_token_budget`). Cherry-picks: **`#1521`** (independent per-prompt Philox RNG keys in packed MTP verification), **`#1516`** (`MappedHost` `va_guard` 32 MiB alignment), `#1509` (literal control markers in tool args), `#1407` (v2 vision mixed-prefill guard), `#1490` (`AudioFeatureSlot` cache), `#1488` (`SpeechPromptFormat`), `#1190`, `#880` (`reasoning_effort="none"`) | Binary `/opt/flare/bin/flare-nano-v36` (`#1508` intentionally omitted — see [`BENCHMARKS.md`](BENCHMARKS.md)) |
| `local-inference-lab/flashinfer` | `main` (`a6abb9fe`) | `#703`, `#714`, `#740`, `#616`, `#617` | Proven Dec-24 SM121 kernels (`+12–13.6%` faster at `C=4` than Dec-27 `91231b12`); submodules `{cccl,cutlass,spdlog}` symlinked under `flashinfer/data/` |
| `local-inference-lab/hyperflare-recipes` | `main` (`99bb1183`) | `#552` (BF12 `lm_head`), `#538` (DCP), `#558` (native think-off), `#632`, `#619`, `#629`, `#630`, `#631`, `#628`, `#543`, `#561` | Local 1-line `return True` in `hyperflare_recipes/components/grammar_delivery.py` to activate merged `#1364` on TP>1 |

Run [`scripts/build-stack.sh`](../scripts/build-stack.sh) on Rank 0, verify `flare_heliopause.roce_abi_version() == 15`, then tar-sync the source tree + `.venv` + `/opt/flare/bin/flare-nano-v36` to Rank 1 so `source_identity()` and runtime binaries are bit-for-bit identical across both hosts.

---

## 2. Official Checkpoint Staging (58.94 GiB)

Download official stock **`mistralai/NemoChonk-Nano-95B-A7B-Preview`** (revision `9cd610c3f4de49ebdaed5ca745acee74757713d6`, 4 safetensors shards, `60,861` tensor keys, `params.json` + `tekken.json`) onto local fast storage and symlink into `/var/cache/huggingface/hub/models--mistralai--NemoChonk-Nano-95B-A7B-Preview/snapshots/<rev>` and `/var/lib/flare/.cache/huggingface/hub/...` on Rank 0 (`ignition` looks up alias `nemochonk-nano` in `$HOME/.cache/huggingface/hub` because NemoChonk uses `params.json` rather than `config.json`).

---

## 3. Multi-Host TP2 RoCE Core Export

Use [`scripts/export-core.sh`](../scripts/export-core.sh) (note: upgrading an existing Recipe v3.2/v3.4 deployment to Recipe v3.6 only requires installing `/opt/flare/bin/flare-nano-v36` — no core re-export is needed; set `CUBLAS_WORKSPACE_CONFIG=:4096:8` if exporting fresh on Linux 7.0 / CUDA 580.196+):

- **Rank 1 (`<WORKER_HOST>`):** joins rendezvous over dual-rail 200GbE CX7 RoCE (`ignition join --rank 1 --rendezvous 192.168.100.10:29640 ...`).
- **Rank 0 (head):** runs `ignition export nemochonk-nano --ranks 2 --roce-ring --max-concurrency 32 --prefill-chunk-size 4096 --mtp-draft-tokens 7 --speculative-token-capacity 128 --include-no-mtp --lm-head-quantization bf12 --gdp-quantization mxfp8 --draft-head-quantization mxfp8 --packed-prefill --mixed-prefill --autotune-effort default ...`.
- **Important Tuning Findings on 2× GB10 SM121 (Recipe v3.4):**
  - Keep `stream_overlap=true` (default) and export fresh cores **without `--reuse-weights`**.
  - Use `--lm-head-quantization bf12 --gdp-quantization mxfp8 --draft-head-quantization mxfp8 --mtp-draft-tokens 7 --speculative-token-capacity 128` for fastest decode (`107.1 / 101.1 t/s` Code 8k/1k C=1, `80.2 / 79.9 t/s` Prose 8k/1k C=1, `482.0 t/s` Count C=4).
  - Enable `grammar_delivery_enabled() -> True` (paired with merged `NVIDIA/hyperflare-inference#1364` and `CUDA_DEVICE_MAX_CONNECTIONS=32`) to reach **`109.5–115.9 tok/s`** strict `json_schema` (`24/24` exact).
  - Include `NVIDIA/hyperflare-inference#1407` whenever `--mixed-prefill` is enabled with Pixtral Vision (`9/9` solo + concurrent PASS).
  - Include `#1509` and omit `#1508` for clean tool-call parsing and `96/100` (`95%` Hard Mode, `0` fails, `safety_gate: PASS`).

---

## 4. Runtime Deployment (FHS `systemd` & Co-Hosting)

1. Install `/opt/flare/bin/flare-nano-v36` (`0755 root:flare`) on both nodes.
2. Install [`systemd/flare-cluster.service`](../systemd/flare-cluster.service) (Rank 0) and [`systemd/flare-rank1.service`](../systemd/flare-rank1.service) (Rank 1), or drop [`profiles/mistral5-nano-flare.conf`](../profiles/mistral5-nano-flare.conf) into `/etc/llm-switch/profiles/` and manage switching with [`nepenth/llm-switch`](https://github.com/nepenth/llm-switch) (`llm-switch validate mistral5-nano-flare`, `llm-switch switch mistral5-nano-flare`, or `llm-switch adopt mistral5-nano-flare`). Setting `COHOSTED_SERVICES=1` pauses co-hosted voice units during startup and resumes them automatically once `:8000` is ready.
3. **Required Rank 0 Flag:** Always pass `--tensor-parallel 2` on Rank 0 when launching a TP2 core with `--gpus 0`.
4. **Memory Budget (DCP `#538`):**
   - Loaded weights + runtime: **`34.23 GiB/node`**.
   - **Co-hosted voice / multi-service budget:** `--memory-limit -14G --max-concurrency 32 --kv-cache-limit 4194304` allocates **`13.1 GiB/node`** (`4.19M` hot KV tokens = `4×` full 1M contexts, `32,768` pages, `580` snapshot slots), leaving **`66–67 GiB/node` available UMA RAM** idle — plenty of headroom to co-host native Hyperflare voice services with `0 B` swap.
   - **In-RAM prefix cache only (`NVIDIA/hyperflare-inference#740`):** Do not enable `--prefix-cache-disk` on GB10 until concurrent NVMe restore Xids are resolved upstream.
5. **Co-Hosted Startup Ordering:** Always start `flare-rank1` + `flare-cluster` *before* co-hosted GPU services, and keep zero NFS mounts active at runtime.
