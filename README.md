<div align="center">

<img src="assets/speed-card-v37.png" alt="Mistral 5 Nano (Recipe v3.7) on 2x DGX Spark — Real-World Speeds" width="100%" />

<br />

[![Hardware](https://img.shields.io/badge/Hardware-2%C3%97%20DGX%20Spark%20%2F%20GB10%20SM121-0ea5e9?style=for-the-badge&logo=nvidia&logoColor=white)](#architecture--128-gib-memory-budget)
[![Weights](https://img.shields.io/badge/Target%20Weights-Stock%20MXFP4%2FMXFP8%20%2B%20BF12%20LM%20%2B%20CSF-10b981?style=for-the-badge)](#what-makes-recipe-v37-tick)
[![Drafter](https://img.shields.io/badge/Speculation-MXFP8%20Depth--7%20MTP%20%2B%2030L%20Pixtral%20Vision-8b5cf6?style=for-the-badge)](#how-fast-is-it-in-practice)
[![Context](https://img.shields.io/badge/Context-1M%20Window%20%C2%B7%204.19M%20DCP%20KV%20%C2%B7%20C%3D32-06b6d4?style=for-the-badge)](#architecture--128-gib-memory-budget)
[![Setup](https://img.shields.io/badge/Setup-Recipe%20v3.7%20%C2%B7%20SM121%20TP2-0ea5e9?style=for-the-badge)](#hardware--model-compatibility)
[![License](https://img.shields.io/badge/License-MIT-334155?style=for-the-badge)](LICENSE)

<p align="center">
  <strong>Production Hyperflare Recipe v3.7 (TP2 RoCEv2 · Decode Context Parallelism · MXFP8 Dense + CSF Expert Scales · Async Multi-Rank Grammar <code>#1364</code> · Independent Packed Verification RNG <code>#1521</code> · Codex Remote Compaction V2 <code>#1518</code> · Peer Completion Poll <code>#1504</code> · MappedHost 32 MiB Alignment <code>#1516</code> · Literal Tool Markers <code>#1509</code>) for official stock <code>mistralai/NemoChonk-Nano-95B-A7B-Preview</code> on dual NVIDIA DGX Spark / ASUS Ascent GX10 (GB10 SM121) clusters over dual-rail 200GbE ConnectX-7 RoCEv2.</strong><br />
  <strong>0.9352</strong> <code>spark-eval-v2</code> composite (new high · <strong>0.9441</strong> empirical <strong>+0.0247</strong> vs v3.6 · <strong>0.8000</strong> <code>lane4_coding</code> first time &gt;0.70 · <strong>0.9643</strong> structured · <strong>0.9565</strong> degen clean · <strong>0.9143</strong> judge) · <strong>92/100</strong> (<code>201/218</code>, <code>10/16</code> categories at <code>100%</code>, <strong>91% Hard Mode</strong>, <code>85/100</code> deployability, <code>1</code> safety warning vs <code>2</code> on v3.6) on 109-scenario <code>tool-eval-bench</code> Hard Mode · <strong>82.1 / 78.9 tok/s</strong> Prose 1k/8k C=1 · <strong>109.5 tok/s</strong> Code 8k C=1 · <strong>229.0 / 231.9 / 469.3 tok/s</strong> C=4 Prose/Code/Count · <strong>107.7 / 112.2 tok/s</strong> strict JSON (<code>24/24</code> exact) · <strong>6,762 / 6,785 tok/s</strong> 32k/64k cold prefill · <strong>58 / 61 ms</strong> warm 32k/64k TTFT (<code>-30%</code> vs v3.6 bench) · <strong>33.20 GiB</strong> model + <strong>13.1 GiB</strong> DCP KV (<strong>46.30 GiB/node</strong>, <code>-1.03 GiB</code> vs v3.6).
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

Captured directly from unmodified SSE timestamps on an idle 2× DGX Spark cluster running **Recipe v3.7** (`enable_thinking=false`, **1:1 real-time playback** — Prose **`65.0 tok/s`** / `78 ms` TTFT, Code **`102.8 tok/s`** / `78 ms` TTFT, Strict `json_schema` **`111.8 tok/s`** / `104 ms` TTFT):

<p align="center">
  <img src="assets/streaming-demo-v37.svg" alt="Real-time 1:1 wall-clock SSE streaming speed capture for Mistral 5 Nano Recipe v3.7 (Prose 65.0, Code 102.8, Strict JSON 111.8 tok/s)" width="100%" />
</p>

---

## 🧪 `tool-eval-bench` (109 Scenarios · Hard Mode)

Verified on an isolated, idle 2× DGX Spark cluster running unmodified official stock [`mistralai/NemoChonk-Nano-95B-A7B-Preview`](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview) on **Recipe v3.7** (`seed 42`, `parallel=1`, `0` wire/parser/timeout errors):

<p align="center">
  <img src="assets/tool-eval-bench-v37.png" alt="tool-eval-bench 109-scenario Hard Mode results card for Mistral 5 Nano Recipe v3.7 on 2x DGX Spark (92/100, Hard Mode 91%, composite_v2 0.9352, empirical 0.9441)" width="100%" />
</p>

- **Tool Calling (`109` scenarios, A–P incl. 40 Hard Mode):** **`92/100`** overall (**`201/218` points**, **`97` pass / `7` partial / `5` fail**, ★★★★★ Excellent, **Deployability `85/100`**, **Responsiveness `69`** @ **`1.76 s`** median turn, **`1` safety warning** on `TC-108` vs `2` on v3.6).
- **`10` of `16` categories at `100%`:** Categories **A–H**, **J**, and **O** all hit `100%` (`I` `90%`, `L` `88%`, `M`/`N` `83%`, `K` `81%`).
- **Hard Mode (`P`, `40` scenarios):** **`91%`** (`73/80`, `36` pass / `1` partial / `3` fail — exact match to v3.6's Hard Mode percentage).
- **Sampling Note:** Because official `NemoChonk-Nano` pins `sampling_ranges: null` (`temperature=1.0`, `min_p=0.005`), individual borderline scenarios shift across runs under `#1521`'s per-prompt Philox RNG hash (`TC-57` improved from `fail` → `partial` and dropped its safety warning vs v3.6).

---

## ⚡ How Fast Is It in Practice?

<p align="center">
  <img src="assets/throughput-sweep.svg" alt="Throughput scaling across C=1..4 Prose/Code, Strict JSON, and 32k/64k cold prefill on 2x GB10 SM121" width="100%" />
</p>

| Real-World Workload | **Recipe v3.7** (`MTP-7 + MXFP8 + CSF`) | Recipe v3.6 (`BF16 dense`) | DFlash2-v12 Ablation (`MXFP8 + CSF`) | v3.7 vs v3.6 |
| :--- | :---: | :---: | :---: | :---: |
| **Model + DCP KV / Node** | **`33.20 + 13.1 = 46.30 GiB`** (`580` slots) | `34.23 + 13.1 = 47.33 GiB` (`580`) | `32.32 + 10.9 = 43.22 GiB` (`409`) | **`-1.03 GiB/node`** |
| **Coding (`1k` / `8k`, `C=1`)** | `89.44` / **`109.51 tok/s`** | **`98.55`** / `94.12 tok/s` | `93.48` / `93.21 tok/s` | **`+16.3%` on 8k C=1** |
| **Coding (`1k` / `8k`, `C=4` agg)** | `231.91` / `212.94 tok/s` | **`242.13` / `233.78 tok/s`** | `231.37` / `219.31 tok/s` | `-4.2%` / `-8.9%` |
| **Prose (`1k` / `8k`, `C=1`)** | **`82.08` / `78.92 tok/s`** | `78.10` / `73.68 tok/s` | `69.88` / `63.91 tok/s` | **`+5.1%` / `+7.1%`** |
| **Prose (`1k` / `8k`, `C=4` agg)** | **`228.95`** / `193.96 tok/s` | `215.88` / **`208.25 tok/s`** | `181.10` / `189.04 tok/s` | **`+6.1%` on 1k C=4** |
| **Count burst (`1k`, `C=1` / `C=4` agg)** | `152.80` / `469.31 tok/s` | `142.68` / `455.20 tok/s` | **`201.74` / `489.56 tok/s`** | **`+7.1%` / `+3.1%`** |
| **Strict `json_schema` (`T=0.0 / T=0.6`, `24/24`)** | `107.72 / 112.24 tok/s` | `103.34 / 107.45 tok/s` | **`131.40 / 135.14 tok/s`** | **`+4.2%` / `+4.5%`** |
| **Strict JSON Tool `T=0.2` / Think-ON `T=0.6`** | **`101.49`** / `97.44 tok/s` (`24/24`) | `94.74` / `96.88 tok/s` (`24/24`) | `100.86` / **`115.38 tok/s`** (`24/24`) | **`+7.1%` Tool JSON** |
| **Mixed `C=3` (1 JSON + 2 unconstrained)** | `83.23` + `2× 55.17 tok/s` | `84.71` + **`2× 57.29 tok/s`** | **`94.60`** + `2× 48.42 tok/s` | `~Parity` |
| **32k / 64k Cold Prefill (bench)** | **`6,762` / `6,785 tok/s`** | `6,561` / `6,592 tok/s` | `6,703` / `6,572 tok/s` | **`+3.1%` / `+2.9%`** |
| **32k / 64k Warm Prefix TTFT (bench)** | **`58.1` / `61.4 ms`** | `83` / `87 ms` | `61` / `65 ms` | **`-30.0%` / `-29.4%`** |
| **Mixed ITL (bench p50 / p95 / p99 / max)** | `23.0 / 208.8 / 217.6 / 342.2 ms` | **`19.6 / 192.3 / 197.5 / 200.1 ms`** | `27.1 / 216.1 / 353.5 / 497.2 ms` | `MTP beats DFlash2` |

### Serving Profile Choice (Recipe v3.7 Default)

| Profile | Core & Binary Config | Strict `json_schema` C1 | Free RAM / Node (`4.19M` KV) | Recommended Use |
| :--- | :--- | :---: | :---: | :--- |
| **`mistral5-nano-flare`** *(Recipe v3.7 default)* | Fresh `BF12` `lm_head` + `MXFP8` dense/GDP/draft + `CSF` expert scales + `MTP-7` + `--packed/--mixed-prefill` + async grammar `#1364` on `flare-nano-v37` | **`107.7–112.2 tok/s`** (`24/24` exact) | **`66–67 GiB/node`** (`C=32`, `-1.03 GiB` model) | **24/7 production default**: new high **`0.9352`** `composite_v2` (**`0.9441`** empirical, **`0.8000`** coding), **`-30%`** warm TTFT, **`+16.3%`** Code 8k `C=1`, `1` TEB safety warning (vs `2` on v3.6) |
| **`mistral5-nano-v36-flare`** *(rollback)* | Recipe v3.6 (`BF16` dense, `flare-nano-v36`) | `103.3–136.0 tok/s` (`24/24` exact) | `66 GiB/node` (`C=32`) | Instant rollback (`0.9350` composite, `0.9714` judge, `94/100` TEB) |
| **`mistral5-nano-sync-flare`** *(legacy fallback)* | `flashinfer#574` + sync grammar | `44.5 tok/s` (`w=1`) | `~54 GiB/node` | Legacy sync-grammar rollback |

---

## 🎯 Multi-Lane Quality & Lane 6 Production Collision (Recipe v3.7)

<p align="center">
  <img src="assets/eval-scorecard-v37.png" alt="Mistral 5 Nano Recipe v3.6 vs v3.7 eval scorecard (spark-eval-v2 and tool-eval-bench Hard Mode)" width="100%" />
</p>

| Evaluation Suite / Lane | **Recipe v3.7** (`MTP-7 + MXFP8 + CSF`) | Recipe v3.6 (`BF16 dense`) | DFlash2-v12 Ablation | Notes |
| :--- | :---: | :---: | :---: | :--- |
| **Composite Score (`composite_v2`)** | **`0.9352`** | `0.9350` | `0.9248` | **New all-time high** |
| **Isolated Empirical (`empirical_v2`)** | **`0.9441`** | `0.9194` | `0.9232` | **`+0.0247` vs v3.6** — fixed v3.6's pytest & `exact_total_qualifying` failures |
| **Semantic Judge (`semantic_judge_v2`)** | `0.9143` | **`0.9714`** | `0.9286` | Normal `T=1.0` variance across 7 judge items (v3.4 was `0.8857`) |
| **`tool-eval-bench` Hard Mode (`109` scen.)** | `92 / 100` (`201/218`) | **`94 / 100`** (`204/218`) | `—` | Hard Mode **`91%`** (`73/80` tie), **`1`** safety warn (vs `2` on v3.6), deploy **`85`** |
| **Protocol (`tier1_protocol`) & Vision (`tier1_vision`)** | **`1.000`** / **`1.000`** | `1.000` / `1.000` | `1.000` / `1.000` | Native `#558` think-off + 30L Pixtral ViT (`#1407`) |
| **Long Context (`lane1_longctx`, 32k–80k)** | `0.9933` | **`1.000`** | **`1.000`** | Near-perfect multi-hop tracking under DCP |
| **Structured JSON & Digest (`lane2_structured`)** | `0.9643` | `0.9524` | **`0.9732`** | **`+0.0119` vs v3.6** |
| **Multi-Turn (`lane3`) & Ops (`lane5`)** | **`1.000`** / **`1.000`** | `1.000` / `1.000` | `1.000` / `1.000` | Zero hallucinated metrics or unsafe actions |
| **Coding (`lane4_coding`)** | **`0.8000`** | `0.7000` | `0.7000` | **First Mistral 5 Nano recipe above `0.7000`** |
| **Degeneration Clean Rate** | **`0.9565`** | **`0.9565`** | `0.9348` | DFlash2 hit 3 coding length truncations (vs 2 on MTP-7) |
| **Lane 6 `C=4` Production Collision** | **`1.000` PASS** | `1.000` (`37.86 s`) | `1.000` (`37.29 s`) | `0` timeouts, `0` HTTP errors *(cold-boot stats in `docs/BENCHMARKS.md`)* |

*(Note: Why DFlash2-v12 was held back from production default despite **`131.4 / 135.1 tok/s`** JSON and **`43.22 GiB/node`**: in `spark-eval-v2`, DFlash2-v12 scored `0.9248` composite / `0.9348` degeneration clean with worse mixed ITL tail (`216.1 / 497.2 ms` standalone, `315.7 / 611.2 ms` eval) because `--mixed-prefill` is incompatible with DFlash2. Full support + 4 bring-up fixes are contributed upstream in [`local-inference-lab/hyperflare-blackwell-recipes#884`](https://github.com/local-inference-lab/hyperflare-blackwell-recipes/pull/884).)*

Full raw tables (including v3.1–v3.6 history, `#1508` A/B exclusion, and DFlash2-v12 BF16 vs MXFP8+CSF ablations) live in **[`docs/BENCHMARKS.md`](docs/BENCHMARKS.md)**.

---

## 🏗️ Architecture & 128 GiB Memory Budget

<p align="center">
  <img src="assets/sm121-memory-architecture.svg" alt="2x DGX Spark GB10 SM121 128 GiB UMA Memory Budget for Mistral 5 Nano" width="100%" />
</p>

### Hardware & Model Compatibility

- **Nodes & Interconnect:** 2× NVIDIA DGX Spark / ASUS Ascent GX10 (GB10 SM121, 128 GiB unified RAM / `273 GB/s` per node = `546 GB/s` aggregate) over dual-rail 200GbE ConnectX-7 RoCEv2 (`12.6 µs` avg one-shot latency = `4.4%` of decode).
- **Model:** Official stock [`mistralai/NemoChonk-Nano-95B-A7B-Preview`](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview) (`95.19B` text / `100.16B` total, `6.7B` active, unmodified MXFP4 512-expert MoE + MXFP8 dense/attn + BF16 30-layer Pixtral ViT, 1M context), exported with `--lm-head-quantization bf12` (`#552`), `--gdp-quantization mxfp8`, `--draft-head-quantization mxfp8`, `--dense-quantization mxfp8`, `--expert-scale-compression csf`, and depth-7 MTP (`--mtp-draft-tokens 7 --speculative-token-capacity 128`).
- **Memory & Co-Hosting Headroom (Recipe v3.7):** Loaded model footprint is **`33.20 GiB/node`** (`-1.03 GiB` vs v3.6; `34.06 GiB` reported at serve startup). Under DCP (`#538`) with `--memory-limit -14G --kv-cache-limit 4194304 --max-concurrency 32`, `4.19M` hot KV tokens (`32,768` pages, `580` shared snapshot slots) take **`13.1 GiB/node`**, leaving **`66+ GiB/node` `MemAvailable`** — ample headroom to co-host a full multi-service native Hyperflare voice stack (`Thinker TP2 + ATD + ZONOS3-Small TTS`) with `0 B` swap and `0` Xids.

### What Makes Recipe v3.7 Tick

1. **MXFP8 Dense Projections + Lossless CSF Expert Scale Compression:** Adds `--dense-quantization mxfp8` and `--expert-scale-compression csf` on top of the proven `MTP-7 + BF12 lm_head + MXFP8 GDP/draft` recipe — cutting model footprint by **`1.03 GiB/node`**, lowering warm 32k/64k TTFT by **`-30%` (`58.1 / 61.4 ms`)**, lifting Code 8k `C=1` to **`109.5 tok/s` (`+16.3%`)**, and achieving all-time highs on `spark-eval-v2` **`composite_v2` (`0.9352`)**, **`empirical_v2` (`0.9441`, `+0.0247`)**, and **`lane4_coding` (`0.8000`)**.
2. **DFlash2-v12 Upstreamed (`hyperflare-blackwell-recipes#884`):** Adds clean, standalone DFlash2-v12 speculative decoding support with FP8 draft KV rings and 4 bring-up fixes (`decoder.py` `context_capture` guard, TP>1 full-vocab logit gather, `shared_conv_snapshot` slicing, and `num_accepted_tokens=1` GDP metadata fix lifting strict JSON exactness from `14/24` → `24/24`).
3. **Mathematically Unbiased Packed MTP Verification (`#1521`):** Retains independent per-prompt Philox RNG keys `(seed, prompt_tokens)` across concurrent `--packed-prefill` + MTP-7 verification batches.
4. **Literal Control Markers in Tool Arguments (`#1509` Included · `#1508` Excluded):** Keeps `#1509` while continuing to exclude `#1508` (auto wire grammar on `tool_choice="auto"`), which regressed `safety_gate` and `TC-60`/`TC-73`/`TC-108` in controlled A/B testing.
5. **Async Multi-Rank Grammar (`#1364` merged) + Vision Mixed-Prefill Guard (`#1407` v2):** Maintains `24/24` strict JSON exactness (`107.7–112.2 tok/s`) and **`1.000`** Vision with `--mixed-prefill` active, while keeping `--prefix-cache-disk` disabled on GB10 (`#740`, `0` Xids).

---

## 🚀 Quick Start

Full build, export, and systemd details live in **[`docs/BUILD.md`](docs/BUILD.md)** (and agent-ready instructions in **[`AGENTS.md`](AGENTS.md)**):

```bash
# 1. Build Recipe v3.7 stack on Rank 0 and sync to Rank 1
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
  <img src="assets/upstream-pr-status.svg" alt="Upstream Contributions and PR Ledger Status for Mistral 5 Nano" width="100%" />
</p>

Verified live GitHub statuses as of **2026-12-29**:

| Upstream PR / Issue | Status | What It Contributes |
| :--- | :---: | :--- |
| [`local-inference-lab/hyperflare-blackwell-recipes#884`](https://github.com/local-inference-lab/hyperflare-blackwell-recipes/pull/884) | ✅ **Open (New)** | DFlash2-v12 speculative decoding for NemoChonk Nano + 4 TP2/GDP bring-up fixes (`14/24` → `24/24` JSON exact, `522` CPU tests pass) |
| [`NVIDIA/hyperflare-inference#1518`](https://github.com/NVIDIA/hyperflare-inference/pull/1518) · [`#1504`](https://github.com/NVIDIA/hyperflare-inference/pull/1504) · [`#1486`](https://github.com/NVIDIA/hyperflare-inference/pull/1486) · [`#1493`](https://github.com/NVIDIA/hyperflare-inference/pull/1493) · [`#1502`](https://github.com/NVIDIA/hyperflare-inference/pull/1502) · [`#1482`](https://github.com/NVIDIA/hyperflare-inference/pull/1482) | 🎉 **Merged** *(2026-12-25–27)* | Codex Remote Compaction V2, peer completion poll before deadline, host-full VMM demotion & shared-KV eviction, GB10 strided bounce, zero-copy GPU prefix-cache split |
| [`NVIDIA/hyperflare-inference#1521`](https://github.com/NVIDIA/hyperflare-inference/pull/1521) · [`#1516`](https://github.com/NVIDIA/hyperflare-inference/pull/1516) · [`#1509`](https://github.com/NVIDIA/hyperflare-inference/pull/1509) | ✅ **Open (In v3.7)** | Independent per-prompt Philox RNG keys in packed verification, `MappedHost` `va_guard` 32 MiB alignment, literal control markers in tool-call JSON args |
| [`NVIDIA/hyperflare-inference#1364`](https://github.com/NVIDIA/hyperflare-inference/pull/1364) · [`#1264`](https://github.com/NVIDIA/hyperflare-inference/pull/1264) | 🎉 **Merged** *(2026-12-19/23)* | Multi-rank TP `Execution.grammar_delivery` & `thinking_token_budget` enforcement |
| [`local-inference-lab/hyperflare-recipes#552`](https://github.com/local-inference-lab/hyperflare-recipes/pull/552) · [`#558`](https://github.com/local-inference-lab/hyperflare-recipes/pull/558) · [`#538`](https://github.com/local-inference-lab/hyperflare-recipes/pull/538) · [`#556`](https://github.com/local-inference-lab/hyperflare-recipes/pull/556) · [`#632`](https://github.com/local-inference-lab/hyperflare-recipes/pull/632) | 🎉 **Merged** *(2026-12-20–26)* | Opt-in BF12 `lm_head`, native `[THINK][/THINK]` think-off, TP2/TP4 DCP (`-50%` KV), direct selected-attention autotune, coalesced MoE AR |
| [`local-inference-lab/flashinfer#820`](https://github.com/local-inference-lab/flashinfer/pull/820) · [`hyperflare-blackwell-recipes#783`](https://github.com/local-inference-lab/hyperflare-blackwell-recipes/pull/783) | ✅ **Open (SM121 Verified)** | Route stream/scratch cache buffers through `persistent_constant_allocator` (`6/6` SM121 GPU pass); eager pre-capture `BF12+CSR` validation (`25/25` SM121 GPU pass) |
| [`NVIDIA/hyperflare-inference#1407`](https://github.com/NVIDIA/hyperflare-inference/pull/1407) · [`#1488`](https://github.com/NVIDIA/hyperflare-inference/pull/1488) · [`#1490`](https://github.com/NVIDIA/hyperflare-inference/pull/1490) · [`#1190`](https://github.com/NVIDIA/hyperflare-inference/pull/1190) · [`#880`](https://github.com/NVIDIA/hyperflare-inference/pull/880) | ✅ **Open (In v3.7)** | Vision mixed-prefill guard (`9/9` PASS), structured `SpeechPromptFormat`, single-pass PCM `AudioFeatureSlot` cache, symmetric `reasoning_effort="none"` |
| [`local-inference-lab/flashinfer#736`](https://github.com/local-inference-lab/flashinfer/pull/736) · [`hyperflare-blackwell-recipes#619`](https://github.com/local-inference-lab/hyperflare-blackwell-recipes/pull/619) | ✅ **Open (SM121 Verified)** | Phase-1+Phase-2 inline CSF for ungated `clamped_relu2`, column-sharded `tok_embeddings` |
| [`NVIDIA/hyperflare-inference#1508`](https://github.com/NVIDIA/hyperflare-inference/pull/1508) | ⚠️ **Excluded (A/B)** | Auto tool-call wire grammar — regressed `safety_gate` & `TC-60`/`TC-73`/`TC-108` on Mistral 5 Nano; intentionally omitted |
| [`NVIDIA/hyperflare-inference#740`](https://github.com/NVIDIA/hyperflare-inference/issues/740) *(Issue)* | 🔬 **Open (Tracked)** | Concurrent NVMe `--prefix-cache-disk` restore Xids under RoCE; Recipe v3.7 runs in-RAM 4.19M DCP KV cleanly (`0` Xids) |

- **Cluster switching & co-hosted voice coordination:** [`nepenth/llm-switch`](https://github.com/nepenth/llm-switch) with [`profiles/mistral5-nano-flare.conf`](profiles/mistral5-nano-flare.conf).

## License

MIT — see [`LICENSE`](LICENSE).
