# Build, Export & Deployment Guide (`mistral-5-nano-dgx-spark`)

Complete reproducible instructions to build the **Hyperflare + FlashInfer SM121 + Mistral 5** stack, export a multi-host TP2 RoCEv2 core for **`mistralai/NemoChonk-Nano-95B-A7B-Preview`** (`SM121 / RoCEv2 TP2`), and deploy under FHS `systemd` units across two DGX Spark / ASUS Ascent GX10 nodes.

---

## 1. Upstream Stack & PR Assembly (Recipe v3.2)

| Repository | Base | Merged / Stacked PRs | Notes |
| :--- | :--- | :--- | :--- |
| `NVIDIA/hyperflare-inference` | `e3fd1a291` | `#1364` (multi-rank `grammar_delivery`), `#1264` (`thinking_token_budget`), `#1359`, `#1324`, `#1336`, `#1389`, `#1349`, `#880`, `#1407` (vision mixed-prefill guard) | Binary `/opt/flare/bin/flare-flash-v37` |
| `local-inference-lab/flashinfer` | `main` (`a6abb9fe`) | `#703`, `#714`, `#740`, `#616`, `#617` | Submodules `{cccl,cutlass,spdlog}` symlinked under `flashinfer/data/` |
| `local-inference-lab/hyperflare-recipes` | `main` (`99bb1183`) | `#552` (BF12 `lm_head`), `#538` (DCP), `#558` (native think-off), `#632`, `#619`, `#629`, `#630`, `#631`, `#628`, `#543`, `#561` | Local 1-line `return True` in `hyperflare_recipes/components/grammar_delivery.py` to activate merged `#1364` on TP>1 |

Run [`scripts/build-stack.sh`](../scripts/build-stack.sh) on Rank 0, verify `flare_heliopause.roce_abi_version() == 15`, then tar-sync the entire source tree + `.venv` + `/opt/flare/bin/flare-mistral5-eval` to Rank 1 so `source_identity()` is bit-for-bit identical across both hosts.

---

## 2. Official Checkpoint Staging (58.94 GiB)

Download official stock **`mistralai/NemoChonk-Nano-95B-A7B-Preview`** (revision `9cd610c3f4de49ebdaed5ca745acee74757713d6`, 4 safetensors shards, `60,861` tensor keys, `params.json` + `tekken.json`) onto local fast storage and symlink into `/var/cache/huggingface/hub/models--mistralai--NemoChonk-Nano-95B-A7B-Preview/snapshots/<rev>` and `/var/lib/flare/.cache/huggingface/hub/...` on Rank 0 (`ignition` looks up alias `nemochonk-nano` in `$HOME/.cache/huggingface/hub` because NemoChonk uses `params.json` rather than `config.json`).

---

## 3. Multi-Host TP2 RoCE Core Export

Use [`scripts/export-core.sh`](../scripts/export-core.sh):

- **Rank 1 (`<WORKER_HOST>`):** joins rendezvous over dual-rail 200GbE CX7 RoCE (`ignition join --rank 1 --rendezvous 192.168.100.10:29510 ...`).
- **Rank 0 (head):** runs `ignition export nemochonk-nano --ranks 2 --roce-ring --max-concurrency 32 --prefill-chunk-size 4096 --mtp-draft-tokens 7 --speculative-token-capacity 128 --include-no-mtp --lm-head-quantization bf12 --gdp-quantization mxfp8 --draft-head-quantization mxfp8 --packed-prefill --mixed-prefill --autotune-effort default ...`.
- **Important Tuning Findings on 2× GB10 SM121 (Recipe v3.2):**
  - Keep `stream_overlap=true` (default).
  - Use `--lm-head-quantization bf12 --gdp-quantization mxfp8 --draft-head-quantization mxfp8 --mtp-draft-tokens 7 --speculative-token-capacity 128` for faster decode (`100.5 t/s` Code C=1, `79.2 t/s` Prose C=1, `462.6 t/s` Count C=4).
  - Enable `grammar_delivery_enabled() -> True` (paired with merged `NVIDIA/hyperflare-inference#1364` and `CUDA_DEVICE_MAX_CONNECTIONS=32`) to jump strict `json_schema` from `57.0 tok/s` to **`103.8–114.8 tok/s`** (`24/24` exact, **`136.0 tok/s`** eval).
  - Include `NVIDIA/hyperflare-inference#1407` whenever `--mixed-prefill` is enabled with Pixtral Vision (`9/9` solo + concurrent PASS).

---

## 4. Runtime Deployment (FHS `systemd` & Co-Hosting)

1. Install `/opt/flare/bin/flare-mistral5-eval` (`0755 root:flare`) on both nodes.
2. Install [`templates/mistral5-thinkoff.jinja`](../templates/mistral5-thinkoff.jinja) to `/opt/flare/templates/mistral5-thinkoff.jinja` (`0644 root:flare`) on Rank 0.
3. Install [`systemd/flare-cluster.service`](../systemd/flare-cluster.service) (Rank 0) and [`systemd/flare-rank1.service`](../systemd/flare-rank1.service) (Rank 1), or drop [`profiles/mistral5-nano-flare.conf`](../profiles/mistral5-nano-flare.conf) into `/etc/llm-switch/profiles/` and manage switching with [`nepenth/llm-switch`](https://github.com/nepenth/llm-switch) (`llm-switch validate mistral5-nano-flare`, `llm-switch switch mistral5-nano-flare`, or `llm-switch adopt mistral5-nano-flare`). Setting `COHOSTED_SERVICES=1` pauses co-hosted voice units during startup and resumes them automatically once `:8000` is ready.
4. **Required Rank 0 Flag:** Always pass `--tensor-parallel 2` on Rank 0 when launching a TP2 core with `--gpus 0`.
5. **Memory Budget:**
   - Loaded weights + runtime: **`37.6 GiB/node`**.
   - **Co-hosted voice / multi-service budget:** `--memory-limit -14G --kv-cache-limit 4194304` allocates `25.3 GiB/node` (`4.19M` hot KV tokens = `4×` full 1M contexts), leaving **`35–37 GiB` available UMA RAM/node** even alongside a co-hosted voice stack.
   - **Dedicated LLM cluster:** Omit `--kv-cache-limit` (keep `--memory-limit -10G`) to auto-cap at **`8,389,120` hot GPU KV tokens** (`50.5 GiB/node`, `8×` full 1M contexts) with `23–24 GiB/node` free.
6. **Co-Hosted Startup Ordering:** Always start `flare-rank1` + `flare-cluster` *before* co-hosted GPU services, and keep zero NFS mounts active at runtime.
