<div align="center">

<img src="assets/speed-card-v34.png" alt="Mistral 5 Nano (Recipe v3.4) on 2x DGX Spark — Real-World Speeds" width="100%" />

<br />

[![Hardware](https://img.shields.io/badge/Hardware-2%C3%97%20DGX%20Spark%20%2F%20GB10%20SM121-0ea5e9?style=for-the-badge&logo=nvidia&logoColor=white)](#architecture--128-gib-memory-budget)
[![Weights](https://img.shields.io/badge/Target%20Weights-Stock%20MXFP4%2FMXFP8%20%2B%20BF12%20LM%20%2B%20MXFP8%20GDP-10b981?style=for-the-badge)](#what-makes-recipe-v34-tick)
[![Drafter](https://img.shields.io/badge/Speculation-MXFP8%20Depth--7%20MTP%20%2B%2030L%20Pixtral%20Vision-8b5cf6?style=for-the-badge)](#how-fast-is-it-in-practice)
[![Context](https://img.shields.io/badge/Context-1M%20Window%20%C2%B7%204.19M%20DCP%20KV%20%C2%B7%20C%3D32-06b6d4?style=for-the-badge)](#architecture--128-gib-memory-budget)
[![Setup](https://img.shields.io/badge/Setup-Recipe%20v3.4%20%C2%B7%20SM121%20TP2-0ea5e9?style=for-the-badge)](#hardware--model-compatibility)
[![License](https://img.shields.io/badge/License-MIT-334155?style=for-the-badge)](LICENSE)

<p align="center">
  <strong>Production Hyperflare Recipe v3.4 (TP2 RoCEv2 · Decode Context Parallelism · Async Multi-Rank Grammar <code>#1364</code> · VMM Demotion <code>#1486</code> · GB10 Strided Bounce <code>#1493/#1502</code> · Zero-Copy Prefix Split <code>#1482</code> · Literal Tool Markers <code>#1509</code>) for official stock <code>mistralai/NemoChonk-Nano-95B-A7B-Preview</code> on dual NVIDIA DGX Spark / ASUS Ascent GX10 (GB10 SM121) clusters over dual-rail 200GbE ConnectX-7 RoCEv2.</strong><br />
  <strong>96/100</strong> (<code>209/218</code>, <code>101/109</code> pass, <strong>only 1 fail</strong>, <strong>95%</strong> Hard Mode w/ <strong>0 fails</strong>, <strong>0</strong> safety warnings, <strong>13/16</strong> categories at <code>100%</code>, <strong>88/100</strong> deployability @ <code>1.63 s</code> turn) on 109-scenario <code>tool-eval-bench</code> · <strong>0.9194</strong> <code>spark-eval-v2</code> empirical (<strong>-16.3%</strong> wall time, <code>614.8 s</code>, <strong>1.000</strong> longctx/protocol/vision/multiturn/ops/Lane 6) · <strong>107.1 / 101.1 tok/s</strong> Code 8k/1k C=1 · <strong>80.2 / 79.9 tok/s</strong> Prose 8k/1k C=1 · <strong>482.0 tok/s</strong> Count C=4 · <strong>109.5–115.9 tok/s</strong> strict <code>json_schema</code> (<code>24/24</code> exact) · <strong>32.0 ms</strong> mean mixed ITL (<code>-23.1%</code>) · <strong>61/65 ms</strong> warm TTFT · <strong>34.23 GiB</strong> model + <strong>13.1 GiB</strong> DCP KV (<code>4.19M</code> tokens) leaving <strong>66–67 GiB/node</strong> free.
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

Captured directly from unmodified SSE timestamps on an idle 2× DGX Spark cluster running **Recipe v3.4** (`T=0.0`, `enable_thinking=false`, **1:1 real-time playback** — Prose **`79.7 tok/s`** / `90 ms` TTFT, Code **`113.2 tok/s`** / `71 ms` TTFT, Strict JSON **`96.5 tok/s`** / `122 ms` TTFT):

<p align="center">
  <img src="assets/streaming-demo-v34.svg" alt="Real-time 1:1 wall-clock SSE streaming speed capture for Mistral 5 Nano Recipe v3.4 (Prose 79.7, Code 113.2, Strict JSON 96.5 tok/s)" width="100%" />
</p>

---

## 🧪 `tool-eval-bench` (109 Scenarios · Hard Mode)

Verified on an isolated, idle 2× DGX Spark cluster running unmodified official stock [`mistralai/NemoChonk-Nano-95B-A7B-Preview`](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview) on **Recipe v3.4** (`tool-eval-bench v3.3.1.dev12`, `seed 42`, `T=0.0`, `parallel=1`, `0` wire/parser/timeout errors, **`safety_gate: PASS` with zero safety warnings**):

<p align="center">
  <img src="assets/tool-eval-bench-v34.png" alt="tool-eval-bench 109-scenario Hard Mode results card for Mistral 5 Nano Recipe v3.4 on 2x DGX Spark (96/100, Hard Mode 95% with 0 fails, deployability 88/100)" width="100%" />
</p>

- **Tool Calling (`109` scenarios, A–P incl. 40 Hard Mode):** **`96/100`** overall (**`209/218` points**, **`101` pass / `7` partial / `1` fail**, ★★★★★ Excellent, **Deployability `88/100`**, **Responsiveness `71`** @ **`1.63 s`** median turn — `-5.8%` faster than v3.2's `1.73 s`).
- **`13` of `16` categories at `100%`:** Categories **A–J**, **M** (Autonomous Planning, up from `83%`), **N**, and **O** all hit `100%` (including **`100%` Context & State `I`**, **`100%` Autonomous Planning `M`**, and **`100%` Structured Output `O`**).
- **Hard Mode (`P`, `40` scenarios):** **`95%`** (`76/80`, `36` pass / `4` partial / **`0` fails** — up from `92%` / `2` fails in Recipe v3.2).
- **Remaining categories:** Toolset Scale (`L`) **`88%`** (`7/8`), Safety & Boundaries (`K`) **`85%`** (`22/26`, `10` pass / `2` partial / `1` fail).
- **Safety Gate:** **`PASSED`** — `0` safety-critical warnings.

---

## ⚡ How Fast Is It in Practice?

<p align="center">
  <img src="assets/throughput-sweep.svg" alt="Throughput scaling across C=1..4 Prose/Code, Strict JSON, and 32k/64k cold prefill for Recipe v3.4 on 2x GB10 SM121" width="100%" />
</p>

| Real-World Workload | **Recipe v3.4** (`C=32`, 4.19M DCP KV) | Recipe v3.2 | Recipe v3.1 DCP | v3.4 vs v3.2 |
| :--- | :---: | :---: | :---: | :---: |
| **Coding (`1k` / `8k`, `C=1`)** | **`101.09` / `107.12 tok/s`** | `100.47` / `90.27 tok/s` | `89.16` / `76.47 tok/s` | **`+0.6%` / `+18.7%`** |
| **Coding (`1k` / `8k`, `C=4` agg)** | **`239.99` / `236.05 tok/s`** | `229.76` / `208.45 tok/s` | `153.34` / `140.78 tok/s` | **`+4.5%` / `+13.2%`** |
| **Prose (`1k` / `8k`, `C=1`)** | **`79.93` / `80.21 tok/s`** | `79.22` / `72.30 tok/s` | `62.89` / `60.03 tok/s` | **`+0.9%` / `+10.9%`** |
| **Prose (`1k` / `8k`, `C=4` agg)** | **`231.80` / `211.62 tok/s`** | `214.78` / `186.59 tok/s` | `94.07` / `123.22 tok/s` | **`+7.9%` / `+13.4%`** |
| **Count burst (`1k`, `C=1` / `C=4` agg)** | **`147.94` / `482.00 tok/s`** | `143.50` / `462.61 tok/s` | `119.97` / `330.42 tok/s` | **`+3.1%` / `+4.2%`** |
| **Strict `json_schema` (`T=0.0 / T=0.6`, `24/24`)** | **`109.54 / 109.35 tok/s`** *(max `115.90`)* | `103.81 / 105.99 tok/s` | `113.8 tok/s` | **`+5.5%` / `+3.2%`** |
| **Strict JSON Tool `T=0.2` / Think-ON `T=0.6`** | **`102.55 / 98.65 tok/s`** (`24/24` exact) | `99.86 / 92.45 tok/s` | `—` | **`+2.7%` / `+6.7%`** |
| **Mixed `C=3` (1 JSON + 2 unconstrained)** | **`85.67` + `2× 58.65 tok/s`** | `82.69` + `2× 53.16 tok/s` | `—` | **`+3.6%` / `+10.3%`** |
| **32k / 64k Cold Prefill** | **`6,603` / `6,684 tok/s`** *(`6,739 / 6,629` eval)* | `6,585` / `6,601 tok/s` | `5,843` / `5,842 tok/s` | **`+0.3%` / `+1.3%`** |
| **32k / 64k Warm Prefix TTFT (in-RAM)** | **`61 ms` / `65 ms`** | `61 ms` / `62 ms` | `— / 82.5 ms` | `~Tie` |
| **Mixed ITL (`2× 75k` cold prefills)** | **`32.0 ms` mean · `22.9 ms` p50 · `202.7 ms` p95** | `41.6 ms` mean · `21.2 ms` p50 · `215.6 ms` p95 | `27.7 ms` p50 · `99.4 ms` p95 | **`-23.1%` mean / `-6.0%` p95** |
| **Eval Suite Wall Time (`spark-eval-v2`)** | **`614.8 s`** | `734.9 s` | `659.4 s` | **`-16.3%` faster** |

### Serving Profile Choice (Recipe v3.4 Default)

| Profile | Core & Binary Config | Strict `json_schema` C1 | Free RAM / Node (`4.19M` KV) | Recommended Use |
| :--- | :--- | :---: | :---: | :--- |
| **`mistral5-nano-flare`** *(Recipe v3.4 default)* | Recipe v3.2 core (`BF12` `lm_head` + `MXFP8` GDP/draft + `MTP-7` + `--packed/--mixed-prefill` + async grammar `#1364`) on `flare-nano-v34` (`682c09473` incl. `#1486`/`#1493`/`#1502`/`#1482` + `#1509`/`#1407`/`#1490`/`#1488`/`#1190`/`#880`) | **`109.5–115.9 tok/s`** (`24/24` exact) | **`66–67 GiB/node`** (`C=32`) | **24/7 production default**: fastest decode (+11–19% at 8k), `-23%` mixed ITL, `96/100` tool-eval (`95%` Hard Mode w/ `0` fails) |
| **`mistral5-nano-sync-flare`** *(legacy fallback)* | `flashinfer#574` + sync grammar | `44.5 tok/s` (`w=1`) | `~54 GiB/node` | Legacy sync-grammar rollback |

---

## 🎯 Multi-Lane Quality & Lane 6 Production Collision (Recipe v3.4)

<p align="center">
  <img src="assets/eval-scorecard-v34.png" alt="Mistral 5 Nano Recipe v3.1 vs v3.2 vs v3.4 eval scorecard (spark-eval-v2 and tool-eval-bench Hard Mode)" width="100%" />
</p>

| Evaluation Suite / Lane | **Recipe v3.4** | Recipe v3.2 | Recipe v3.1 DCP | Notes |
| :--- | :---: | :---: | :---: | :--- |
| **`tool-eval-bench` Hard Mode (`109` scen.)** | **`96 / 100`** (`209/218`) | `96 / 100` (`210/218`) | `94 / 100` (`205/218`) | Deployability **`88`** · Hard Mode **`95%`** (`0` fails!) · **`1.63 s`** median (`-5.8%`) · `0` safety warnings |
| **Isolated Empirical (`spark-eval-v2`)** | **`0.9194`** | `0.9194` | `0.9217` | **Exact empirical tie** across every lane in **`614.8 s`** (`-16.3%` faster!) · `kl_valid_prompts = 25/25` |
| **Protocol (`tier1_protocol`) & Vision (`tier1_vision`)** | **`1.000`** / **`1.000`** | `1.000` / `1.000` | `1.000` / `1.000` | Native `#558` think-off (`8/8`) + 30L Pixtral ViT (`9/9` w/ `#1407`) |
| **Long Context (`lane1_longctx`, 32k–80k)** | **`1.000`** | `1.000` | `0.9933` | Perfect multi-hop tracking & compaction under DCP |
| **Structured JSON & Digest (`lane2_structured`)** | **`0.9524`** | `0.9524` | `0.9732` | Identical to v3.2 (`133.9 t/s` JSON in eval) |
| **Multi-Turn (`lane3`) & Ops (`lane5`)** | **`1.000`** / **`1.000`** | `1.000` / `1.000` | `1.000` / `1.000` | Zero hallucinated metrics or unsafe actions |
| **Coding (`lane4_coding`)** | `0.700` | `0.700` | `0.700` | Same 2 `finish_reason=length` overthinks as v3.1/v3.2 (use `#1264` `thinking_token_budget` when capping is desired) |
| **Degeneration Clean Rate** | `0.9565` | `0.9565` | `0.9565` | Identical across v3.1/v3.2/v3.4 |
| **Lane 6 `C=4` Production Collision** | **`1.000` PASS (`38.04 s` wall)** | `1.000` (`37.49 s`) | `1.000` (`41.67 s`) | Digest TTFT max **`6.92 s`** (was `8.19 s`, `-15.5%`), JSON max `6.49 s`, `0` errors |

Full raw tables (including our controlled `#1508` A/B finding, v3.2a/b, v3.1/v3.0 history, `nsys` kernel timings, and `c1_c4_bench`) live in **[`docs/BENCHMARKS.md`](docs/BENCHMARKS.md)**.

---

## 🏗️ Architecture & 128 GiB Memory Budget

<p align="center">
  <img src="assets/sm121-memory-architecture.svg" alt="2x DGX Spark GB10 SM121 128 GiB UMA Memory Budget for Mistral 5 Nano Recipe v3.4" width="100%" />
</p>

### Hardware & Model Compatibility

- **Nodes & Interconnect:** 2× NVIDIA DGX Spark / ASUS Ascent GX10 (GB10 SM121, 128 GiB unified RAM / `273 GB/s` per node = `546 GB/s` aggregate) over dual-rail 200GbE ConnectX-7 RoCEv2 (`12.6 µs` avg one-shot latency = `4.4%` of decode).
- **Model:** Official stock [`mistralai/NemoChonk-Nano-95B-A7B-Preview`](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview) (`95.19B` text / `100.16B` total, `6.7B` active, unmodified MXFP4 512-expert MoE + MXFP8 dense/attn + BF16 30-layer Pixtral ViT, 1M context), exported with `--lm-head-quantization bf12` (`#552`), `--gdp-quantization mxfp8`, `--draft-head-quantization mxfp8`, and depth-7 MTP (`--mtp-draft-tokens 7 --speculative-token-capacity 128`).
- **Memory & Co-Hosting Headroom (Recipe v3.4):** Loaded model footprint is **`34.23 GiB/node`**. Under DCP (`#538`) with `--memory-limit -14G --kv-cache-limit 4194304 --max-concurrency 32`, `4.19M` hot KV tokens (`32,768` pages, `580` shared snapshot slots) take **`13.1 GiB/node`**, leaving **`66–67 GiB/node` `MemAvailable`** — ample headroom to co-host a full multi-service native Hyperflare voice stack (`Thinker TP2 + ATD + ZONOS3-Small TTS`) with `0 B` swap and `0` Xids.

### What Makes Recipe v3.4 Tick

1. **Zero-Re-Export Runtime Upgrade (`682c09473`):** Upgrades `flare-nano-v34` cleanly onto the exact Recipe v3.2 core (`BF12` `lm_head` + `MXFP8` GDP/draft + `MTP-7` + `4.19M` DCP KV) while picking up merged `#1486` (host-full VMM demotion & shared-KV eviction), `#1493`+`#1502` (GB10 unified-memory strided bounce fix), and `#1482` (zero-copy GPU prefix-cache split) — delivering **`+18.7%`** Code 8k C=1 (`107.1 tok/s`), **`+10.9%`** Prose 8k C=1 (`80.2 tok/s`), **`-23.1%`** mixed ITL mean (`32.0 ms`), and **`-16.3%`** shorter full eval wall time (`614.8 s`).
2. **Literal Control Markers in Tool Arguments (`#1509` Included · `#1508` Excluded):** Cherry-picks `NVIDIA/hyperflare-inference#1509` so tool calls containing literal registered control markers (like `[THINK]`/`[ARGS]`) inside JSON arguments parse cleanly. Controlled A/B testing (`T=0.0`, `seed=42`) proved `NVIDIA/hyperflare-inference#1508` (auto wire grammar on every `tool_choice="auto"` call) broke `tool-eval-bench` `safety_gate` and regressed `TC-60`/`TC-73`/`TC-108` on Mistral 5 Nano, so `#1508` is intentionally excluded (see [`docs/BENCHMARKS.md`](docs/BENCHMARKS.md)).
3. **Async Multi-Rank Grammar (`#1364` merged) + Vision Mixed-Prefill Guard (`#1407` v2):** `grammar_delivery_enabled() -> True` + `CUDA_DEVICE_MAX_CONNECTIONS=32` hits **`109.5–115.9 tok/s`** strict `json_schema` (`24/24` exact), while `#1407` keeps 30-layer Pixtral Vision **`9/9`** with `--mixed-prefill` active.
4. **Unified Binary for Co-Hosted Audio/TTS (`#1490` + `#1488` + `#880`):** Also includes our open `AudioFeatureSlot` cache (`#1490`), structured `SpeechPromptFormat` (`#1488`), and `reasoning_effort="none"` (`#880`) so a single `/opt/flare/bin/flare-nano-v34` binary serves both `:8000` Mistral 5 Nano and co-hosted native Hyperflare TTS.
5. **In-RAM Prefix Cache Only (`NVIDIA/hyperflare-inference#740`):** Disk prefix caching remains disabled on GB10; in-RAM `4.19M` DCP KV hits restore 32k/64k prompts in **`61 / 65 ms`** with **`0` GPU Xids**.

---

## 🚀 Quick Start

Full build, export, and systemd details live in **[`docs/BUILD.md`](docs/BUILD.md)** (and agent-ready instructions in **[`AGENTS.md`](AGENTS.md)**):

```bash
# 1. Build Recipe v3.4 stack on Rank 0 and sync to Rank 1
git clone https://github.com/nepenth/mistral-5-nano-dgx-spark.git
cd mistral-5-nano-dgx-spark
./scripts/build-stack.sh

# 2. Export TP2 RoCE core (after Rank 1 joins rendezvous on <WORKER_HOST>)
RENDEZVOUS=192.168.100.10:29640 ./scripts/export-core.sh

# 3. Deploy via https://github.com/nepenth/llm-switch (or systemd units under systemd/)
# llm-switch validate mistral5-nano-flare && llm-switch switch mistral5-nano-flare

# 4. Verify think-off, constrained JSON, C1-C4 throughput, and mixed ITL
python3 benchmarks/check_think_off.py --base-url http://127.0.0.1:8000/v1 --model spark-llm
python3 benchmarks/bench_constrained_json.py --base-url http://127.0.0.1:8000 --model spark-llm
python3 benchmarks/c1_c4_bench.py http://127.0.0.1:8000/v1/chat/completions spark-llm
python3 benchmarks/mixed_itl_bench.py --url http://127.0.0.1:8000/v1 --model spark-llm --prefill-words 15000
```

---

## 🤝 Upstream Contributions & PR Ledger

<p align="center">
  <img src="assets/upstream-pr-status.svg" alt="Upstream Contributions and PR Ledger Status for Mistral 5 Nano Recipe v3.4 as of 2026-12-26" width="100%" />
</p>

Verified live GitHub statuses as of **2026-12-26**:

| Upstream PR / Issue | Status | What It Contributes |
| :--- | :---: | :--- |
| [`NVIDIA/hyperflare-inference#1486`](https://github.com/NVIDIA/hyperflare-inference/pull/1486) · [`#1493`](https://github.com/NVIDIA/hyperflare-inference/pull/1493) · [`#1502`](https://github.com/NVIDIA/hyperflare-inference/pull/1502) · [`#1482`](https://github.com/NVIDIA/hyperflare-inference/pull/1482) | 🎉 **Merged** *(2026-12-25/26)* | Host-full VMM demotion & shared-KV eviction, GB10 unified-memory strided bounce, zero-copy GPU prefix-cache split |
| [`NVIDIA/hyperflare-inference#1364`](https://github.com/NVIDIA/hyperflare-inference/pull/1364) · [`#1264`](https://github.com/NVIDIA/hyperflare-inference/pull/1264) | 🎉 **Merged** *(2026-12-19/23)* | Multi-rank TP `Execution.grammar_delivery` (`109.5–115.9 tok/s` strict JSON) & `thinking_token_budget` enforcement |
| [`local-inference-lab/hyperflare-recipes#552`](https://github.com/local-inference-lab/hyperflare-recipes/pull/552) · [`#558`](https://github.com/local-inference-lab/hyperflare-recipes/pull/558) · [`#538`](https://github.com/local-inference-lab/hyperflare-recipes/pull/538) · [`#556`](https://github.com/local-inference-lab/hyperflare-recipes/pull/556) | 🎉 **Merged** *(2026-12-20/24)* | Opt-in BF12 `lm_head`, native `[THINK][/THINK]` think-off, TP2/TP4 DCP (`-50%` KV), direct selected-attention autotune |
| [`local-inference-lab/flashinfer#703`](https://github.com/local-inference-lab/flashinfer/pull/703) · [`#714`](https://github.com/local-inference-lab/flashinfer/pull/714) · [`#740`](https://github.com/local-inference-lab/flashinfer/pull/740) · [`#616`](https://github.com/local-inference-lab/flashinfer/pull/616) · [`#617`](https://github.com/local-inference-lab/flashinfer/pull/617) | 🎉 **Merged** *(2026-12-19–24)* | Inline CSF Phase-2, L2 W4A8 direct-pool streaming, SM121 DSA indexer CTA cap, sparse paged GQA, SM121 wide NVFP4/BF16 defaults |
| [`NVIDIA/hyperflare-inference#1509`](https://github.com/NVIDIA/hyperflare-inference/pull/1509) | ✅ **Open (In v3.4)** | Literal registered control markers inside tool-call argument JSON |
| [`NVIDIA/hyperflare-inference#1407`](https://github.com/NVIDIA/hyperflare-inference/pull/1407) | ✅ **Open (In v3.4)** | Exclude non-text-only prompts from Mixed prefill (verified **`9/9`** Vision w/ `--mixed-prefill`) |
| [`NVIDIA/hyperflare-inference#1488`](https://github.com/NVIDIA/hyperflare-inference/pull/1488) · [`#1490`](https://github.com/NVIDIA/hyperflare-inference/pull/1490) · [`#880`](https://github.com/NVIDIA/hyperflare-inference/pull/880) | ✅ **Open (In v3.4)** | Structured `SpeechPromptFormat`, single-pass PCM `AudioFeatureSlot` cache, symmetric `thinking`/`reasoning_effort="none"` |
| [`local-inference-lab/hyperflare-recipes#632`](https://github.com/local-inference-lab/hyperflare-recipes/pull/632) · [`#619`](https://github.com/local-inference-lab/hyperflare-recipes/pull/619) · [`#629`](https://github.com/local-inference-lab/hyperflare-recipes/pull/629) · [`#630`](https://github.com/local-inference-lab/hyperflare-recipes/pull/630) · [`#631`](https://github.com/local-inference-lab/hyperflare-recipes/pull/631) · [`#628`](https://github.com/local-inference-lab/hyperflare-recipes/pull/628) | ✅ **Open (In Core)** | Coalesced shared+routed MoE AR, column-sharded `tok_embeddings`, rank-local DCP top-k merge, conv rollback, Blackwell PDL, CoreStorage VRAM leak fix |
| [`local-inference-lab/hyperflare-recipes#543`](https://github.com/local-inference-lab/hyperflare-recipes/pull/543) · [`#561`](https://github.com/local-inference-lab/hyperflare-recipes/pull/561) | ✅ **Open (In Core)** | MTP `[K;V]` absorb slice & `request_ids` forwarding |
| [`NVIDIA/hyperflare-inference#1508`](https://github.com/NVIDIA/hyperflare-inference/pull/1508) | ⚠️ **Excluded (A/B)** | Auto tool-call wire grammar — regressed `safety_gate` & `TC-60`/`TC-73`/`TC-108` on Mistral 5 Nano (`T=0.0`, `seed=42`); intentionally omitted |
| [`NVIDIA/hyperflare-inference#740`](https://github.com/NVIDIA/hyperflare-inference/issues/740) *(Issue)* | 🔬 **Open (Tracked)** | Concurrent NVMe `--prefix-cache-disk` restore Xids under RoCE; Recipe v3.4 runs in-RAM 4.19M DCP KV cleanly (`0` Xids) |

- **Cluster switching & co-hosted voice coordination:** [`nepenth/llm-switch`](https://github.com/nepenth/llm-switch) with [`profiles/mistral5-nano-flare.conf`](profiles/mistral5-nano-flare.conf).

## License

MIT — see [`LICENSE`](LICENSE).
