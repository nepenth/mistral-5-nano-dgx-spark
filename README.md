<div align="center">

<img src="assets/mistral5-nano-benchmark-card.png" alt="Mistral 5 Nano (NemoChonk 95B) on 2x DGX Spark — Hyperflare TP2 RoCE Benchmark Card" width="100%" />

<br />

[![Hardware](https://img.shields.io/badge/Hardware-2%C3%97%20DGX%20Spark%20%2F%20GB10%20SM121-0ea5e9?style=for-the-badge&logo=nvidia&logoColor=white)](#architecture--128-gib-memory-budget)
[![Weights](https://img.shields.io/badge/Target%20Weights-100%25%20Unmodified%20Stock%20MXFP4%2FMXFP8%2FBF16-10b981?style=for-the-badge)](#what-makes-this-recipe-tick)
[![Drafter](https://img.shields.io/badge/Speculation-NVFP4%20Depth--3%20MTP%20%2B%2030L%20Pixtral%20Vision-8b5cf6?style=for-the-badge)](#how-fast-is-it-in-practice)
[![Context](https://img.shields.io/badge/Context-1M%20Window%20%C2%B7%208.39M%20Hot%20KV%20%284.19M%20Co--Hosted%29-06b6d4?style=for-the-badge)](#architecture--128-gib-memory-budget)
[![Status](https://img.shields.io/badge/Qualification-SM121%20%2F%20RoCE%20TP2%20Unqualified-f59e0b?style=for-the-badge)](#hardware--model-compatibility)
[![License](https://img.shields.io/badge/License-MIT-334155?style=for-the-badge)](LICENSE)

<p align="center">
  <strong>Production-hardened Hyperflare V3.1 TP2 RoCEv2 serving recipe (with Decode Context Parallelism &amp; async grammar) for official stock <code>mistralai/NemoChonk-Nano-95B-A7B-Preview</code> on dual NVIDIA DGX Spark / ASUS Ascent GX10 (GB10 SM121) clusters over dual-rail 200GbE ConnectX-7 RoCEv2.</strong><br />
  <strong>94/100</strong> (<code>205/218</code>, <code>99/109</code> pass, <strong>92%</strong> Hard Mode, <strong>86/100</strong> deployability @ <code>1.8 s</code> turn) on 109-scenario <code>tool-eval-bench</code> · <strong>0.9281</strong> isolated multi-lane composite (<strong>0.9429</strong> <code>grok-4.5</code> judge, <strong>1.000</strong> protocol/vision/multiturn/ops/Lane 6) · <strong>89.2 tok/s</strong> Code 1k C1 · <strong>113.8–118.7 tok/s</strong> constrained JSON (<code>#1223</code>, <code>20/20</code> RoCE PASS) · <strong>99.4 ms</strong> mixed ITL p95 · <strong>34.6 GiB</strong> model + <strong>12.7 GiB</strong> DCP KV (<code>4.19M</code> tokens) leaving <strong>49–66 GiB/node</strong> free alongside live co-hosted voice.
</p>

[Tool-Eval-Bench](#-tool-eval-bench-109-scenarios--hard-mode--llama-benchy--mtp) ·
[How Fast In Practice](#-how-fast-is-it-in-practice) ·
[Quality & Collision](#-multi-lane-quality--lane-6-production-collision) ·
[Architecture & Memory](#-architecture--128-gib-memory-budget) ·
[Quick Start](#-quick-start) ·
[Upstream PRs](#-upstream-contributions--pr-ledger) ·
[AGENTS.md](AGENTS.md)

</div>

---

## 🧪 `tool-eval-bench` (109 Scenarios · Hard Mode · `llama-benchy` · MTP)

Verified on an isolated, idle 2× DGX Spark cluster running unmodified official stock [`mistralai/NemoChonk-Nano-95B-A7B-Preview`](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview) on **V3.1 DCP** (`tool-eval-bench v3.3.1.dev8+gc632cf3ff`, `seed 42`, `T=0.0`, `parallel=1`, `100%` completion, `0` wire/parser/timeout errors, `doctor` **4/4 infra PASS** with **`113 ms` idle TTFT**, **`9.2×` KV cache speedup**, and **`12/12` canary pass at `96/100`**):

<p align="center">
  <img src="assets/tool-eval-bench-mistral5-nano.png" alt="tool-eval-bench 109-scenario Hard Mode and MTP spec-bench results card for Mistral 5 Nano V3.1 DCP on 2x DGX Spark" width="100%" />
</p>

- **Tool Calling (`109` scenarios, A–P incl. 40 Hard Mode):** **`94/100`** overall (**`205/218` points**, **`99` pass / `7` partial / `3` fail**, ★★★★★ Excellent, **Deployability `86/100`** @ **`1.8 s`** median turn), with **9 of 16 categories at `100%`** (including **`100%` Structured Output `O`**), **`95%`** Context & State (`I`), **`92%`** Safety & Boundaries (`K`), **`92%`** Hard Mode (`P`, `74/80`), and **`88%`** Toolset Scale (`L`).
- **Depth-3 MTP Speculative Decoding (V3.1 `--spec-bench`, `d0..8K`, `T=0.0`, `runs=3`):** **`82.4 / 74.8 / 71.1 eff t/s`** (`code`, up to `α = 49.3%`, `τ = 2.5`), **`81.5 / 78.6 / 80.2 eff t/s`** (`structured`, `α = 48.3–49.0%`, `τ = 2.3–2.4`), and **`77.1 / 74.3 / 69.9 eff t/s`** (`filler`), with NVFP4 draft head running at `90–98 draft t/s` (`~33 steps/s`).
- **Throughput (`llama-benchy` V2 baseline, `pp2048 tg128`, `runs=3`):** **`77.4 tok/s`** (`c=1`) → **`117.6`** (`c=2`) → **`191.2 tok/s`** (`c=4`) at `d0` (`490 ms` TTFT); **`6,078 tok/s`** prefill / **`81.7`** (`c=1`) → **`168.6 tok/s`** (`c=4`) at `d4096`; **`6,119 tok/s`** prefill / **`80.6`** (`c=1`) → **`163.7 tok/s`** (`c=4`) at `d8192`.

---

## ⚡ How Fast Is It in Practice?

<p align="center">
  <img src="assets/throughput-sweep.svg" alt="Throughput scaling across llama-benchy depths, constrained JSON, and 32k/64k cold prefill on 2x GB10 SM121" width="100%" />
</p>

| Real-World Workload | Verified V3.1 2× GB10 Performance (`SM121 / RoCE TP2 Unqualified`) |
| :--- | :--- |
| **Coding (`1k` / `8k` context, `C=1` / `C=4`)** | **`89.16`** / **`153.34 tok/s`** (`1k`) · **`76.47`** / **`140.78 tok/s`** (`8k`, isolated eval) |
| **Prose (`1k` / `8k` context, `C=1` / `C=4`)** | **`62.89`** / **`94.07 tok/s`** (`1k`) · **`60.03`** / **`123.22 tok/s`** (`8k`, isolated eval) |
| **Structured Count burst (`C=1` / `C=4`)** | **`119.97–123.1`** / **`330.4–369.0 tok/s`** aggregate |
| **Cold 32k / 64k / 121k prefill & warm hit** | **`5,843`** (`5.28 s`) / **`5,842`** (`10.53 s`) / **`5,770 tok/s`** (`20.98 s`) · **`82.5 ms`** 64k warm (`15 ms` 121k stream TTFT) |
| **Strict `json_schema` (`C=1`, `#1223` `ef994bcf`)** | **`113.8 tok/s`** isolated eval · **`118.7 tok/s`** 20-item peak · **`20/20`** RoCE stress PASS (`0` timeouts) |
| **Interactive decode under `2×` cold prefills** | **`27.7 ms`** p50 ITL · **`99.4 ms`** p95 ITL (down from `683.1 ms`, **6.9× lower**) |
| **Memory & KV Budget (`#538` DCP, 4.19M KV)** | **`34.6 GiB`** model + **`12.7 GiB`** KV/node (**`-12.6 GiB/node`** vs V3.0) → **`49–66 GiB`** free w/ voice |

### Serving Profile Choice (V3.1 DCP + `#1223` Async Default)

| Profile | Core Config | Strict `json_schema` C1 | KV VRAM (4.19M) | Recommended Use |
| :--- | :--- | :---: | :---: | :--- |
| **`mistral5-nano-flare`** *(V3.1 default 24/7)* | `main` + `#1223` (`ef994bcf`) + `#538` DCP + `#556`/`#616`/`#617` + `#558` native think-off | **`113.8–118.7 tok/s`** (`20/20` RoCE PASS) | **`12.7 GiB/GPU`** | **24/7 production default**: half the KV VRAM, `+17%` Code C1, `+30%` JSON, native think-off, `0` Xids |
| **`mistral5-nano-sync-flare`** *(rollback)* | `flashinfer#574` + sync grammar | `44.5 tok/s` (`w=1`) | `25.3 GiB/GPU` | Legacy sync-grammar fallback |

---

## 🎯 Multi-Lane Quality & Lane 6 Production Collision (V3.1 Isolated Run)

| Evaluation Suite / Lane | Score / Result | Notes |
| :--- | :---: | :--- |
| **`tool-eval-bench` Hard Mode (`109` scen.)** | **`94 / 100`** (`205/218`) | Deployability `86/100` · `1.8 s` median turn · `99` pass / `7` partial / `3` fail · Hard Mode `92%` (`74/80`) |
| **Isolated Multi-Lane Composite (`v2`)** | **`0.9281`** (`0.9217` emp / `0.9429` judge) | Exclusive isolated window (zero co-hosted traffic), `grok-4.5` `T=0` judge |
| **Protocol (`tier1_protocol`) & Vision (`tier1_vision`)** | **`1.000`** / **`1.000`** | Native `#558` think-off (`rtok == 0`) & 30L Pixtral ViT over TP2 RoCE |
| **Long Context (`lane1_longctx`, 32k–80k)** | **`0.9933`** | Clean compaction handoffs and multi-hop tracking under `#538` DCP |
| **Structured JSON & Digest (`lane2_structured`)** | **`0.9732`** | Strict `json_schema` extraction + verbatim number grounding |
| **Multi-Turn Tool State (`lane3`) & Ops (`lane5`)** | **`1.000`** / **`1.000`** | Zero hallucinated metrics or unsafe remediation actions |
| **Coding (`lane4_coding`)** | **`0.700`** | Identical to baseline across 8 executable Python/Bash items |
| **Lane 6 `C=4` Production Collision** | **`100%` PASS (`41.67 s` wall)** | `1×` 64k compaction (`41.43 s`) + `2×` JSON (`8.87 s` max, was `12.88 s`) + `1×` digest (`7.09 s` TTFT), `0` errors |

Full raw tables (including 3-candidate SM121 A/B sweep, `nsys` kernel timings, `llama-benchy`, `--spec-bench`, and `c1_c4_bench`) live in **[`docs/BENCHMARKS.md`](docs/BENCHMARKS.md)**.

---

## 🏗️ Architecture & 128 GiB Memory Budget

<p align="center">
  <img src="assets/sm121-memory-architecture.svg" alt="2x DGX Spark GB10 SM121 128 GiB UMA Memory Budget and nsys Decode Bandwidth Profile" width="100%" />
</p>

### Hardware & Model Compatibility

> **Qualification Note:** All 2× GB10 NemoChonk TP2 runs are explicitly labeled **`SM121 / RoCE TP2 unqualified`** (upstream `hyperflare-recipes#513` targets SM120 PCIe).

- **Nodes & Interconnect:** 2× NVIDIA DGX Spark / ASUS Ascent GX10 (GB10 SM121, 128 GiB unified RAM / `273 GB/s` per node = `546 GB/s` aggregate) over dual-rail 200GbE ConnectX-7 RoCEv2 (`12.6 µs` avg one-shot latency = only `4.4%` of decode).
- **Model:** Official stock [`mistralai/NemoChonk-Nano-95B-A7B-Preview`](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview) (`95.19B` text / `100.16B` total, `6.7B` active, native MXFP4 512-expert MoE + MXFP8 dense/attn + BF16 GDP/latent/Pixtral ViT/`lm_head`, 1M context, `6.29 KiB/tok` KV+DSA with MTP).
- **Memory & Co-Hosting Headroom (V3.1 DCP):** Loaded model footprint is **`34.6 GiB/node`**. With Decode Context Parallelism (`hyperflare-recipes#538`) and `--memory-limit -14G --kv-cache-limit 4194304`, `4.19M` hot KV tokens (`4×` full 1M contexts) take only **`12.7 GiB/node`** (down from `25.3 GiB/node`, **-50% KV VRAM**), leaving **`49–66 GiB` `MemAvailable`** per node even while co-hosting a full live multi-service voice stack (`~15 GiB/node`). Dedicated clusters omitting `--kv-cache-limit` fit `8.39M` hot KV tokens (`25.4 GiB/node`, `8×` full 1M contexts) with `~55 GiB/node` free.

### What Makes This Recipe Tick

1. **Decode Context Parallelism (`hyperflare-recipes#538`) + SM121 Direct FP8-TC Selected Attention (`#556` + `flashinfer#616`/`#617`):** Shards Sparse MQA and MTP KV/DSA index caches across TP2 ranks (`128`-token logical pages), cutting 4.19M-token KV VRAM in half (`25.3 → 12.7 GiB/GPU`) while improving Code 1k C1 by **`+17.4%`** and 121k cold prefill by **`+6.2%`**.
2. **Async Multi-Rank Grammar Delivery (`hyperflare-inference#1223` incl. `ef994bcf`):** Setting `CUDA_DEVICE_MAX_CONNECTIONS=32` on single-GPU ranks resolves the earlier cold-prefill RoCE `two-shot` timeout (**`20/20`** alternating cold `prefill1024`/`prefill512` + mixed `C=4` PASS, **`113.8–118.7 tok/s`** strict JSON).
3. **Native Think-OFF Support (`hyperflare-recipes#558`):** Prefills `[THINK][/THINK]` directly in `chat_template.jinja` on `enable_thinking=false` or `reasoning_effort="none"` (`reasoning_tokens == 0` baked into the exported core — no `FLARE_CHAT_TEMPLATE_OVERRIDE` required).
4. **In-RAM Prefix Cache Only (`NVIDIA/hyperflare-inference#740`):** Disk prefix caching (`--prefix-cache-disk`) stays disabled to avoid concurrent NVMe restore Xids on GB10; in-RAM 4.19M KV prefix hits deliver **`82.5 ms`** 64k restores (`15 ms` 121k stream TTFT) with **`0` GPU Xids**.

---

## 🚀 Quick Start

Full build, node sync, export, and systemd details live in **[`docs/BUILD.md`](docs/BUILD.md)** (and agent-ready instructions in **[`AGENTS.md`](AGENTS.md)**):

```bash
# 1. Build stack on Rank 0 and tar-sync tree + .venv + /opt/flare/bin/flare-mistral5-eval to Rank 1
git clone https://github.com/nepenth/mistral-5-nano-dgx-spark.git
cd mistral-5-nano-dgx-spark
./scripts/build-stack.sh

# 2. Export TP2 RoCE core (after Rank 1 joins rendezvous on <WORKER_HOST>)
RENDEZVOUS=192.168.100.10:29510 ./scripts/export-core.sh

# 3. Install hardened think-off template & sanitized systemd units (or deploy via nepenth/llm-switch)
sudo install -o root -g flare -m 0644 templates/mistral5-thinkoff.jinja /opt/flare/templates/mistral5-thinkoff.jinja
# Using https://github.com/nepenth/llm-switch (resumes co-hosted voice stack automatically via COHOSTED_SERVICES=1):
# llm-switch validate mistral5-nano-flare && llm-switch switch mistral5-nano-flare

# 4. Verify think-off, constrained JSON, C1-C4 throughput, and mixed ITL p95
python3 benchmarks/check_think_off.py --base-url http://127.0.0.1:8000/v1 --model spark-llm
python3 benchmarks/bench_constrained_json.py --base-url http://127.0.0.1:8000 --model spark-llm
python3 benchmarks/c1_c4_bench.py http://127.0.0.1:8000/v1/chat/completions spark-llm --thinking on --reasoning-effort low
python3 benchmarks/mixed_itl_bench.py --url http://127.0.0.1:8000/v1 --model spark-llm --prefill-words 15000
```

---

## 🤝 Upstream Contributions & PR Ledger

<p align="center">
  <img src="assets/upstream-pr-status.svg" alt="Upstream Contributions and PR Ledger Status for Mistral 5 Nano V3.1 Stack as of 2026-12-20" width="100%" />
</p>

Verified upstream PR and issue statuses as of **2026-12-20**:

| Upstream PR / Issue | Status | What It Contributes |
| :--- | :---: | :--- |
| [`local-inference-lab/hyperflare-recipes#558`](https://github.com/local-inference-lab/hyperflare-recipes/pull/558) | 🎉 **Merged** *(2026-12-20)* | Native `enable_thinking=false` and `reasoning_effort="none"` `[THINK][/THINK]` prefill + `minimal`/`medium` mapping in Mistral 5 `chat_template.jinja` (`14/14` tests, eliminates `FLARE_CHAT_TEMPLATE_OVERRIDE`) |
| [`local-inference-lab/hyperflare-recipes#538`](https://github.com/local-inference-lab/hyperflare-recipes/pull/538) | 🎉 **Merged** *(2026-12-20)* | TP2/TP4 Decode Context Parallelism (DCP) with Vision & MTP (`-50%` KV VRAM, `+17.4%` Code C1) |
| [`local-inference-lab/hyperflare-recipes#556`](https://github.com/local-inference-lab/hyperflare-recipes/pull/556) | 🎉 **Merged** *(2026-12-20)* | Autotune direct selected-attention tactics at `>=64` CTAs below `split_row_limit` |
| [`local-inference-lab/flashinfer#616`](https://github.com/local-inference-lab/flashinfer/pull/616) | 🎉 **Merged** *(2026-12-20)* | Explicit direct override in `launch_sparse_paged_gqa` |
| [`local-inference-lab/flashinfer#617`](https://github.com/local-inference-lab/flashinfer/pull/617) | 🎉 **Merged** *(2026-12-19)* | SM121 wide NVFP4 and BF16 LM-head defaults |
| [`NVIDIA/hyperflare-inference#1255`](https://github.com/NVIDIA/hyperflare-inference/pull/1255) | 🎉 **Merged** *(2026-12-19)* | Size local GPU filter per host for multi-host deployment selection |
| [`local-inference-lab/hyperflare-recipes#513`](https://github.com/local-inference-lab/hyperflare-recipes/pull/513) | 🎉 **Merged** | Initial Mistral 5 NemoChonk Nano recipe (contributed multi-host TP2 RoCE feedback & SM121 benchmarks) |
| [`NVIDIA/hyperflare-inference#1223`](https://github.com/NVIDIA/hyperflare-inference/pull/1223) | ✅ **Ready To Merge** | Multi-rank TP & multi-host RoCE async `Execution.grammar_delivery` + `CUDA_DEVICE_MAX_CONNECTIONS=32` (`20/20` RoCE stress PASS, `113.8–118.7 tok/s` strict JSON) |
| [`NVIDIA/hyperflare-inference#1190`](https://github.com/NVIDIA/hyperflare-inference/pull/1190) | ✅ **Ready To Merge** | Allow `PromptRawText` on speech-only cores & size `audio_input` `max_body_bytes` |
| [`NVIDIA/hyperflare-inference#880`](https://github.com/NVIDIA/hyperflare-inference/pull/880) | ✅ **Ready To Merge** | Symmetric `thinking`/`enable_thinking` normalization (`8/8` probes + `/tokenize` parity) |
| [`NVIDIA/hyperflare-inference#1163`](https://github.com/NVIDIA/hyperflare-inference/pull/1163) | ✅ **Ready To Merge** | Skip redundant pass-1 render & reuse shared prefix in `/v1/decisions` |
| [`NVIDIA/hyperflare-inference#740`](https://github.com/NVIDIA/hyperflare-inference/issues/740) *(Issue)* | 🔬 **Open (Tracked)** | Concurrent NVMe `--prefix-cache-disk` restore Xid 13/32/69 under multi-host RoCE; V3.1 runs in-RAM 4.19M DCP KV cleanly (`0` Xids) |

- **Full PR stack & local patch provenance:** see [`patches/README.md`](patches/README.md) and [`docs/BUILD.md`](docs/BUILD.md).
- **Cluster switching & co-hosted voice coordination:** [`nepenth/llm-switch`](https://github.com/nepenth/llm-switch) with [`profiles/mistral5-nano-flare.conf`](profiles/mistral5-nano-flare.conf) (`COHOSTED_SERVICES=1`).

## License

MIT — see [`LICENSE`](LICENSE).
