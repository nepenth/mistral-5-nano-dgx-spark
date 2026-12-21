# Local Delta Patches & Upstream PR Provenance (V3.1)

This directory tracks the minimal local patches layered on top of upstream Hyperflare / FlashInfer / recipes PRs to enable multi-host TP2 RoCEv2 serving on **2× NVIDIA DGX Spark (GB10 SM121)** (`SM121 / RoCE TP2 unqualified`).

## V3.1 Upstream Merge Status (as of 2026-12-20)

Most of the V3.1 stack is now **merged upstream** on `main`:

- **Merged in `local-inference-lab/hyperflare-recipes`:**
  - `#558` *(2026-12-20)* — Native `enable_thinking=false` and `reasoning_effort="none"` `[THINK][/THINK]` prefill + `minimal`/`medium` mapping in Mistral 5 `chat_template.jinja` (`14/14` tests; eliminates `FLARE_CHAT_TEMPLATE_OVERRIDE`).
  - `#538` *(2026-12-20)* — TP2/TP4 Decode Context Parallelism (DCP) with Vision & MTP (`-50%` KV VRAM, `+17.4%` Code C1).
  - `#556` *(2026-12-20)* — Autotune direct selected-attention tactics at `>=64` CTAs below `split_row_limit`.
  - `#513` — Initial Mistral 5 NemoChonk Nano recipe.
- **Merged in `local-inference-lab/flashinfer`:**
  - `#616` *(2026-12-20)* — Explicit direct override in `launch_sparse_paged_gqa`.
  - `#617` *(2026-12-19)* — SM121 wide NVFP4 and BF16 LM-head defaults.
- **Merged in `NVIDIA/hyperflare-inference`:**
  - `#1255` *(2026-12-19)* — Size local GPU filter per host for multi-host deployment selection.
- **Ready To Merge in `NVIDIA/hyperflare-inference`:**
  - `#1223` (incl. `ef994bcf`), `#1190`, `#880`, and `#1163`.

## Patch Index

1. **[`hyperflare-recipes-mistral5-multihost-roce.patch`](hyperflare-recipes-mistral5-multihost-roce.patch)** *(multi-host TP2 RoCEv2 delta)*:
   - **`vision.py` & `bootstrap.py`:** Streams 30-layer Pixtral vision weights through `Mistral5WeightLoader` instead of opening checkpoint safetensors directly from disk, fixing a multi-host Rank 1 `FileNotFoundError` during export/bootstrap.
   - **`decoder.py`:** Accepts RoCE collective runtimes (`_roce(vocab_rt)`) alongside NVLink/PCIe all-gather runtimes in `PreparedMistral5Decoder` TP vocabulary gather.
   - **`components/grammar_delivery.py` *(enabled by default for V3.1 `#1223` cores)*:** Enables multi-rank TP/RoCE async `Execution.grammar_delivery` (`return True` instead of `shard.world_size <= 1`). Omit only this hunk if exporting a legacy synchronous-grammar rollback core (`mistral5-nano-sync-flare`).
2. **[`hyperflare-inference-template-override-and-broadcast-order.patch`](hyperflare-inference-template-override-and-broadcast-order.patch)** *(layered on `NVIDIA/hyperflare-inference` `main` + `#1223`, `#1190`, `#880`, `#1163`)*:
   - **`helios/src/frontend/mod.rs` *(optional / legacy compatibility)*:** Adds `FLARE_CHAT_TEMPLATE_OVERRIDE` env var support for Jinja templates. **No longer required on V3.1** because `local-inference-lab/hyperflare-recipes#558` is merged upstream and bakes native think-off directly into exported cores; retained only for compatibility with pre-`#558` rollback cores.
   - **`helios/src/grammar_delivery.rs`:** Calls `maybe_broadcast_staging(...)` before `publish_staging_ready(...)` in `process_frame_job` so remote `GRAMMAR` frames are queued for peer ranks before releasing Rank 0's local GPU wait.

## Multi-Host RoCE Async Grammar Status (`NVIDIA/hyperflare-inference#1223` — Resolved in V3.1)

- **Resolved (`ef994bcf`):** The earlier pre-V3.1 intermittent cold-prefill `RoCE proxy failed: two-shot op <seq> abandoned: kernel timed out` race under multi-host RoCE async `grammar_delivery` was **resolved in upstream commit `ef994bcf`** by setting `CUDA_DEVICE_MAX_CONNECTIONS=32` on single-GPU ranks.
- **V3.1 Verification Receipts:** **`20/20`** alternating cold `prefill1024`/`prefill512` + mixed `C=4` RoCE stress PASS (**`113.8 tok/s`** isolated eval, **`118.7 tok/s`** 20-item peak strict `json_schema`, **`0` timeouts**, **`0` GPU Xids**).
- **Production Default:** **`mistral5-nano-flare`** (V3.1 DCP `#538` + `#1223` async grammar + `#556`/`#616`/`#617` + `#558` native think-off) is the **24/7 production default**. `mistral5-nano-sync-flare` remains available solely as a legacy synchronous-grammar rollback.
- **Tracked Open Issue (`NVIDIA/hyperflare-inference#740`):** Keep `--prefix-cache-disk` disabled on GB10 until concurrent NVMe restore Xid 13/32/69 is fixed upstream; V3.1 runs in-RAM 4.19M DCP KV cleanly (`82.5 ms` 64k warm hit, `0` Xids).
