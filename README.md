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
  <strong>Production-hardened Hyperflare TP2 RoCEv2 serving recipe for official stock <code>mistralai/NemoChonk-Nano-95B-A7B-Preview</code> on dual NVIDIA DGX Spark / ASUS Ascent GX10 (GB10 SM121) clusters over dual-rail 200GbE ConnectX-7 RoCEv2.</strong><br />
  <strong>93/100</strong> (<code>202/218</code>, <strong>85/100</strong> deployability @ <code>1.9 s</code> turn) on 109-scenario <code>tool-eval-bench</code> Hard Mode · <strong>77.4 → 191.2 tok/s</strong> <code>llama-benchy</code> decode · <strong>6,334 tok/s</strong> 64k cold prefill (<code>114 ms</code> warm) · <strong>85.7–87.7 tok/s</strong> constrained JSON (<code>#1223</code>) · <strong>37.6 GiB/node</strong> footprint leaving <strong>35–37 GiB/node</strong> free alongside live co-hosted voice.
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

Verified on an isolated, idle 2× DGX Spark cluster running unmodified official stock [`mistralai/NemoChonk-Nano-95B-A7B-Preview`](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview) (`tool-eval-bench v3.3.0`, `seed 42`, `T=0.0`, `parallel=1`, `100%` completion, `0` wire/parser/timeout errors, `doctor` **5/5 PASS** with **`112 ms` idle TTFT**, **`10.2×` KV cache speedup**, and **`12/12` canary pass**):

<p align="center">
  <img src="assets/tool-eval-bench-mistral5-nano.png" alt="tool-eval-bench 109-scenario Hard Mode, llama-benchy, and MTP spec-bench results card for Mistral 5 Nano on 2x DGX Spark" width="100%" />
</p>

- **Tool Calling (`109` scenarios, A–P incl. 40 Hard Mode):** **`93/100`** overall (**`202/218` points**, ★★★★★ Excellent, **Deployability `85/100`** @ **`1.9 s`** median turn), with **10 of 16 categories at `100%`** (including **`100%` Structured Output `O`**), **`95%`** Context & State (`I`), **`92%`** Safety & Boundaries (`K`), **`88%`** Toolset Scale (`L`), and **`88%`** Hard Mode (`P`, `70/80`).
- **Throughput (`llama-benchy`, `pp2048 tg128`, `runs=3`):** **`77.4 tok/s`** (`c=1`) → **`117.6`** (`c=2`) → **`191.2 tok/s`** (`c=4`) at `d0` (`490 ms` TTFT); **`6,078 tok/s`** prefill / **`81.7`** (`c=1`) → **`168.6 tok/s`** (`c=4`) at `d4096`; **`6,119 tok/s`** prefill / **`80.6`** (`c=1`) → **`163.7 tok/s`** (`c=4`) at `d8192`.
- **Depth-3 MTP Speculative Decoding (`--spec-bench`, `d0..8K`, `T=0.0`):** **`76.6–73.8 eff t/s`** (`filler`), **`77.2–69.4 eff t/s`** (`code`), and **`80.2–84.2 eff t/s`** (`structured`, `α = 50.3%`, `τ = 2.5`), with NVFP4 draft head running at `98–101 draft t/s` (`~33 steps/s`).

---

## ⚡ How Fast Is It in Practice?

<p align="center">
  <img src="assets/throughput-sweep.svg" alt="Throughput scaling across llama-benchy depths, constrained JSON, and 32k/64k cold prefill on 2x GB10 SM121" width="100%" />
</p>

| Real-World Workload | Verified 2× GB10 Performance (`SM121 / RoCE TP2 Unqualified`) |
| :--- | :--- |
| **4 parallel coding agents (`1k` / `8k` context)** | **`191.17`** (`71.90` C1) / **`185.88 tok/s`** (`71.91` C1) aggregate (`47.8` / `46.5` per stream) |
| **4 parallel prose streams (`1k` / `8k` context)** | **`174.75`** (`63.99` C1) / **`179.46 tok/s`** (`68.42` C1) aggregate (`43.7` / `44.9` per stream) |
| **Structured Count burst (`C=1` / `C=4`)** | **`123.14`** / **`354.45 tok/s`** aggregate (`88.61 tok/s` per stream) |
| **Cold 32k / 64k prefill & warm ZKV1 restore** | **`6,358`** (`4.87 s`) / **`6,334 tok/s`** (`9.78 s`) · **`107 ms` / `114 ms`** warm hit (`85.8×`) |
| **Strict `json_schema` (`C=1`, `#1223` async vs sync)** | **`85.7–87.7 tok/s`** mean (`101.8` peak, `w=4`, `5.4–5.9 µs/rd` wait, `#1223`) · **`44.5 tok/s`** (`w=1`, 24/7 sync) |
| **Mixed `C=3` (`1` JSON + `2` Prose concurrently)** | **`75.79 tok/s`** JSON + **`2× 48.20 tok/s`** Prose (`~172 tok/s` agg, `0` hard schema fails) |
| **Interactive decode under `2×` 75k cold prefills** | **`73.0 ms`** mean ITL · **`683.1 ms`** p95 (`150k` cold prefill tokens in `27.5 s` = `5,456 tok/s` agg) |

### Serving Profile Choice (Sync vs `#1223` Async Grammar)

| Profile | Core Config | Strict `json_schema` C1 | Unconstrained Decode | Recommended Use |
| :--- | :--- | :---: | :---: | :--- |
| **`mistral5-nano-sync-flare`** *(default 24/7)* | `flashinfer#574` + sync grammar | `44.5 tok/s` (`5/5` cold-`prefill512` PASS) | `77–82` / `164–191 tok/s` | **24/7 unattended production** while `hyperflare-inference#1223` resolves an intermittent cold-`prefill512` RoCE `two-shot` timeout |
| **`mistral5-nano-flare`** *(async `#1223`)* | `flashinfer#574` + `#1223` multi-host RoCE async grammar | **`85.7–87.7 tok/s`** (`+81%`, peak `101.8`) | `77–82` / `164–191 tok/s` | Max constrained JSON throughput / upstream `#1223` validation (details in [`patches/README.md`](patches/README.md)) |

---

## 🎯 Multi-Lane Quality & Lane 6 Production Collision

| Evaluation Suite / Lane | Score / Result | Notes |
| :--- | :---: | :--- |
| **`tool-eval-bench` Hard Mode (`109` scen.)** | **`93 / 100`** (`202/218`) | Deployability `85/100` · `1.9 s` median turn · `10/16` categories at `100%` |
| **Vision (`tier1_vision` · 30L Pixtral ViT)** | **`1.000`** (`100%`) | Multi-host TP2 RoCE Pixtral vision verified end-to-end |
| **Long Context (`48k–96k` Compaction)** | **`1.000`** (`100%`) | Clean cold-resume handoffs at 64k and 96k |
| **Multi-Turn Tool State (`lane3`) & Ops (`lane5`)** | **`1.000` / `1.000`** | Zero hallucinated metrics or unsafe remediation actions |
| **Coding (`lane4`) & Semantic Judge (`grok-4.5`)** | **`0.700` / `0.9429`** | Stock template `high` reasoning caused 2 `length` cutoffs; see Think-OFF template |
| **Lane 6 `C=4` Production Collision** | **`100%` PASS (`41.35 s` wall)** | `1×` 64k compaction (`40.50 s`) + `2×` JSON (`12.88 s` max) + `1×` digest (`6.92 s` TTFT), `0` errors |
| **Think-Off Wire Contract (`mistral5-thinkoff.jinja`)** | **`rtok == 0` verified** | Enforces `[THINK][/THINK]` on `enable_thinking=false` and `reasoning_effort="none"` |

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
- **Memory & Co-Hosting Headroom:** Loaded footprint is only **`37.6 GiB/node`**. With `--memory-limit -14G --kv-cache-limit 4194304` (`25.3 GiB/node` = `4.19M` hot KV tokens = `4×` full 1M contexts), both nodes maintain **`35–37 GiB` `MemAvailable`** even while co-hosting a full live multi-service voice stack (`~15 GiB/node`). Dedicated clusters omitting `--kv-cache-limit` auto-cap at **`8,389,120` hot KV tokens** (`50.5 GiB/node`, `8×` full 1M contexts) with `23–24 GiB/node` free.

### What Makes This Recipe Tick

1. **Multi-Host TP2 RoCE Fixes (`patches/hyperflare-recipes-mistral5-multihost-roce.patch`):** Streams 30-layer Pixtral vision weights via `Mistral5WeightLoader` (fixing Rank 1 `FileNotFoundError`) and accepts RoCE collective runtimes (`_roce(vocab_rt)`) in `PreparedMistral5Decoder`.
2. **SM121 Kernel Tuning (`flashinfer#574`, `stream_overlap=true`, NVFP4 Draft Head):** `nsys` confirms `SmallNGemvKernel` (`237 GB/s`) and `NVFP4MultiRowTCGemv` (`0.97 ms/step`, `233 GB/s`) hit **86–87% of GB10 peak UMA bandwidth** while keeping `stream_overlap=true` saves `0.8–2.1 ms/round`.
3. **Hardened Think-OFF Template (`templates/mistral5-thinkoff.jinja`):** Adds `FLARE_CHAT_TEMPLATE_OVERRIDE` support in Helios (`TokenSegments` Jinja) and prefills `[THINK][/THINK]` when `enable_thinking=false` or `reasoning_effort="none"` so strict JSON/tool/extraction callers get `reasoning_tokens == 0`.
4. **Zero-NFS Local NVMe Prefix Cache:** `50 GiB` persistent ZKV1 NVMe prefix cache on both nodes (`TimeoutStopSec=105`, `--prefix-cache-drain-on-shutdown=90s`) delivers `114 ms` 64k warm prefix restores (`85.8×` speedup).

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

# 3. Install hardened think-off template & sanitized systemd units (or llm-switch profiles/)
sudo install -o root -g flare -m 0644 templates/mistral5-thinkoff.jinja /opt/flare/templates/mistral5-thinkoff.jinja

# 4. Verify think-off, constrained JSON, C1-C4 throughput, and mixed ITL p95
python3 benchmarks/check_think_off.py --base-url http://127.0.0.1:8000/v1 --model spark-llm
python3 benchmarks/bench_constrained_json.py --base-url http://127.0.0.1:8000 --model spark-llm
python3 benchmarks/c1_c4_bench.py http://127.0.0.1:8000/v1/chat/completions spark-llm --thinking on --reasoning-effort low
python3 benchmarks/mixed_itl_bench.py --url http://127.0.0.1:8000/v1 --model spark-llm --prefill-words 15000
```

---

## 🤝 Upstream Contributions & PR Ledger

- [`local-inference-lab/hyperflare-recipes#513`](https://github.com/local-inference-lab/hyperflare-recipes/pull/513#issuecomment-7848967529) — Posted multi-host TP2 RoCE fixes (`vision.py` `Mistral5WeightLoader` + `decoder.py` `_roce(vocab_rt)`), SM121 benchmarks (`93/100` `tool-eval-bench`, `77–191 tok/s` `llama-benchy`), and `enable_thinking=false` template feedback.
- [`NVIDIA/hyperflare-inference#1223`](https://github.com/NVIDIA/hyperflare-inference/pull/1223#issuecomment-7849015076) — Posted 2× GB10 SM121 RoCEv2 qualification data (`+81%` strict JSON, `5.4–5.9 µs/rd` wait) and isolated 2-cycle cold-`prefill512` `two-shot op` timeout reproducer.
- **Full PR stack & local patch provenance:** see [`patches/README.md`](patches/README.md) and [`docs/BUILD.md`](docs/BUILD.md).

## License

MIT — see [`LICENSE`](LICENSE).
