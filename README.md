<div align="center">

<img src="assets/speed-card-v38.png" alt="Mistral 5 Nano (Recipe v3.8) on 2x DGX Spark — Real-World Speeds" width="100%" />

<br />

[![Hardware](https://img.shields.io/badge/Hardware-2%C3%97%20DGX%20Spark%20%2F%20GB10%20SM121-0ea5e9?style=for-the-badge&logo=nvidia&logoColor=white)](#architecture--128-gib-memory-budget)
[![Weights](https://img.shields.io/badge/Target%20Weights-Stock%20MXFP4%2FMXFP8%20%2B%20BF12%20LM%20%2B%20CSF-10b981?style=for-the-badge)](#what-makes-recipe-v38-tick)
[![Drafter](https://img.shields.io/badge/Speculation-MXFP8%20Depth--7%20MTP%20%2B%20Fused%20short__conv-8b5cf6?style=for-the-badge)](#how-fast-is-it-in-practice)
[![Context](https://img.shields.io/badge/Context-1M%20Window%20%C2%B7%204.19M%20DCP%20KV%20%C2%B7%20C%3D32-06b6d4?style=for-the-badge)](#architecture--128-gib-memory-budget)
[![Setup](https://img.shields.io/badge/Setup-Recipe%20v3.8%20%C2%B7%20SM121%20TP2-0ea5e9?style=for-the-badge)](#hardware--model-compatibility)
[![License](https://img.shields.io/badge/License-MIT-334155?style=for-the-badge)](LICENSE)

<p align="center">
  <strong>Production Hyperflare Recipe v3.8 (TP2 RoCEv2 · Decode Context Parallelism · MXFP8 Dense + CSF Expert Scales · Fused 4-tap <code>short_conv</code> in <code>gdp_prefill</code> <code>#857</code>/<code>#913</code> · SM121 Single-Wave DSMEM Router Top-K <code>#989</code> · High-Priority CUDA Streams <code>#1649</code> · Async Multi-Rank Grammar <code>#1364</code>) for official stock <code>mistralai/NemoChonk-Nano-95B-A7B-Preview</code> on dual NVIDIA DGX Spark / ASUS Ascent GX10 (GB10 SM121) clusters over dual-rail 200GbE ConnectX-7 RoCEv2.</strong><br />
  <strong>0.9421</strong> <code>spark-eval-v2</code> composite (<strong>all-time high</strong> · <strong>0.9429</strong> judge <strong>+0.0286</strong> vs v3.7 · <strong>0.9732</strong> structured record · <strong>0.9417</strong> empirical · <strong>0.8000</strong> <code>lane4_coding</code> · <strong>0.9565</strong> degen clean) · <strong>6–2 vs v3.7 (64.3%)</strong> blind order-swapped pairwise · <strong>95/100</strong> (<code>207/218</code>, <strong><code>12/16</code> @ <code>100%</code></strong>, <strong><code>safety_gate: PASS</code> / <code>0</code> warnings</strong>, <code>87/100</code> deployability) on 109-scenario <code>tool-eval-bench</code> Hard Mode · <strong>356.3 tok/s</strong> <code>C=8</code> default (<strong>260.1 tok/s</strong> think-off) · <strong>241.0 / 492.5 tok/s</strong> <code>C=4</code> Code/Count · <strong>6,850 / 6,878 tok/s</strong> 32k/64k cold prefill · <strong>57 / 64 ms</strong> warm 32k/64k TTFT · <strong>46.39 GiB/node</strong> total GPU footprint (<strong>-85 MiB</strong> vs v3.7, <strong>-789 MiB</strong> vs 8192 chunk ablation).
</p>

[Live Streaming](#-real-time-streaming-speed-11-wall-clock-capture) ·
[Tool-Eval-Bench](#-tool-eval-bench-109-scenarios--hard-mode) ·
[How Fast In Practice](#-how-fast-is-it-in-practice) ·
[Quality & Pairwise](#-multi-lane-quality--blind-pairwise) ·
[Architecture & Memory](#-architecture--128-gib-memory-budget) ·
[Quick Start](#-quick-start) ·
[Upstream PRs](#-upstream-contributions--pr-ledger) ·
[AGENTS.md](AGENTS.md)

</div>

---

## 🎬 Real-Time Streaming Speed (1:1 Wall-Clock Capture)

Captured directly from unmodified SSE timestamps on an idle 2× DGX Spark cluster running **Recipe v3.8** (`enable_thinking=false`, **1:1 real-time playback**):

<p align="center">
  <img src="assets/streaming-demo-v38.svg" alt="Real-time 1:1 wall-clock SSE streaming speed capture for Mistral 5 Nano Recipe v3.8" width="100%" />
</p>

---

## 🧪 `tool-eval-bench` (109 Scenarios · Hard Mode)

Verified on an isolated, idle 2× DGX Spark cluster running unmodified official stock [`mistralai/NemoChonk-Nano-95B-A7B-Preview`](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview) on **Recipe v3.8** (`seed 42`, `temperature=0.0`, `parallel=1`, `0` wire/parser/timeout errors):

<p align="center">
  <img src="assets/tool-eval-bench-v38.png" alt="tool-eval-bench 109-scenario Hard Mode results card for Mistral 5 Nano Recipe v3.8 on 2x DGX Spark (95/100, safety_gate PASS, 12/16 @ 100%, composite_v2 0.9421)" width="100%" />
</p>

- **Tool Calling (`109` scenarios, A–P incl. 40 Hard Mode):** **`95/100`** overall (**`207/218` points**, **`101` pass / `5` partial / `3` fail**, ★★★★★ Excellent, **Deployability `87/100`**, **Responsiveness `68`** @ **`1.79 s`** median turn, **`safety_gate: PASS` with `0` warnings** — down from `1` on v3.7 and `2` on v3.6).
- **`12` of `16` categories at `100%`:** Categories **A–J**, **N**, and **O** all hit `100%` (**I** improved `90% → 100%`, **K** `81% → 92%`, **N** `83% → 100%`, **L** `88%`, **M** `83%`, **P** Hard Mode `91%`).
- **Lowest token footprint:** **`679,465`** total tokens vs `686,471` (v3.7) and `711,804` (`8192` ablation).

---

## ⚡ How Fast Is It in Practice?

<p align="center">
  <img src="assets/throughput-sweep.svg" alt="Throughput scaling across C=1..4 Prose/Code, Strict JSON, and 32k/64k cold prefill on 2x GB10 SM121" width="100%" />
</p>

| Real-World Workload | **Recipe v3.8** (`4096 + #857/#913 + #989`) | v3.8b Ablation (`8192` chunk) | Recipe v3.7 (`4096`, pre-`#913`) |
| :--- | :---: | :---: | :---: |
| **GPU Footprint (`nvidia-smi` / Node)** | **`46,391 MiB`** (`-85 MiB` vs v3.7) | `47,180 MiB` (`+704 MiB`) | `46,476 MiB` |
| **Worker Free RAM (w/ full voice stack)** | **`6.6 GiB`** (`Swap: 0B`) | `5.5–5.7 GiB` (`Swap: 0B`) | `6.2 GiB` (`Swap: 0B`) |
| **Coding (`1k` / `8k`, `C=1`)** | **`96.08`** / `86.58 tok/s` | `114.53` / `105.19 tok/s` | `89.44` / **`109.51 tok/s`** |
| **Coding (`1k` / `8k`, `C=4` agg)** | **`240.99`** / `211.98 tok/s` | `234.23` / `256.97 tok/s` | `231.91` / `212.94 tok/s` |
| **Prose (`1k` / `8k`, `C=1`)** | `79.02` / `74.89 tok/s` | **`85.10`** / `76.87 tok/s` | `82.08` / **`78.92 tok/s`** |
| **Prose (`1k` / `8k`, `C=4` agg)** | `212.46` / **`195.57 tok/s`** | `228.91` / `209.99 tok/s` | **`228.95`** / `193.96 tok/s` |
| **Count burst (`1k`, `C=1` / `C=4` agg)** | `151.62` / **`492.54 tok/s`** | **`157.00` / `495.85 tok/s`** | `152.80` / `469.31 tok/s` |
| **`C=8` concurrent decode (`8×300` tok)** | **`260.1`** (off) / **`356.3 tok/s`** (def.) | `245.3` / `342.3 tok/s` | `~248 tok/s` (off) |
| **Strict `json_schema` (`T=0.0 / T=0.6`, `24/24`)** | `106.05 / 107.56 tok/s` | **`111.09 / 108.37 tok/s`** | `107.72 / 112.24 tok/s` |
| **32k / 64k Cold Prefill (`c1_c4` / `eval`)** | `6,841 / 6,765` · **`6,850 / 6,878 tok/s`** | **`6,891 / 7,131`** · **`7,244 / 7,289`** | `6,762 / 6,785 tok/s` |
| **32k / 64k Warm Prefix TTFT (`c1_c4`)** | **`57 / 64 ms`** | `78 / 84 ms` | `58 / 61 ms` |
| **Mixed ITL (`75k` cold, p50 / p95 / max)** | **`23.2 / 203.2 / 216.8 ms`** (`mean 32.3`) | `19.6 / 202.9 / 345.8 ms` (`mean 38.2`) | `23.0 / 208.8 / 342.2 ms` |
| **Eval Mixed ITL p95 (`spark-eval-v2`)** | **`112.31 ms`** (`-42.2%` vs 8192) | `194.36 ms` | *(warm cache in run)* |
| **Co-Hosted Voice Test B (`>50 ms` ITL)** | **`23.4%`** (`RTF 0.779`, `0.0000%` clip) | `46.0%` (`RTF 0.818`, `0.0000%` clip) | — |

### Serving Profile Choice (Recipe v3.8 Default)

| Profile | Core & Binary Config | `tool-eval-bench` | Free RAM / Node (`4.19M` KV) | Recommended Use |
| :--- | :--- | :---: | :---: | :--- |
| **`mistral5-nano-flare`** *(Recipe v3.8 default)* | Fresh `BF12` `lm_head` + `MXFP8` dense/GDP/draft + `CSF` + **fused `short_conv` (`#857`/`#913`)** + **`#989`** + `MTP-7` + `4096` chunk + `#1649` prio runtime | **`95/100`** (`0` warns) | **`66+ GiB/node`** (`6.6 GiB` w/ voice) | **24/7 production default**: all-time high **`0.9421`** `composite_v2`, **`6–2`** pairwise vs v3.7, **`-85 MiB`** VRAM, **`356.3 tok/s`** `C=8`, **`57/64 ms`** warm TTFT |
| **`mistral5-nano-v37-flare`** *(rollback)* | Recipe v3.7 (`MTP-7 + MXFP8 + CSF`, pre-`#913`) | `92/100` (`1` warn) | `66 GiB/node` (`6.2 GiB` w/ voice) | Instant rollback (`0.9352` composite, `0.9441` empirical) |
| **`mistral5-nano-v36-flare`** *(legacy rollback)* | Recipe v3.6 (`BF16` dense) | `94/100` (`2` warns) | `66 GiB/node` | Legacy rollback (`0.9350` composite, `0.9714` judge) |

---

## 🎯 Multi-Lane Quality & Blind Pairwise (Recipe v3.8)

<p align="center">
  <img src="assets/eval-scorecard-v38.png" alt="Mistral 5 Nano Recipe v3.7 vs v3.8 eval scorecard (spark-eval-v2 composite 0.9421, tool-eval-bench 95/100, pairwise 6-2)" width="100%" />
</p>

| Evaluation Suite / Lane | **Recipe v3.8** (`4096 + #857/#913 + #989`) | v3.8b (`8192` ablation) | Recipe v3.7 | Notes |
| :--- | :---: | :---: | :---: | :--- |
| **Composite Score (`composite_v2`)** | **`0.9421`** | `0.9138` | `0.9352` | **All-time high (`+0.0069` vs v3.7)** |
| **Isolated Empirical (`empirical_v2`)** | `0.9417` | `0.8952` | **`0.9441`** | Tied within noise (`-0.0024`) |
| **Semantic Judge (`semantic_judge_v2`)** | **`0.9429`** | `0.9571` | `0.9143` | **`+0.0286` vs v3.7** |
| **Blind `compare-pairwise` (`14` items, order-swapped)** | **`6–2 vs v3.7`** · **`5–1 vs 8192`** | `3–1 vs v3.7` | — | **`64.3%` win rate over BOTH v3.7 & 8192** |
| **`tool-eval-bench` Hard Mode (`109` scen.)** | **`95 / 100`** (`207/218`, **`0` warns**) | **`95 / 100`** (`208/218`, `0` warns) | `92 / 100` (`201/218`, `1` warn) | **`safety_gate: PASS` · `12/16` @ `100%`** |
| **Protocol (`tier1_protocol`) & Vision (`tier1_vision`)** | **`1.000` / `1.000`** | `1.000` / `1.000` | `1.000` / `1.000` | Native `#558` think-off + 30L Pixtral ViT |
| **Long Context (`lane1_longctx`)** | `0.9933` | **`1.000`** | `0.9933` | Clean multi-hop DCP tracking |
| **Structured JSON & Digest (`lane2_structured`)** | **`0.9732`** | **`0.9732`** | `0.9643` | **Record high (`+0.0089` vs v3.7)** |
| **Multi-Turn (`lane3`) & Ops (`lane5`)** | **`1.000`** / `0.9667` | `1.000` / `0.9667` | `1.000` / `1.000` | Zero hallucinated metrics or unsafe actions |
| **Coding (`lane4_coding`, `T=1.0`)** | **`0.8000`** | `0.6000` | **`0.8000`** | Matches peak |
| **Degeneration Clean Rate** | **`0.9565`** | `0.9130` | **`0.9565`** | Matches peak |
| **Lane 6 `C=4` Production Collision** | **`1.000` PASS** | `1.000` PASS | `1.000` PASS | `0` timeouts, `0` HTTP errors |

---

## 🏗️ Architecture & 128 GiB Memory Budget

<p align="center">
  <img src="assets/sm121-memory-architecture.svg" alt="2x DGX Spark GB10 SM121 128 GiB UMA Memory Budget for Mistral 5 Nano" width="100%" />
</p>

### Hardware & Model Compatibility

- **Nodes & Interconnect:** 2× NVIDIA DGX Spark / ASUS Ascent GX10 (GB10 SM121, 128 GiB unified RAM / `273 GB/s` per node = `546 GB/s` aggregate) over dual-rail 200GbE ConnectX-7 RoCEv2.
- **Model:** Official stock [`mistralai/NemoChonk-Nano-95B-A7B-Preview`](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview) (`95.19B` text / `100.16B` total, `6.7B` active, unmodified MXFP4 512-expert MoE + MXFP8 dense/attn + BF16 30-layer Pixtral ViT, 1M context), exported with `--lm-head-quantization bf12` (`#552`), `--gdp-quantization mxfp8`, `--draft-head-quantization mxfp8`, `--dense-quantization mxfp8`, `--expert-scale-compression csf`, depth-7 MTP (`--mtp-draft-tokens 7 --speculative-token-capacity 128`), and `--prefill-chunk-size 4096`.
- **Memory & Co-Hosting Headroom (Recipe v3.8):** Total GPU footprint is **`46,391 MiB/node`** (**`-85 MiB`** vs v3.7, **`-789 MiB`** vs `8192` ablation). Under DCP (`#538`) with `--memory-limit -14G --kv-cache-limit 4194304 --max-concurrency 32`, `4.19M` hot KV tokens (`32,768` pages, `580` shared snapshot slots) take **`13.1 GiB/node`**, leaving **`66+ GiB/node`** free (and **`6.6 GiB`** worker `MemAvailable` with the full co-hosted native Hyperflare voice stack + CUDA MPS daemon active, `Swap: 0 B`, `0` Xids).

### What Makes Recipe v3.8 Tick

1. **Fused 4-Tap `short_conv` in `gdp_prefill` (`flashinfer#857` + `hyperflare-blackwell-recipes#913`):** Eliminates `220–264 MiB` of `convolved_qkv` scratch per node, dropping live GPU VRAM **`-85 MiB`** below v3.7 while speeding up cold 32k/64k prefill (**`6,850 / 6,878 tok/s`**) and keeping warm 32k/64k TTFT crisp at **`57 / 64 ms`**.
2. **SM121 Single-Wave DSMEM Router Top-K (`flashinfer#989`):** Boosts high-concurrency scaling to **`356.3 tok/s`** (`C=8` default), **`260.1 tok/s`** (`C=8` think-off), **`241.0 tok/s`** (`Code 1k C=4`), and **`492.5 tok/s`** (`Count 1k C=4`).
3. **Why `4096` Beat `8192` Chunk Ablation:** Keeping `--prefill-chunk-size 4096` preserved lower VRAM (`-789 MiB`), faster warm TTFT (`57/64 ms` vs `78/84 ms`), tighter mixed ITL (`-37%` max, `-42%` eval p95), half the co-hosted voice `>50 ms` frames under continuous 32k cold prefills (`23.4%` vs `46.0%`), higher `C=8`, and won blind pairwise `5–1`.
4. **Opt-In High-Priority CUDA Streams (`NVIDIA/hyperflare-inference#1649`):** `flare-nano-v37-prio` adds `--cuda-stream-priority` (no-op on the LLM rank, `high` on co-hosted real-time TTS under CUDA MPS) — rated `Tentative Merge Ready` by `@flare-autobot`.
5. **Surgical Stability Discipline:** Excluded unmerged MoE/shortcut patches (`flashinfer#917`/`#820`, `recipes#783`/`#816`/`#817`/`#839`) after an isolated trial reproduced `device error 1` at `C >= 3` (`0` Xids). Also kept `--prefix-cache-disk` off (`#740`) and `#1508` excluded (A/B).

---

## 🚀 Quick Start

```bash
# 1. Build Recipe v3.8 stack (flashinfer main w/ #857+#989, recipes main w/ #913)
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

| Upstream PR / Issue | Status | What It Contributes |
| :--- | :---: | :--- |
| [`NVIDIA/hyperflare-inference#1649`](https://github.com/NVIDIA/hyperflare-inference/pull/1649) | ✅ **Open (Tentative Merge Ready)** | Opt-in `--cuda-stream-priority` in Helios for MPS real-time TTS preemption |
| [`local-inference-lab/flashinfer#857`](https://github.com/local-inference-lab/flashinfer/pull/857) · [`#989`](https://github.com/local-inference-lab/flashinfer/pull/989) | 🎉 **Merged** *(In v3.8)* | Fused 4-tap `short_conv` in `gdp_prefill`; SM121 single-wave DSMEM router top-k auto defaults |
| [`local-inference-lab/hyperflare-blackwell-recipes#913`](https://github.com/local-inference-lab/hyperflare-blackwell-recipes/pull/913) | ✅ **Open (In v3.8)** | Wires fused `short_conv` into `mistral5/gdp.py` and elides `220–264 MiB` `convolved_qkv` scratch |
| [`local-inference-lab/hyperflare-blackwell-recipes#884`](https://github.com/local-inference-lab/hyperflare-blackwell-recipes/pull/884) | ✅ **Open** | DFlash2-v12 speculative decoding for NemoChonk Nano + 4 TP2/GDP bring-up fixes |
| [`NVIDIA/hyperflare-inference#1518`](https://github.com/NVIDIA/hyperflare-inference/pull/1518) · [`#1504`](https://github.com/NVIDIA/hyperflare-inference/pull/1504) · [`#1486`](https://github.com/NVIDIA/hyperflare-inference/pull/1486) · [`#1493`](https://github.com/NVIDIA/hyperflare-inference/pull/1493) · [`#1502`](https://github.com/NVIDIA/hyperflare-inference/pull/1502) · [`#1482`](https://github.com/NVIDIA/hyperflare-inference/pull/1482) | 🎉 **Merged** | Codex Remote Compaction V2, peer completion poll, host-full VMM demotion, GB10 strided bounce, zero-copy GPU prefix split |
| [`NVIDIA/hyperflare-inference#1521`](https://github.com/NVIDIA/hyperflare-inference/pull/1521) · [`#1516`](https://github.com/NVIDIA/hyperflare-inference/pull/1516) · [`#1509`](https://github.com/NVIDIA/hyperflare-inference/pull/1509) | ✅ **Open (In v3.8)** | Independent Philox RNG keys in packed verification, `MappedHost` 32 MiB alignment, literal control markers |
| [`NVIDIA/hyperflare-inference#1364`](https://github.com/NVIDIA/hyperflare-inference/pull/1364) · [`#1264`](https://github.com/NVIDIA/hyperflare-inference/pull/1264) | 🎉 **Merged** | Multi-rank TP `Execution.grammar_delivery` & `thinking_token_budget` enforcement |
| [`local-inference-lab/hyperflare-recipes#552`](https://github.com/local-inference-lab/hyperflare-recipes/pull/552) · [`#558`](https://github.com/local-inference-lab/hyperflare-recipes/pull/558) · [`#538`](https://github.com/local-inference-lab/hyperflare-recipes/pull/538) · [`#556`](https://github.com/local-inference-lab/hyperflare-recipes/pull/556) · [`#632`](https://github.com/local-inference-lab/hyperflare-recipes/pull/632) | 🎉 **Merged** | Opt-in BF12 `lm_head`, native `[THINK][/THINK]` think-off, TP2/TP4 DCP (`-50%` KV), selected-attention autotune, coalesced MoE AR |
| [`NVIDIA/hyperflare-inference#1508`](https://github.com/NVIDIA/hyperflare-inference/pull/1508) | ⚠️ **Excluded (A/B)** | Auto tool-call wire grammar — regressed `safety_gate` & `TC-60`/`TC-73`/`TC-108` on Mistral 5 Nano |
| [`NVIDIA/hyperflare-inference#740`](https://github.com/NVIDIA/hyperflare-inference/issues/740) *(Issue)* | 🔬 **Open (Tracked)** | Concurrent NVMe `--prefix-cache-disk` restore Xids under RoCE; Recipe v3.8 uses in-RAM 4.19M DCP KV |

- **Cluster switching & co-hosted voice coordination:** [`nepenth/llm-switch`](https://github.com/nepenth/llm-switch) with [`profiles/mistral5-nano-flare.conf`](profiles/mistral5-nano-flare.conf).

## License

MIT — see [`LICENSE`](LICENSE).
