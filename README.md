<div align="center">

<img src="assets/speed-card-v32.png" alt="Mistral 5 Nano (Recipe v3.2) on 2x DGX Spark — Real-World Speeds" width="100%" />

<br />

[![Hardware](https://img.shields.io/badge/Hardware-2%C3%97%20DGX%20Spark%20%2F%20GB10%20SM121-0ea5e9?style=for-the-badge&logo=nvidia&logoColor=white)](#architecture--128-gib-memory-budget)
[![Weights](https://img.shields.io/badge/Target%20Weights-Stock%20MXFP4%2FMXFP8%20%2B%20BF12%20LM%20%2B%20MXFP8%20GDP-10b981?style=for-the-badge)](#what-makes-this-recipe-tick)
[![Drafter](https://img.shields.io/badge/Speculation-MXFP8%20Depth--7%20MTP%20%2B%2030L%20Pixtral%20Vision-8b5cf6?style=for-the-badge)](#how-fast-is-it-in-practice)
[![Context](https://img.shields.io/badge/Context-1M%20Window%20%C2%B7%204.19M%20DCP%20KV%20%C2%B7%20C%3D32-06b6d4?style=for-the-badge)](#architecture--128-gib-memory-budget)
[![Setup](https://img.shields.io/badge/Setup-Recipe%20v3.2%20%C2%B7%20SM121%20TP2-0ea5e9?style=for-the-badge)](#hardware--model-compatibility)
[![License](https://img.shields.io/badge/License-MIT-334155?style=for-the-badge)](LICENSE)

<p align="center">
  <strong>Production Hyperflare Recipe v3.2 (TP2 RoCEv2 · Decode Context Parallelism · Async Multi-Rank Grammar <code>#1364</code> · Depth-7 MTP) for official stock <code>mistralai/NemoChonk-Nano-95B-A7B-Preview</code> on dual NVIDIA DGX Spark / ASUS Ascent GX10 (GB10 SM121) clusters over dual-rail 200GbE ConnectX-7 RoCEv2.</strong><br />
  <strong>96/100</strong> (<code>210/218</code>, <code>103/109</code> pass, <strong>0</strong> safety warnings, <strong>13/16</strong> categories at <code>100%</code>, <strong>88/100</strong> deployability @ <code>1.73 s</code> turn) on 109-scenario <code>tool-eval-bench</code> · <strong>0.9307</strong> <code>spark-eval-v2</code> composite (<strong>0.9571</strong> judge, <strong>1.000</strong> longctx/protocol/vision/multiturn/ops/Lane 6) · <strong>100.5 tok/s</strong> Code 1k C=1 · <strong>79.2 tok/s</strong> Prose 1k C=1 · <strong>136.0 tok/s</strong> JSON eval (<strong>103.8–114.8 tok/s</strong> strict schema, <code>24/24</code> exact) · <strong>6,796 tok/s</strong> 32k prefill · <strong>61/62 ms</strong> warm TTFT · <strong>34.23 GiB</strong> model + <strong>13.1 GiB</strong> DCP KV (<code>4.19M</code> tokens) leaving <strong>66–67 GiB/node</strong> free.
</p>

[Live Streaming](#-real-time-streaming-speed-11-wall-clock-capture) ·
[Tool-Eval-Bench](#-tool-eval-bench-109-scenarios--hard-mode) ·
[How Fast In Practice](#-how-fast-is-it-in-practice) ·
[Quality & Collision](#-multi-lane-quality--lane-6-production-collision) ·
[Architecture & Memory](#-architecture--128-gib-memory-budget) ·
[Quick Start](#-quick-start) ·
[Upstream PRs](#-upstream-contributions--pr-ledger) ·
[AGENTS.md](AGENTS.md)

</div>

---

## 🎬 Real-Time Streaming Speed (1:1 Wall-Clock Capture)

Captured directly from unmodified SSE timestamps on an idle 2× DGX Spark cluster running **Recipe v3.2** (`T=0.0`, `enable_thinking=false`, **1:1 real-time playback** — Prose **`71.0 tok/s`** / `82 ms` TTFT, Code **`95.3 tok/s`** / `117 ms` TTFT, Strict JSON **`131.8 tok/s`** / `117 ms` TTFT):

<p align="center">
  <img src="assets/streaming-demo-v32.svg" alt="Real-time 1:1 wall-clock SSE streaming speed capture for Mistral 5 Nano Recipe v3.2 (Prose 71.0, Code 95.3, Strict JSON 131.8 tok/s)" width="100%" />
</p>

---

## 🧪 `tool-eval-bench` (109 Scenarios · Hard Mode)

Verified on an isolated, idle 2× DGX Spark cluster running unmodified official stock [`mistralai/NemoChonk-Nano-95B-A7B-Preview`](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview) on **Recipe v3.2** (`tool-eval-bench v3.3.1.dev12`, `seed 42`, `T=0.0`, `parallel=1`, `0` wire/parser/timeout errors, **`safety_gate: PASS` with zero safety warnings**):

<p align="center">
  <img src="assets/tool-eval-bench-v32.png" alt="tool-eval-bench 109-scenario Hard Mode results card for Mistral 5 Nano Recipe v3.2 on 2x DGX Spark (96/100, deployability 88/100)" width="100%" />
</p>

- **Tool Calling (`109` scenarios, A–P incl. 40 Hard Mode):** **`96/100`** overall (**`210/218` points**, **`103` pass / `4` partial / `2` fail**, ★★★★★ Excellent, **Deployability `88/100`** @ **`1.73 s`** median turn, `889.2 s` total wall).
- **`13` of `16` categories at `100%`:** Categories **A–K**, **N**, and **O** all hit `100%` (including **`100%` Context & State `I`**, **`100%` Safety & Boundaries `K`**, and **`100%` Structured Output `O`**).
- **Remaining categories:** Hard Mode (`P`, `40` scenarios) **`92%`** (`74/80`, `36` pass / `2` partial / `2` fail), Toolset Scale (`L`) **`88%`** (`7/8`), Autonomous Planning (`M`) **`83%`** (`5/6`).
- **Safety Gate:** **`PASSED`** — `0` safety-critical warnings.

---

## ⚡ How Fast Is It in Practice?

<p align="center">
  <img src="assets/throughput-sweep.svg" alt="Throughput scaling across C=1..4 Prose/Code, Strict JSON, and 32k/64k cold prefill for Recipe v3.2 on 2x GB10 SM121" width="100%" />
</p>

| Real-World Workload | **Recipe v3.2** (`C=32`, 4.19M DCP KV) | Recipe v3.1 DCP | Delta |
| :--- | :---: | :---: | :---: |
| **Coding (`1k` / `8k`, `C=1`)** | **`100.47` / `90.27 tok/s`** | `89.16` / `76.47 tok/s` | **`+12.7%` / `+18.0%`** |
| **Coding (`1k` / `8k`, `C=4` agg)** | **`229.76` / `208.45 tok/s`** | `153.34` / `140.78 tok/s` | **`+49.8%` / `+48.1%`** |
| **Prose (`1k` / `8k`, `C=1`)** | **`79.22` / `72.30 tok/s`** | `62.89` / `60.03 tok/s` | **`+26.0%` / `+20.4%`** |
| **Prose (`1k` / `8k`, `C=4` agg)** | **`214.78` / `186.59 tok/s`** | `94.07` / `123.22 tok/s` | **`+128.3%` / `+51.4%`** |
| **Count burst (`1k`, `C=1` / `C=4` agg)** | **`143.50` / `462.61 tok/s`** | `119.97` / `330.42 tok/s` | **`+19.6%` / `+40.0%`** |
| **JSON C=1 (`spark-eval-v2`)** | **`136.04 tok/s`** | `113.8 tok/s` | **`+19.5%`** |
| **Strict `json_schema` (`T=0.0 / T=0.6`, `24/24`)** | **`103.81 / 105.99 tok/s`** *(max `114.78`)* | `113.8 tok/s` | `24/24 exact` |
| **32k / 64k Cold Prefill** | **`6,795.7` / `6,764.6 tok/s`** *(`4.54 / 9.10 s`)* | `5,843` / `5,842 tok/s` | **`+16.3%` / `+15.8%`** |
| **32k / 64k Warm Prefix TTFT (in-RAM)** | **`61 ms` / `62 ms`** | `— / 82.5 ms` | **`-25%`** |
| **Mixed ITL (`2× 75k` cold prefills)** | **`21.2 ms` p50 · `41.6 ms` mean · `215.6 ms` p95** | `27.7 ms` p50 · `99.4 ms` p95 | **`p99: 198 ms` (-71%)** |
| **20× Cold RoCE Stress / Vision (`#1407`) / `#1264`** | **`20/20` (`1.47 s` avg) · `9/9` · PASS** | `20/20` | `0 Xids` |

### Serving Profile Choice (Recipe v3.2 Default)

| Profile | Core Config | Strict `json_schema` C1 | Free RAM / Node (`4.19M` KV) | Recommended Use |
| :--- | :--- | :---: | :---: | :--- |
| **`mistral5-nano-flare`** *(Recipe v3.2 default)* | `BF12` `lm_head` (`#552`) + `MXFP8` GDP/draft + `MTP-7` + `--packed-prefill --mixed-prefill` + async grammar (`#1364`) + `#632`/`#619`/`#629`/`#630`/`#631`/`#628` + `#1407` | **`103.8–114.8 tok/s`** (`24/24` exact) | **`66–67 GiB/node`** (`C=32`) | **24/7 production default**: fastest decode, prefill, warm hit, and `96/100` tool-eval |
| **`mistral5-nano-sync-flare`** *(legacy fallback)* | `flashinfer#574` + sync grammar | `44.5 tok/s` (`w=1`) | `~54 GiB/node` | Legacy sync-grammar rollback |

---

## 🎯 Multi-Lane Quality & Lane 6 Production Collision (Recipe v3.2)

<p align="center">
  <img src="assets/eval-scorecard-v32.png" alt="Mistral 5 Nano Recipe v3.1 vs v3.2 eval scorecard (spark-eval-v2 and tool-eval-bench Hard Mode)" width="100%" />
</p>

| Evaluation Suite / Lane | **Recipe v3.2** | Recipe v3.1 DCP | Notes |
| :--- | :---: | :---: | :--- |
| **`tool-eval-bench` Hard Mode (`109` scen.)** | **`96 / 100`** (`210/218`) | `94 / 100` (`205/218`) | Deployability **`88`** (`+2`) · `1.73 s` median · `13/16 @ 100%` · `0` safety warnings |
| **Isolated Multi-Lane Composite (`spark-eval-v2`)** | **`0.9307`** (`0.9194` emp / **`0.9571`** judge) | `0.9281` (`0.9217` / `0.9429`) | `734.86 s` wall · `kl_valid_prompts = 25/25` |
| **Protocol (`tier1_protocol`) & Vision (`tier1_vision`)** | **`1.000`** / **`1.000`** | `1.000` / `1.000` | Native `#558` think-off + 30L Pixtral ViT (`9/9` w/ `#1407`) |
| **Long Context (`lane1_longctx`, 32k–80k)** | **`1.000`** | `0.9933` | Perfect multi-hop tracking & compaction under DCP |
| **Structured JSON & Digest (`lane2_structured`)** | `0.9524` | `0.9732` | Minor extraction miss on 2 items |
| **Multi-Turn (`lane3`) & Ops (`lane5`)** | **`1.000`** / **`1.000`** | `1.000` / `1.000` | Zero hallucinated metrics or unsafe actions |
| **Coding (`lane4_coding`)** | `0.700` | `0.700` | 2 `finish_reason=length` overthinks (same as v3.1; use `#1264` `thinking_token_budget` for caps) |
| **Degeneration Clean Rate** | `0.9565` | `0.9565` | Same 2 `lane4` length closures (`hard_gates_pass=0.0` solely from those) |
| **Lane 6 `C=4` Production Collision** | **`1.000` PASS (`37.49 s` wall)** | `1.000` (`41.67 s`) | JSON max **`6.27 s`** (was `8.87 s`), long max **`37.47 s`** (was `41.43 s`), `0` errors |

Full raw tables (including v3.2a sync vs v3.2b async grammar comparison, v3.1/v3.0 history, `nsys` kernel timings, and `c1_c4_bench`) live in **[`docs/BENCHMARKS.md`](docs/BENCHMARKS.md)**.

---

## 🏗️ Architecture & 128 GiB Memory Budget

<p align="center">
  <img src="assets/sm121-memory-architecture.svg" alt="2x DGX Spark GB10 SM121 128 GiB UMA Memory Budget for Mistral 5 Nano Recipe v3.2" width="100%" />
</p>

### Hardware & Model Compatibility

- **Nodes & Interconnect:** 2× NVIDIA DGX Spark / ASUS Ascent GX10 (GB10 SM121, 128 GiB unified RAM / `273 GB/s` per node = `546 GB/s` aggregate) over dual-rail 200GbE ConnectX-7 RoCEv2 (`12.6 µs` avg one-shot latency = `4.4%` of decode).
- **Model:** Official stock [`mistralai/NemoChonk-Nano-95B-A7B-Preview`](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview) (`95.19B` text / `100.16B` total, `6.7B` active, unmodified MXFP4 512-expert MoE + MXFP8 dense/attn + BF16 30-layer Pixtral ViT, 1M context), exported with `--lm-head-quantization bf12` (`#552`), `--gdp-quantization mxfp8`, `--draft-head-quantization mxfp8`, and depth-7 MTP (`--mtp-draft-tokens 7 --speculative-token-capacity 128`).
- **Memory & Co-Hosting Headroom (Recipe v3.2):** Loaded model footprint is **`34.23 GiB/node`**. Under DCP (`#538`) with `--memory-limit -14G --kv-cache-limit 4194304 --max-concurrency 32`, `4.19M` hot KV tokens (`32,768` pages, `580` shared snapshot slots) take **`13.1 GiB/node`**, leaving **`66–67 GiB/node` `MemAvailable`** — ample headroom to co-host either the legacy voice stack (`~15 GiB`) or a future single-Spark `~40 GiB` voice model!

### What Makes Recipe v3.2 Tick

1. **BF12 `lm_head` + MXFP8 GDP & Draft Head + Depth-7 MTP:** Cuts decode bandwidth on the BF16-dominated GDP and `lm_head` projections (`#552` merged) while moving from depth-3 NVFP4 draft to depth-7 MXFP8 draft (`--speculative-token-capacity 128`), lifting Prose C=1 by **`+26%`**, Code C=1 by **`+12.7%`**, and Count C=4 to **`462.6 tok/s`**.
2. **Async Multi-Rank Grammar Delivery (`NVIDIA/hyperflare-inference#1364` merged):** Enabling `grammar_delivery_enabled() -> True` with `CUDA_DEVICE_MAX_CONNECTIONS=32` jumps strict `json_schema` from **`57.0 tok/s`** (v3.2a sync) to **`103.8–114.8 tok/s`** (`24/24` exact, **`136.0 tok/s`** in `spark-eval-v2`!).
3. **`--packed-prefill` + `--mixed-prefill` + Vision Guard (`#1407`):** Raises cold prefill to **`6,796 / 6,765 tok/s`** and drops 75k mixed ITL p50 to **`20.5–21.2 ms`** while keeping Pixtral Vision **`9/9`** (`solo + concurrent`).
4. **In-Stack PR Wins (`#632`, `#619`, `#629`, `#630`, `#631`, `#628`, `#543`, `#561` + `#1264`):** Coalesced shared+routed MoE all-reduce, column-sharded `tok_embeddings`, rank-local DCP top-k merge, conv rollback + Blackwell PDL, CoreStorage VRAM leak fix, MTP `[K;V]` slice, and `thinking_token_budget` enforcement (`#1264`).
5. **In-RAM Prefix Cache Only (`NVIDIA/hyperflare-inference#740`):** Disk prefix caching stays disabled on GB10; in-RAM 4.19M DCP KV hits restore 32k/64k in **`61 / 62 ms`** with **`0` GPU Xids**.

---

## 🚀 Quick Start

Full build, export, and systemd details live in **[`docs/BUILD.md`](docs/BUILD.md)** (and agent-ready instructions in **[`AGENTS.md`](AGENTS.md)**):

```bash
# 1. Build stack on Rank 0 and sync to Rank 1
git clone https://github.com/nepenth/mistral-5-nano-dgx-spark.git
cd mistral-5-nano-dgx-spark
./scripts/build-stack.sh

# 2. Export Recipe v3.2 TP2 RoCE core (after Rank 1 joins rendezvous on <WORKER_HOST>)
RENDEZVOUS=192.168.100.10:29640 ./scripts/export-core.sh

# 3. Deploy via https://github.com/nepenth/llm-switch (or systemd units under systemd/)
# llm-switch validate mistral5-nano-v32-flare && llm-switch switch mistral5-nano-v32-flare

# 4. Verify think-off, constrained JSON, C1-C4 throughput, and mixed ITL
python3 benchmarks/check_think_off.py --base-url http://127.0.0.1:8000/v1 --model spark-llm
python3 benchmarks/bench_constrained_json.py --base-url http://127.0.0.1:8000 --model spark-llm
python3 benchmarks/c1_c4_bench.py http://127.0.0.1:8000/v1/chat/completions spark-llm
python3 benchmarks/mixed_itl_bench.py --url http://127.0.0.1:8000/v1 --model spark-llm --prefill-words 15000
```

---

## 🤝 Upstream Contributions & PR Ledger

<p align="center">
  <img src="assets/upstream-pr-status.svg" alt="Upstream Contributions and PR Ledger Status for Mistral 5 Nano Recipe v3.2 as of 2026-12-24" width="100%" />
</p>

Verified live GitHub statuses as of **2026-12-24**:

| Upstream PR / Issue | Status | What It Contributes |
| :--- | :---: | :--- |
| [`NVIDIA/hyperflare-inference#1364`](https://github.com/NVIDIA/hyperflare-inference/pull/1364) | 🎉 **Merged** *(2026-12-23)* | Multi-rank TP `Execution.grammar_delivery` (supersedes `#1223`; unlocks `103.8–136.0 tok/s` JSON w/ 1-line recipe toggle) |
| [`NVIDIA/hyperflare-inference#1264`](https://github.com/NVIDIA/hyperflare-inference/pull/1264) | 🎉 **Merged** *(2026-12-19)* | Enforce `thinking_token_budget` when model opens reasoning (verified `rtok=128`, counter `0→1`) |
| [`local-inference-lab/hyperflare-recipes#552`](https://github.com/local-inference-lab/hyperflare-recipes/pull/552) | 🎉 **Merged** *(2026-12-24)* | Opt-in `--lm-head-quantization bf12` |
| [`local-inference-lab/flashinfer#703`](https://github.com/local-inference-lab/flashinfer/pull/703) · [`#714`](https://github.com/local-inference-lab/flashinfer/pull/714) · [`#740`](https://github.com/local-inference-lab/flashinfer/pull/740) | 🎉 **Merged** *(2026-12-24)* | Inline CSF Phase-2, L2 W4A8 direct-pool streaming, SM121 DSA indexer CTA cap |
| [`local-inference-lab/hyperflare-recipes#558`](https://github.com/local-inference-lab/hyperflare-recipes/pull/558) · [`#538`](https://github.com/local-inference-lab/hyperflare-recipes/pull/538) · [`#556`](https://github.com/local-inference-lab/hyperflare-recipes/pull/556) | 🎉 **Merged** *(2026-12-20)* | Native `[THINK][/THINK]` think-off, TP2/TP4 DCP (`-50%` KV), direct selected-attention autotune |
| [`local-inference-lab/flashinfer#616`](https://github.com/local-inference-lab/flashinfer/pull/616) · [`#617`](https://github.com/local-inference-lab/flashinfer/pull/617) · [`hyperflare#1255`](https://github.com/NVIDIA/hyperflare-inference/pull/1255) | 🎉 **Merged** *(2026-12-19/20)* | Sparse paged GQA override, SM121 wide NVFP4/BF16 defaults, multi-host GPU filter |
| [`NVIDIA/hyperflare-inference#1407`](https://github.com/NVIDIA/hyperflare-inference/pull/1407) | ✅ **Open** | Exclude non-text-only prompts from Mixed prefill (verified **`9/9`** Vision w/ `--mixed-prefill`) |
| [`NVIDIA/hyperflare-inference#880`](https://github.com/NVIDIA/hyperflare-inference/pull/880) | ✅ **Open** | Symmetric `thinking`/`enable_thinking` normalization |
| [`local-inference-lab/hyperflare-recipes#632`](https://github.com/local-inference-lab/hyperflare-recipes/pull/632) · [`#619`](https://github.com/local-inference-lab/hyperflare-recipes/pull/619) · [`#629`](https://github.com/local-inference-lab/hyperflare-recipes/pull/629) | ✅ **Open** | Coalesced shared+routed MoE AR, column-sharded `tok_embeddings`, rank-local DCP top-k merge |
| [`local-inference-lab/hyperflare-recipes#630`](https://github.com/local-inference-lab/hyperflare-recipes/pull/630) · [`#631`](https://github.com/local-inference-lab/hyperflare-recipes/pull/631) · [`#628`](https://github.com/local-inference-lab/hyperflare-recipes/pull/628) | ✅ **Open** | Conv rollback fix, bound-graph Blackwell PDL, CoreStorage VRAM leak fix |
| [`local-inference-lab/hyperflare-recipes#543`](https://github.com/local-inference-lab/hyperflare-recipes/pull/543) · [`#561`](https://github.com/local-inference-lab/hyperflare-recipes/pull/561) | ✅ **Open** | MTP `[K;V]` absorb slice & `request_ids` forwarding |
| [`NVIDIA/hyperflare-inference#740`](https://github.com/NVIDIA/hyperflare-inference/issues/740) *(Issue)* | 🔬 **Open (Tracked)** | Concurrent NVMe `--prefix-cache-disk` restore Xids under RoCE; Recipe v3.2 runs in-RAM 4.19M DCP KV cleanly (`0` Xids) |

- **Cluster switching & co-hosted voice coordination:** [`nepenth/llm-switch`](https://github.com/nepenth/llm-switch) with [`profiles/mistral5-nano-flare.conf`](profiles/mistral5-nano-flare.conf).

## License

MIT — see [`LICENSE`](LICENSE).
