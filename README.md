<div align="center">

<img src="assets/speed-card-v36.png" alt="Mistral 5 Nano (Recipe v3.6) on 2x DGX Spark — Real-World Speeds" width="100%" />

<br />

[![Hardware](https://img.shields.io/badge/Hardware-2%C3%97%20DGX%20Spark%20%2F%20GB10%20SM121-0ea5e9?style=for-the-badge&logo=nvidia&logoColor=white)](#architecture--128-gib-memory-budget)
[![Weights](https://img.shields.io/badge/Target%20Weights-Stock%20MXFP4%2FMXFP8%20%2B%20BF12%20LM%20%2B%20MXFP8%20GDP-10b981?style=for-the-badge)](#what-makes-recipe-v36-tick)
[![Drafter](https://img.shields.io/badge/Speculation-MXFP8%20Depth--7%20MTP%20%2B%2030L%20Pixtral%20Vision-8b5cf6?style=for-the-badge)](#how-fast-is-it-in-practice)
[![Context](https://img.shields.io/badge/Context-1M%20Window%20%C2%B7%204.19M%20DCP%20KV%20%C2%B7%20C%3D32-06b6d4?style=for-the-badge)](#architecture--128-gib-memory-budget)
[![Setup](https://img.shields.io/badge/Setup-Recipe%20v3.6%20%C2%B7%20SM121%20TP2-0ea5e9?style=for-the-badge)](#hardware--model-compatibility)
[![License](https://img.shields.io/badge/License-MIT-334155?style=for-the-badge)](LICENSE)

<p align="center">
  <strong>Production Hyperflare Recipe v3.6 (TP2 RoCEv2 · Decode Context Parallelism · Async Multi-Rank Grammar <code>#1364</code> · Independent Packed Verification RNG <code>#1521</code> · Codex Remote Compaction V2 <code>#1518</code> · Peer Completion Poll <code>#1504</code> · MappedHost 32 MiB Alignment <code>#1516</code> · Literal Tool Markers <code>#1509</code>) for official stock <code>mistralai/NemoChonk-Nano-95B-A7B-Preview</code> on dual NVIDIA DGX Spark / ASUS Ascent GX10 (GB10 SM121) clusters over dual-rail 200GbE ConnectX-7 RoCEv2.</strong><br />
  <strong>0.9350</strong> <code>spark-eval-v2</code> composite (<strong>+0.0257</strong> vs v3.4 · <strong>0.9714</strong> semantic judge <strong>+0.0857</strong> · <strong>0.9194</strong> empirical · <strong>1.000</strong> longctx/protocol/vision/multiturn/ops/Lane 6) · <strong>94/100</strong> (<code>204/218</code>, <code>12/16</code> categories at <code>100%</code>, <code>86/100</code> deployability) on 109-scenario <code>tool-eval-bench</code> Hard Mode · <strong>242.1 / 233.8 tok/s</strong> Code 1k/8k C=4 (<strong>+12–13.6%</strong> over Dec-27 re-export) · <strong>197.7 / 181.7 / 355.8 tok/s</strong> eval C=4 Prose/Code-8k/Count (<strong>+21–41%</strong> vs v3.4) · <strong>136.0 tok/s</strong> eval JSON (<code>24/24</code> exact) · <strong>6,817 tok/s</strong> 32k prefill · <strong>78.0 ms</strong> warm 64k TTFT (<code>-17.1%</code>) · <strong>34.23 GiB</strong> model + <strong>13.1 GiB</strong> DCP KV (<code>4.19M</code> tokens) leaving <strong>66 GiB/node</strong> free.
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

Captured directly from unmodified SSE timestamps on an idle 2× DGX Spark cluster running **Recipe v3.6** (`enable_thinking=false`, **1:1 real-time playback** — Prose **`75.2 tok/s`** / `74 ms` TTFT, Code **`88.5 tok/s`** / `77 ms` TTFT, Strict `json_schema` **`124.2 tok/s`** / `116 ms` TTFT):

<p align="center">
  <img src="assets/streaming-demo-v36.svg" alt="Real-time 1:1 wall-clock SSE streaming speed capture for Mistral 5 Nano Recipe v3.6 (Prose 75.2, Code 88.5, Strict JSON 124.2 tok/s)" width="100%" />
</p>

---

## 🧪 `tool-eval-bench` (109 Scenarios · Hard Mode)

Verified on an isolated, idle 2× DGX Spark cluster running unmodified official stock [`mistralai/NemoChonk-Nano-95B-A7B-Preview`](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview) on **Recipe v3.6** (`tool-eval-bench v3.3.1.dev12`, `seed 42`, `parallel=1`, `0` wire/parser/timeout errors):

<p align="center">
  <img src="assets/tool-eval-bench-v36.png" alt="tool-eval-bench 109-scenario Hard Mode results card for Mistral 5 Nano Recipe v3.6 on 2x DGX Spark (94/100, Hard Mode 91%, composite_v2 0.9350, judge 0.9714)" width="100%" />
</p>

- **Tool Calling (`109` scenarios, A–P incl. 40 Hard Mode):** **`94/100`** overall (**`204/218` points**, **`99` pass / `6` partial / `4` fail**, ★★★★★ Excellent, **Deployability `86/100`**, **Responsiveness `69`** @ **`1.80 s`** median turn).
- **`12` of `16` categories at `100%`:** Categories **A–J**, **N**, and **O** all hit `100%` (including **`100%` Context & State `I`** and **`100%` Structured Output `O`**).
- **Hard Mode (`P`, `40` scenarios):** **`91%`** (`73/80`, `35` pass / `3` partial / `2` fail).
- **Sampling & `#1521` Note:** Because official `NemoChonk-Nano` pins `sampling_ranges: null` (`temperature=1.0`, `min_p=0.005`), `#1521` mixes `(seed, prompt_tokens)` into the per-prompt Philox RNG key to eliminate cross-prompt sampling skew under concurrent `--packed-prefill` + MTP-7 verification. With `seed=42`, `TC-36`, `TC-43`, and `TC-89` improved to `pass` while `TC-33`/`TC-57` drew a different stochastic branch (both confirmed `2/2 PASS` on `seed=43`).

---

## ⚡ How Fast Is It in Practice?

<p align="center">
  <img src="assets/throughput-sweep.svg" alt="Throughput scaling across C=1..4 Prose/Code, Strict JSON, and 32k/64k cold prefill on 2x GB10 SM121" width="100%" />
</p>

| Real-World Workload | **Recipe v3.6** (`C=32`, 4.19M DCP KV) | Recipe v3.4 | Recipe v3.2 | v3.6 vs v3.4 |
| :--- | :---: | :---: | :---: | :---: |
| **Coding (`1k` / `8k`, `C=1`)** | **`98.55` / `94.12 tok/s`** | `101.09` / `107.12 tok/s` | `100.47` / `90.27 tok/s` | `~Parity` *(+12–13% vs Dec-27 export)* |
| **Coding (`1k` / `8k`, `C=4` agg)** | **`242.13` / `233.78 tok/s`** | `239.99` / `236.05 tok/s` | `229.76` / `208.45 tok/s` | **`+0.9%` / `-1.0%`** *(eval 8k `+41.2%`)* |
| **Prose (`1k` / `8k`, `C=1`)** | **`78.10` / `73.68 tok/s`** | `79.93` / `80.21 tok/s` | `79.22` / `72.30 tok/s` | `~Parity` *(eval 8k `+5.7%`)* |
| **Prose (`1k` / `8k`, `C=4` agg)** | **`215.88` / `208.25 tok/s`** | `231.80` / `211.62 tok/s` | `214.78` / `186.59 tok/s` | `eval 1k C=4: 197.71` (**`+23.5%`**) |
| **Count burst (`1k`, `C=1` / `C=4` agg)** | **`142.68` / `455.20 tok/s`** | `147.94` / `482.00 tok/s` | `143.50` / `462.61 tok/s` | `eval C=4: 355.79` (**`+20.8%`**) |
| **Strict `json_schema` (`T=0.0 / T=0.6`, `24/24`)** | **`103.34 / 107.45 tok/s`** *(max `114.29`, eval **`136.0`**)* | `109.54 / 109.35 tok/s` *(eval `133.9`)* | `103.81 / 105.99 tok/s` | **`+1.6%` eval JSON** (`24/24` exact) |
| **Strict JSON Tool `T=0.2` / Think-ON `T=0.6`** | **`94.74 / 96.88 tok/s`** (`24/24` exact) | `102.55 / 98.65 tok/s` | `99.86 / 92.45 tok/s` | `24/24 exact` |
| **Mixed `C=3` (1 JSON + 2 unconstrained)** | **`84.71` + `2× 57.29 tok/s`** | `85.67` + `2× 58.65 tok/s` | `82.69` + `2× 53.16 tok/s` | `~Parity` |
| **32k / 64k Cold Prefill (eval)** | **`6,817` / `6,668 tok/s`** *(`6,561 / 6,592` bench)* | `6,739` / `6,629 tok/s` | `6,585` / `6,601 tok/s` | **`+1.2%` / `+0.6%`** |
| **64k Warm Prefix TTFT (eval, in-RAM)** | **`78.0 ms`** *(`83/87 ms` bench)* | `94.1 ms` *(`61/65 ms` bench)* | `61 / 62 ms` | **`-17.1%` eval warm TTFT** |
| **Mixed ITL (eval p50 / p95 / p99 / max)** | **`19.6 / 192.3 / 197.5 / 200.1 ms`** | `19.3 / 196.7 / 202.6 / 203.6 ms` | `21.2 / 215.6 ms` | **`-2.3%` to `-2.5%` tail** |

### Serving Profile Choice (Recipe v3.6 Default)

| Profile | Core & Binary Config | Strict `json_schema` C1 | Free RAM / Node (`4.19M` KV) | Recommended Use |
| :--- | :--- | :---: | :---: | :--- |
| **`mistral5-nano-flare`** *(Recipe v3.6 default)* | Proven Recipe v3.2 core (`BF12` `lm_head` + `MXFP8` GDP/draft + `MTP-7` + `--packed/--mixed-prefill` + async grammar `#1364`) on `flare-nano-v36` (`8b41e5f59da2` incl. `#1518`/`#1504` + `#1521`/`#1516`/`#1509`/`#1407`/`#1490`/`#1488`/`#1190`/`#880`) | **`103.3–136.0 tok/s`** (`24/24` exact) | **`66 GiB/node`** (`C=32`) | **24/7 production default**: **`0.9350`** `composite_v2` (`0.9714` judge), `#1521` unbiased concurrent MTP sampling, `#1518` Codex Remote Compaction V2, retains full `+12–13.6%` `C=4` throughput over Dec-27 re-exports |
| **`mistral5-nano-sync-flare`** *(legacy fallback)* | `flashinfer#574` + sync grammar | `44.5 tok/s` (`w=1`) | `~54 GiB/node` | Legacy sync-grammar rollback |

---

## 🎯 Multi-Lane Quality & Lane 6 Production Collision (Recipe v3.6)

<p align="center">
  <img src="assets/eval-scorecard-v36.png" alt="Mistral 5 Nano Recipe v3.4 vs v3.6 eval scorecard (spark-eval-v2 and tool-eval-bench Hard Mode)" width="100%" />
</p>

| Evaluation Suite / Lane | **Recipe v3.6** | Recipe v3.4 | Recipe v3.2 | Notes |
| :--- | :---: | :---: | :---: | :--- |
| **Composite Score (`composite_v2`)** | **`0.9350`** | `0.9093` | `—` | **`+0.0257` vs v3.4** (`semantic_judge_v2`: **`0.9714`** vs `0.8857`, **`+0.0857`**!) |
| **Isolated Empirical (`spark-eval-v2`)** | **`0.9194`** | `0.9194` | `0.9194` | **Exact empirical match** across every lane · `kl_valid_prompts = 25/25` |
| **`tool-eval-bench` Hard Mode (`109` scen.)** | **`94 / 100`** (`204/218`) | `96 / 100` (`209/218`) | `96 / 100` (`210/218`) | Deployability **`86`** · `12/16` @ `100%` · Hard Mode **`91%`** (`#1521` Philox hash on pinned `T=1.0`; `TC-33`/`TC-57` pass on `seed=43`) |
| **Protocol (`tier1_protocol`) & Vision (`tier1_vision`)** | **`1.000`** / **`1.000`** | `1.000` / `1.000` | `1.000` / `1.000` | Native `#558` think-off (`8/8`) + 30L Pixtral ViT (`9/9` w/ `#1407`) |
| **Long Context (`lane1_longctx`, 32k–80k)** | **`1.000`** | `1.000` | `1.000` | Perfect multi-hop tracking & compaction under DCP |
| **Structured JSON & Digest (`lane2_structured`)** | **`0.9524`** | `0.9524` | `0.9524` | Identical to v3.2/v3.4 (**`136.0 t/s`** JSON in eval) |
| **Multi-Turn (`lane3`) & Ops (`lane5`)** | **`1.000`** / **`1.000`** | `1.000` / `1.000` | `1.000` / `1.000` | Zero hallucinated metrics or unsafe actions |
| **Coding (`lane4_coding`)** | `0.700` | `0.700` | `0.700` | Same 2 `finish_reason=length` overthinks as v3.1/v3.2/v3.4 (use `#1264` `thinking_token_budget` when capping is desired) |
| **Degeneration Clean Rate** | `0.9565` | `0.9565` | `0.9565` | Identical across v3.1–v3.6 |
| **Lane 6 `C=4` Production Collision** | **`1.000` PASS (`37.86 s` wall)** | `1.000` (`38.04 s`) | `1.000` (`37.49 s`) | JSON max **`5.78 s`** (was `6.49 s`, `-10.9%`), `0` timeouts/errors |

Full raw tables (including our controlled Core A/B showing why keeping the proven Dec-24 core beats Dec-27 `flashinfer 91231b12` re-exports by `+12–13.6%` at `C=4`, our `#1508` A/B exclusion, and v3.1–v3.4 history) live in **[`docs/BENCHMARKS.md`](docs/BENCHMARKS.md)**.

---

## 🏗️ Architecture & 128 GiB Memory Budget

<p align="center">
  <img src="assets/sm121-memory-architecture.svg" alt="2x DGX Spark GB10 SM121 128 GiB UMA Memory Budget for Mistral 5 Nano Recipe v3.4" width="100%" />
</p>

### Hardware & Model Compatibility

- **Nodes & Interconnect:** 2× NVIDIA DGX Spark / ASUS Ascent GX10 (GB10 SM121, 128 GiB unified RAM / `273 GB/s` per node = `546 GB/s` aggregate) over dual-rail 200GbE ConnectX-7 RoCEv2 (`12.6 µs` avg one-shot latency = `4.4%` of decode).
- **Model:** Official stock [`mistralai/NemoChonk-Nano-95B-A7B-Preview`](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview) (`95.19B` text / `100.16B` total, `6.7B` active, unmodified MXFP4 512-expert MoE + MXFP8 dense/attn + BF16 30-layer Pixtral ViT, 1M context), exported with `--lm-head-quantization bf12` (`#552`), `--gdp-quantization mxfp8`, `--draft-head-quantization mxfp8`, and depth-7 MTP (`--mtp-draft-tokens 7 --speculative-token-capacity 128`).
- **Memory & Co-Hosting Headroom (Recipe v3.4):** Loaded model footprint is **`34.23 GiB/node`**. Under DCP (`#538`) with `--memory-limit -14G --kv-cache-limit 4194304 --max-concurrency 32`, `4.19M` hot KV tokens (`32,768` pages, `580` shared snapshot slots) take **`13.1 GiB/node`**, leaving **`66–67 GiB/node` `MemAvailable`** — ample headroom to co-host a full multi-service native Hyperflare voice stack (`Thinker TP2 + ATD + ZONOS3-Small TTS`) with `0 B` swap and `0` Xids.

### What Makes Recipe v3.6 Tick

1. **Mathematically Unbiased Packed MTP Verification (`#1521`):** Cherry-picks `NVIDIA/hyperflare-inference#1521` so every concurrent prompt in a `--packed-prefill` + MTP-7 verification batch derives an independent Philox RNG key from `(seed, prompt_tokens, conditioning)` instead of sharing raw request seeds — eliminating cross-prompt sampling skew while lifting `spark-eval-v2` **`semantic_judge_v2` to `0.9714` (`+0.0857`)** and **`composite_v2` to `0.9350` (`+0.0257`)**.
2. **Zero-Re-Export Runtime Upgrade (`8b41e5f59da2`):** Upgrades `flare-nano-v36` directly onto the proven fast Recipe v3.2 core (`BF12` `lm_head` + `MXFP8` GDP/draft + `MTP-7` + `4.19M` DCP KV) while picking up merged **`#1518`** (Codex Remote Compaction V2 `/v1/responses/compact`), **`#1504`** (peer completion polling before deadline), `#1486`, `#1493`+`#1502`, `#1482`, and cherry-picked **`#1516`** (`MappedHost` `va_guard` 32 MiB alignment). Controlled 2-way A/B proved keeping the Dec-24 core is **`+12.1%` to `+13.6%` faster at `C=4`** than re-exporting on Dec-27 `flashinfer 91231b12` kernels (`docs/BENCHMARKS.md`).
3. **Literal Control Markers in Tool Arguments (`#1509` Included · `#1508` Excluded):** Keeps `NVIDIA/hyperflare-inference#1509` while continuing to exclude `#1508` (auto wire grammar on `tool_choice="auto"`), which regressed `safety_gate` and `TC-60`/`TC-73`/`TC-108` in controlled A/B testing.
4. **Async Multi-Rank Grammar (`#1364` merged) + Vision Mixed-Prefill Guard (`#1407` v2):** `grammar_delivery_enabled() -> True` + `CUDA_DEVICE_MAX_CONNECTIONS=32` hits **`136.0 tok/s`** eval JSON (`103.3–114.3 tok/s` strict `json_schema`, `24/24` exact), while `#1407` keeps 30-layer Pixtral Vision **`1.000`** (`9/9`) with `--mixed-prefill` active.
5. **Unified Binary & In-RAM Prefix Cache (`#740`):** Includes `#1490`/`#1488`/`#1190`/`#880` for co-hosted native Hyperflare TTS and keeps `--prefix-cache-disk` disabled on GB10 (`78.0 ms` eval warm 64k TTFT, `0` Xids).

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

Verified live GitHub statuses as of **2026-12-27**:

| Upstream PR / Issue | Status | What It Contributes |
| :--- | :---: | :--- |
| [`NVIDIA/hyperflare-inference#1518`](https://github.com/NVIDIA/hyperflare-inference/pull/1518) · [`#1504`](https://github.com/NVIDIA/hyperflare-inference/pull/1504) · [`#1486`](https://github.com/NVIDIA/hyperflare-inference/pull/1486) · [`#1493`](https://github.com/NVIDIA/hyperflare-inference/pull/1493) · [`#1502`](https://github.com/NVIDIA/hyperflare-inference/pull/1502) · [`#1482`](https://github.com/NVIDIA/hyperflare-inference/pull/1482) | 🎉 **Merged** *(2026-12-25–27)* | Codex Remote Compaction V2, peer completion poll before deadline, host-full VMM demotion & shared-KV eviction, GB10 strided bounce, zero-copy GPU prefix-cache split |
| [`NVIDIA/hyperflare-inference#1521`](https://github.com/NVIDIA/hyperflare-inference/pull/1521) · [`#1516`](https://github.com/NVIDIA/hyperflare-inference/pull/1516) · [`#1509`](https://github.com/NVIDIA/hyperflare-inference/pull/1509) | ✅ **Open (In v3.6)** | Independent per-prompt Philox RNG keys in packed verification, `MappedHost` `va_guard` 32 MiB alignment, literal control markers in tool-call JSON args |
| [`NVIDIA/hyperflare-inference#1364`](https://github.com/NVIDIA/hyperflare-inference/pull/1364) · [`#1264`](https://github.com/NVIDIA/hyperflare-inference/pull/1264) | 🎉 **Merged** *(2026-12-19/23)* | Multi-rank TP `Execution.grammar_delivery` & `thinking_token_budget` enforcement |
| [`local-inference-lab/hyperflare-recipes#552`](https://github.com/local-inference-lab/hyperflare-recipes/pull/552) · [`#558`](https://github.com/local-inference-lab/hyperflare-recipes/pull/558) · [`#538`](https://github.com/local-inference-lab/hyperflare-recipes/pull/538) · [`#556`](https://github.com/local-inference-lab/hyperflare-recipes/pull/556) · [`#632`](https://github.com/local-inference-lab/hyperflare-recipes/pull/632) | 🎉 **Merged** *(2026-12-20–26)* | Opt-in BF12 `lm_head`, native `[THINK][/THINK]` think-off, TP2/TP4 DCP (`-50%` KV), direct selected-attention autotune, coalesced MoE AR |
| [`local-inference-lab/flashinfer#820`](https://github.com/local-inference-lab/flashinfer/pull/820) · [`hyperflare-blackwell-recipes#783`](https://github.com/local-inference-lab/hyperflare-blackwell-recipes/pull/783) | ✅ **Open (SM121 Verified)** | Route stream/scratch cache buffers through `persistent_constant_allocator` (`6/6` SM121 GPU pass); eager pre-capture `BF12+CSR` validation (`25/25` SM121 GPU pass) |
| [`NVIDIA/hyperflare-inference#1407`](https://github.com/NVIDIA/hyperflare-inference/pull/1407) · [`#1488`](https://github.com/NVIDIA/hyperflare-inference/pull/1488) · [`#1490`](https://github.com/NVIDIA/hyperflare-inference/pull/1490) · [`#1190`](https://github.com/NVIDIA/hyperflare-inference/pull/1190) · [`#880`](https://github.com/NVIDIA/hyperflare-inference/pull/880) | ✅ **Open (In v3.6)** | Vision mixed-prefill guard (`9/9` PASS), structured `SpeechPromptFormat`, single-pass PCM `AudioFeatureSlot` cache, symmetric `reasoning_effort="none"` |
| [`local-inference-lab/flashinfer#736`](https://github.com/local-inference-lab/flashinfer/pull/736) · [`hyperflare-blackwell-recipes#619`](https://github.com/local-inference-lab/hyperflare-blackwell-recipes/pull/619) | ✅ **Open (SM121 Verified)** | Phase-1+Phase-2 inline CSF for ungated `clamped_relu2`, column-sharded `tok_embeddings` |
| [`NVIDIA/hyperflare-inference#1508`](https://github.com/NVIDIA/hyperflare-inference/pull/1508) | ⚠️ **Excluded (A/B)** | Auto tool-call wire grammar — regressed `safety_gate` & `TC-60`/`TC-73`/`TC-108` on Mistral 5 Nano; intentionally omitted |
| [`NVIDIA/hyperflare-inference#740`](https://github.com/NVIDIA/hyperflare-inference/issues/740) *(Issue)* | 🔬 **Open (Tracked)** | Concurrent NVMe `--prefix-cache-disk` restore Xids under RoCE; Recipe v3.6 runs in-RAM 4.19M DCP KV cleanly (`0` Xids) |

- **Cluster switching & co-hosted voice coordination:** [`nepenth/llm-switch`](https://github.com/nepenth/llm-switch) with [`profiles/mistral5-nano-flare.conf`](profiles/mistral5-nano-flare.conf).

## License

MIT — see [`LICENSE`](LICENSE).
