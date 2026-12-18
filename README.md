# Mistral 5 Nano (`NemoChonk-Nano-95B-A7B-Preview`) on 2× NVIDIA DGX Spark (GB10 SM121)

Production **Hyperflare TP2 over dual-rail 200GbE ConnectX-7 RoCEv2** serving recipe, build scripts, patches, and verified benchmarks for **official stock [`mistralai/NemoChonk-Nano-95B-A7B-Preview`](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview)** (100% unmodified MXFP4/MXFP8/BF16 target weights + lossless NVFP4 depth-3 MTP draft head + native 30-layer Pixtral vision) on **2× NVIDIA DGX Spark / ASUS Ascent GX10 (GB10 SM121, 256 GiB UMA total)**.

> **Qualification Label:** All 2× GB10 results in this repository are **`SM121 / RoCE TP2 unqualified`** (upstream `hyperflare-recipes#513` targets SM120 PCIe).

---

## Highlights

- **Tiny Footprint (`37.6 GiB/node`):** Leaves **`35–37 GiB` available UMA RAM per node** even while co-hosting a live multi-service voice stack *and* holding **`4.19M` hot paged GPU KV tokens** (`25.3 GiB/node`, `4×` full 1M contexts), or scales to **`8.39M` hot GPU KV tokens** (`50.5 GiB/node`, `8×` full 1M contexts) with `23–24 GiB/node` free on dedicated clusters.
- **Tool Calling & Agent Quality (`tool-eval-bench`, 109 scenarios Hard Mode, `seed 42`, `T=0.0`):**
  - **`93 / 100`** (`202/218` points, ★★★★★ Excellent) · **Deployability `85 / 100`** (`1.9 s` median turn)
  - **`100%`** Structured Output (`O`), **`92%`** Safety & Boundaries (`K`), **`95%`** Context & State (`I`), **`88%`** Toolset Scale (`L`), **`88%`** Hard Mode (`P`, `70/80`)
  - **`doctor`:** `5/5` PASS (`112 ms` idle TTFT, `10.2×` KV cache speedup, `12/12` canary)
- **Throughput (`llama-benchy`, `pp2048 tg128`, `runs=3`):**
  - `d0`: **`5,199` pp / `77.4` (`c=1`) → `191.2` (`c=4`) tok/s** · `490 ms` TTFT
  - `d4096`: **`6,078` pp / `81.7` (`c=1`) → `168.6` (`c=4`) tok/s** · `1,106 ms` TTFT
  - `d8192`: **`6,119` pp / `80.6` (`c=1`) → `163.7` (`c=4`) tok/s** · `1,769 ms` TTFT
- **Long-Context Prefill & Prefix Cache:** **`6,358 tok/s`** 32k cold prefill (`4.87 s`), **`6,334 tok/s`** 64k cold prefill (`9.78 s`), **`114 ms`** 64k warm prefix hit (`85.8×` speedup), backed by `50 GiB` persistent ZKV1 NVMe prefix cache (`TimeoutStopSec=105`, `--prefix-cache-drain-on-shutdown=90s`).
- **Multimodal Vision:** Full 30-layer Pixtral ViT streaming over multi-host TP2 RoCE (`100%` vision protocol pass).
- **Hardened Think-OFF Template:** [`templates/mistral5-thinkoff.jinja`](templates/mistral5-thinkoff.jinja) adds strict `reasoning_tokens == 0` enforcement when `enable_thinking=false` or `reasoning_effort="none"` while keeping `low`/`high`/`max` intact.

---

## Serving Profiles & Tradeoffs

| Profile | Core Config | Constrained JSON (`json_schema`) | Unconstrained Decode (`c=1` / `c=4`) | Recommended Use |
| :--- | :--- | :---: | :---: | :--- |
| **`mistral5-nano-sync-flare`** *(default live)* | `flashinfer#574` SM121 + sync grammar delivery | `44.5 tok/s` (`w=1`, `0` timeouts) | `77–82` / `164–191 tok/s` | **24/7 unattended production** until `hyperflare-inference#1223` cold-`prefill512` RoCE race is resolved |
| **`mistral5-nano-flare`** *(async `#1223`)* | `flashinfer#574` SM121 + `#1223` multi-host RoCE async grammar | **`85.7–87.7 tok/s`** (`w=4`, peak `101.8`, `+81%`) | `77–82` / `164–191 tok/s` | Max constrained JSON throughput / `#1223` verification (see [Known `#1223` Multi-Host RoCE Issue](patches/README.md)) |

---

## Quick Start

1. **Build & sync the stack** across Rank 0 and Rank 1 (identical `source_identity()` required): see [`docs/BUILD.md`](docs/BUILD.md) and [`scripts/build-stack.sh`](scripts/build-stack.sh).
2. **Export the TP2 RoCE core** (stock weights + `--draft-head-quantization nvfp4` + `--include-no-mtp`): see [`scripts/export-core.sh`](scripts/export-core.sh).
3. **Install systemd units or `llm-switch` profiles:** [`systemd/`](systemd/), [`profiles/`](profiles/), and [`templates/mistral5-thinkoff.jinja`](templates/mistral5-thinkoff.jinja).
4. **Verify:** run the standalone OpenAI-compatible scripts in [`benchmarks/`](benchmarks/).

---

## Repository Layout

- [`docs/BUILD.md`](docs/BUILD.md) — Exact upstream PR assembly, SM121 build, RoCE ABI-15 check, multi-host export, and systemd/co-hosting setup.
- [`docs/BENCHMARKS.md`](docs/BENCHMARKS.md) — Full `tool-eval-bench` Hard Mode, `llama-benchy`, `--spec-bench`, `c1_c4_bench`, `mixed_itl_bench`, `bench_constrained_json`, and `nsys` SM121 decode breakdown.
- [`patches/`](patches/README.md) — Exact local multi-host TP2 RoCE patches (`vision.py`, `decoder.py`, `grammar_delivery.py`, `FLARE_CHAT_TEMPLATE_OVERRIDE`) and upstream PR provenance.
- [`profiles/`](profiles/) — Drop-in `llm-switch` profiles (`mistral5-nano-sync-flare.conf` + `mistral5-nano-flare.conf`).
- [`scripts/`](scripts/) — `build-stack.sh`, `export-core.sh`, and `check-privacy.sh`.
- [`systemd/`](systemd/) — Sanitized FHS `flare-cluster.service` and `flare-rank1.service` templates.
- [`templates/`](templates/mistral5-thinkoff.jinja) — Hardened `mistral5-thinkoff.jinja` chat template.
- [`benchmarks/`](benchmarks/) — Standalone OpenAI-compatible verification scripts.

## License

MIT — see [`LICENSE`](LICENSE).
