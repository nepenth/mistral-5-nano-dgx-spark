# Local Delta Patches & Upstream PR Provenance

This directory tracks the minimal local patches layered on top of upstream Hyperflare / FlashInfer / recipes PRs to enable multi-host TP2 RoCEv2 serving on **2× NVIDIA DGX Spark (GB10 SM121)**.

## Patch Index

1. **[`hyperflare-recipes-mistral5-multihost-roce.patch`](hyperflare-recipes-mistral5-multihost-roce.patch)** *(layered on `local-inference-lab/hyperflare-recipes#513` + `#517`, `#522`, `#523`, `#524`, `#527`)*:
   - **`vision.py` & `bootstrap.py`:** Streams 30-layer Pixtral vision weights through `Mistral5WeightLoader` instead of opening checkpoint safetensors directly from disk, fixing a multi-host Rank 1 `FileNotFoundError` during export/bootstrap.
   - **`decoder.py`:** Accepts RoCE collective runtimes (`_roce(vocab_rt)`) alongside NVLink/PCIe all-gather runtimes in `PreparedMistral5Decoder` TP vocabulary gather.
   - **`components/grammar_delivery.py` *(optional for async `#1223` core)*:** Enables multi-rank TP/RoCE async `Execution.grammar_delivery` (`return True` instead of `shard.world_size <= 1`). Omit this hunk when exporting the 24/7 synchronous-grammar fallback core (`mistral5-nano-sync-flare`).
2. **[`hyperflare-inference-template-override-and-broadcast-order.patch`](hyperflare-inference-template-override-and-broadcast-order.patch)** *(layered on `NVIDIA/hyperflare-inference` `main` `f8be69c0` + `#1155`, `#1163`, `#954`, `#1223`)*:
   - **`helios/src/frontend/mod.rs`:** Adds `FLARE_CHAT_TEMPLATE_OVERRIDE` env var support for Jinja templates (including Mistral 5's `TokenSegments` template) so operators can supply `templates/mistral5-thinkoff.jinja` without re-exporting cores.
   - **`helios/src/grammar_delivery.rs`:** Calls `maybe_broadcast_staging(...)` before `publish_staging_ready(...)` in `process_frame_job` so remote `GRAMMAR` frames are queued for peer ranks before releasing Rank 0's local GPU wait.

## Known Issue Under Upstream PR `NVIDIA/hyperflare-inference#1223`

- Enabling multi-host RoCE async `grammar_delivery` (`#1223`) boosts strict `json_schema` decode by **`+81%`** (`45.0 → 85.7–87.7 tok/s`, peak `101.8 tok/s`, `5.4–5.9 µs/rd` grammar wait).
- However, under repeated back-to-back `unconstrained warmup → cold prefill512 strict json_schema` transitions over multi-host RoCE, we observed an intermittent `RoCE proxy failed: two-shot op <seq> abandoned: kernel timed out` on Rank 0 (~4s spin-limit expiry) even with broadcast-first ordering.
- Running the identical 5-cycle cold-`prefill512` test on the synchronous-grammar core (`mistral5-nano-sync-flare`, without `#1223` async grammar) passes **5/5** cleanly (`44.2–44.9 tok/s`, zero timeouts), isolating the race to `#1223` multi-host RoCE `grammar_delivery`.
- **Recommendation:** Use `mistral5-nano-sync-flare` for unattended 24/7 serving until `#1223` resolves the multi-host RoCE `two-shot` race upstream, then switch to `mistral5-nano-flare` in one command.
