# Build, Export & Deployment Guide (`mistral-5-nano-dgx-spark`)

Complete reproducible instructions to build the **Hyperflare + FlashInfer SM121 + Mistral 5** stack, export a multi-host TP2 RoCEv2 core for **`mistralai/NemoChonk-Nano-95B-A7B-Preview`** (`SM121 / RoCE TP2 unqualified`), and deploy under FHS `systemd` units across two DGX Spark / ASUS Ascent GX10 nodes.

---

## 1. Upstream Stack & PR Assembly

| Repository | Base | Merged PRs | Local Patches (`patches/`) |
| :--- | :--- | :--- | :--- |
| `NVIDIA/hyperflare-inference` | `main` (`f8be69c0`, incl. `#1205`) | `#1155`, `#1163`, `#954`, `#1223` | `hyperflare-inference-template-override-and-broadcast-order.patch` (`FLARE_CHAT_TEMPLATE_OVERRIDE` + broadcast-first `GRAMMAR`) |
| `local-inference-lab/flashinfer` | `#588` | `#591`, `#592`, `#593`, `#594`, `#574` *(incl. `#547` SM121 GEMV wave tuning & pipelined MXFP8/NVFP4 TC-GEMV)* | None (submodules `3rdparty/{cccl,cutlass,spdlog}` initialized & symlinked under `flashinfer/data/`) |
| `local-inference-lab/hyperflare-recipes` | `#513` | `#517`, `#522`, `#523`, `#524`, `#527` | `hyperflare-recipes-mistral5-multihost-roce.patch` (`vision.py` `Mistral5WeightLoader`, `decoder.py` RoCE vocab gather, optional `grammar_delivery.py` multi-rank toggle) |

Run [`scripts/build-stack.sh`](../scripts/build-stack.sh) on Rank 0, verify `flare_heliopause.roce_abi_version() == 15`, then tar-sync the entire source tree + `.venv` + `/opt/flare/bin/flare-mistral5-eval` to Rank 1 so `source_identity()` is bit-for-bit identical across both hosts.

---

## 2. Official Checkpoint Staging (58.94 GiB)

Download official stock **`mistralai/NemoChonk-Nano-95B-A7B-Preview`** (revision `9cd610c3f4de49ebdaed5ca745acee74757713d6`, 4 safetensors shards, `60,861` tensor keys, `params.json` + `tekken.json`) onto local fast storage and symlink into `/var/cache/huggingface/hub/models--mistralai--NemoChonk-Nano-95B-A7B-Preview/snapshots/<rev>` and `/var/lib/flare/.cache/huggingface/hub/...` on Rank 0 (`ignition` looks up alias `nemochonk-nano` in `$HOME/.cache/huggingface/hub` because NemoChonk uses `params.json` rather than `config.json`).

---

## 3. Multi-Host TP2 RoCE Core Export

Use [`scripts/export-core.sh`](../scripts/export-core.sh):

- **Rank 1 (`<WORKER_HOST>`):** joins rendezvous over dual-rail 200GbE CX7 RoCE (`ignition join --rank 1 --rendezvous 192.168.100.10:29510 ...`).
- **Rank 0 (head):** runs `ignition export nemochonk-nano --tensor-parallel 2 --prefill-chunk-size 4096 --max-concurrency 8 --draft-head-quantization nvfp4 --include-no-mtp --autotune-effort default ...`.
- **Important Tuning Findings on 2× GB10 SM121:**
  - Keep `stream_overlap=true` (default) — disabling it (`--no-stream-overlap`) regressed decode by `+0.8–2.1 ms/round`.
  - Keep `--draft-head-quantization nvfp4` — lossless under rejection sampling (`233 GB/s`, `0.97 ms/step`).
  - **Sync vs Async Grammar Cores:**
    - Leave `components/grammar_delivery.py` at upstream `shard.world_size <= 1` for the **24/7 production sync core** (`mistral5-nano-sync-flare`).
    - Apply the `grammar_delivery.py` hunk only when building the **async `#1223` core** (`mistral5-nano-flare`) for `+81%` strict JSON throughput (`85.7–87.7 tok/s`), and use `--reuse-weights` against the base core to save ~64 GiB of NVMe space (keep the base core intact while weight blobs are shared).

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
