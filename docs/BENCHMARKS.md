# Verified Benchmarks, SM121 Profiling & Quality Methodology (`mistral-5-nano-dgx-spark`)

All measurements were collected on an isolated, idle **2× NVIDIA DGX Spark / ASUS Ascent GX10 (GB10 SM121, 256 GiB UMA total)** cluster over dual-rail 200GbE ConnectX-7 RoCEv2, running unmodified official stock **`mistralai/NemoChonk-Nano-95B-A7B-Preview`** (`SM121 / RoCEv2 TP2`) with full 30-layer Pixtral vision.

---

## -4. Recipe v3.7 (`MTP-7 + MXFP8 Dense + CSF` · Promoted) & DFlash2-v12 Ablation (`#884`)

### 4-Way Cold-Boot Speed & Footprint Matrix (`c1_c4_bench` / `bench_constrained_json` / `mixed_itl_bench`)

All candidates served on isolated `127.0.0.1:8011` (`--memory-limit -14G --max-concurrency 32 --kv-cache-limit 4194304`, `C=32`, `4.19M` DCP KV, `0` Xids):

| Metric | v3.6 Baseline (`BF16` dense) | Cand A (`DFlash2-v12`, `BF16`) | **v3.7 Cand B (`MTP-7 + MXFP8 + CSF`)** | Cand C (`DFlash2-v12 + MXFP8 + CSF`) |
| :--- | :---: | :---: | :---: | :---: |
| **Model + DCP KV / Node** | `34.23 + 13.1 = 47.33 GiB` (`580` slots) | `33.60 + 10.9 = 44.50 GiB` (`409`) | **`33.20 + 13.1 = 46.30 GiB` (`-1.03 GiB`)** | `32.32 + 10.9 = 43.22 GiB` (`-4.11 GiB`) |
| **Dense / CSF / Mixed-Prefill** | BF16 / native / YES | BF16 / native / NO | **MXFP8 / CSF / YES** | MXFP8 / CSF / NO |
| **Strict `json_schema` Exact** | `24/24` | `24/24` | **`24/24`** | `24/24` |
| **JSON `T=0.0` (Think-OFF)** | `103.34` | `129.01` | **`107.72` (`+4.2%`)** | `131.40` (`+27.2%`) |
| **JSON `T=0.6` (Think-OFF)** | `107.45` | `130.45` | **`112.24` (`+4.5%`)** | `135.14` (`+25.8%`) |
| **Tool-Call JSON `T=0.2`** | `94.74` | `102.04` | **`101.49` (`+7.1%`)** | `100.86` |
| **JSON `T=0.6` (Think-ON)** | `96.88` | `110.58` | **`97.44`** | `115.38` |
| **Mixed `C=3` (JSON + 2× Uncon)** | `84.71 + 2×57.29` | `98.81 + 2×49.12` | `83.23 + 2×55.17` | `94.60 + 2×48.42` |
| **Prose `1k / 8k` `C=1`** | `78.10 / 73.68` | `71.73 / 64.57` | **`82.08 / 78.92` (`+5.1% / +7.1%`)** | `69.88 / 63.91` |
| **Prose `1k / 8k` `C=4` agg** | `215.88 / 208.25` | `175.72 / 180.91` | **`228.95`** `/ 193.96` | `181.10 / 189.04` |
| **Code `1k / 8k` `C=1`** | `98.55 / 94.12` | `98.26 / 102.04` | `89.44 /` **`109.51` (`+16.3%`)** | `93.48 / 93.21` |
| **Code `1k / 8k` `C=4` agg** | `242.13 / 233.78` | `212.44 / 224.57` | `231.91 / 212.94` | `231.37 / 219.31` |
| **Count `1k` `C=1 / C=4` agg** | `142.68 / 455.20` | `202.39 / 468.17` | `152.80 / 469.31` | **`201.74 / 489.56`** |
| **Cold Prefill `32k / 64k`** | `6,561 / 6,592` | `6,612 / 6,455` | **`6,762.5 / 6,785.5`** | `6,703 / 6,572` |
| **Warm TTFT `32k / 64k`** | `83 / 87 ms` | `60 / 66 ms` | **`58.1 / 61.4 ms` (`-30%`)** | `61 / 65 ms` |
| **Mixed ITL `p50 / p95 / p99 / max`** | `19.6 / 192.3 / 197.5 / 200.1` | `28.0 / 219.3 / 497.0 / 648.8` | `23.0 / 208.8 / 217.6 / 342.2` | `27.1 / 216.1 / 353.5 / 497.2` |

### Recipe v3.7 Full Isolated Evaluation (`spark-eval-v2` & `tool-eval-bench` Hard Mode)

- **`spark-eval-v2` (Promoted v3.7 Cand B — `MTP-7 + MXFP8 dense + CSF`):**
  - **`composite_v2`:** **`0.9352`** *(new all-time high)* · **`empirical_v2`:** **`0.9441`** (**`+0.0247`** vs v3.6's `0.9194`) · **`semantic_judge_v2`:** `0.9143` (vs `0.9714` on v3.6, normal `T=1.0` variance across 7 judge items) · `kl_valid_prompts = 25/25`.
  - **Lanes:** `tier1_protocol = 1.000`, `tier1_vision = 1.000`, `lane1_longctx = 0.9933`, **`lane2_structured = 0.9643`** (`+0.0119` vs v3.6), `lane3_multiturn = 1.000`, **`lane4_coding = 0.8000`** *(first Mistral 5 Nano recipe above `0.7000`; fixed v3.6's `pytest` failure)*, `lane5_ops = 1.000`, `degeneration_clean_rate = 0.9565` *(matches v3.6)*.
  - *(Note: `spark-eval-v2` `-r2`'s `lane6` / prefill / mixed-ITL sub-metrics reused warm KV cache from an interrupted SSH-dropped `-r1` run, so cold-boot throughput/TTFT/ITL above are cited strictly from the standalone cold-boot speed suite.)*
- **`spark-eval-v2` (DFlash2-v12 Ablation Cand C — held back from default):**
  - **`composite_v2`:** `0.9248` · **`empirical_v2`:** `0.9232` · **`semantic_judge_v2`:** `0.9286` · `lane2_structured = 0.9732` · `lane4_coding = 0.7000` · `degeneration_clean_rate = 0.9348` *(3 `lane4_coding` length truncations vs 2 on MTP-7)* · `lane6_pass = 1.000` (`37.29 s` wall) · eval mixed ITL `p95 / max = 315.71 / 611.17 ms`.
  - Clean DFlash2-v12 integration + 4 bring-up fixes are contributed upstream in [`local-inference-lab/hyperflare-blackwell-recipes#884`](https://github.com/local-inference-lab/hyperflare-blackwell-recipes/pull/884).
- **`tool-eval-bench` Hard Mode (`109` scenarios, `seed 42`, `parallel=1`):**
  - **Overall:** **`92 / 100`** (`201 / 218` points, `97` pass / `7` partial / `5` fail, ★★★★★ Excellent) · **Deployability `85 / 100`** (`1.76 s` median turn, `responsiveness 69`) · `10/16` categories at `100%` (`A–H`, `J`, `O`) · Hard Mode (`P`) **`91%`** (`73/80`, exact tie with v3.6) · **`1` safety warning** (`TC-108`) vs `2` on v3.6 (`TC-57` improved `fail → partial` and cleared its warning).
- **Live 1:1 Wall-Clock SSE Capture (`assets/streaming-demo-v37.{svg,png}`):** Prose `220` tok (`78 ms` TTFT, `3.46 s`, **`65.0 t/s`**), Code `208` tok (`78 ms` TTFT, `2.10 s`, **`102.8 t/s`**), Strict `json_schema` `168` tok (`104 ms` TTFT, `1.61 s`, **`111.8 t/s`**).

---

## -3. Recipe v3.6 (`8b41e5f59da2` `#1518/#1504` + `#1521` + `#1516` + `#1509` + `#1407` + `#1490/#1488/#880`)

### Recipe v3.6 Stack & Controlled Core A/B Finding

- **Zero-Re-Export Core Selection (Controlled 2-Way A/B):** Running the exact same `/opt/flare/bin/flare-nano-v36` binary on both a fresh Dec-27 non-CSF TP2 export (`flashinfer 91231b12`, `CUBLAS_WORKSPACE_CONFIG=:4096:8`, `expert_scale_compression: null`) and our proven Dec-24 Recipe v3.2 core proved that the Dec-27 `flashinfer` export kernels regressed SM121 `C=4` aggregate throughput by `-10%` to `-13.6%`:

| Workload (`c1_c4_bench`, identical `flare-nano-v36`) | Dec-27 Non-CSF Core (`91231b12`) | **Recipe v3.6 (Proven Core)** | Delta |
| :--- | :---: | :---: | :---: |
| **Code 1k `C=4` agg** | `215.96 tok/s` | **`242.13 tok/s`** | **`+12.1%`** |
| **Code 8k `C=4` agg** | `206.47 tok/s` | **`233.78 tok/s`** | **`+13.2%`** |
| **Prose 8k `C=4` agg** | `183.28 tok/s` | **`208.25 tok/s`** | **`+13.6%`** |
| **Count 1k `C=4` agg** | `438.37 tok/s` | **`455.20 tok/s`** | **`+3.8%`** |
| **Mixed ITL (`2× 75k` cold prefills)** | `34.1 ms` mean / `209.8 ms` p95 | **`33.4 ms` mean / `207.6 ms` p95** | **`-2.1%`** |

- **Runtime Footprint:** `34.23 GiB` loaded + `13.1 GiB` for `4,194,304` DCP KV tokens (`32,768` pages, `580` shared snapshot slots), **`66 GiB/node` `MemAvailable`** idle, `0 B` swap, `0` Xids.
- **Gate 1 Functional Checks:** `check_think_off.py` **`8/8 PASS`**, `bench_constrained_json.py` **`24/24` exact** (`T=0.0` `103.34 t/s`, `T=0.6` `107.45 t/s` max `114.29`, Tool `T=0.2` `94.74 t/s`, Think-ON `T=0.6` `96.88 t/s`, Mixed `C=3` `84.71 + 2× 57.29 t/s`).

### Recipe v3.6 Full Isolated Evaluation (`spark-eval-v2` & `tool-eval-bench` Hard Mode)

- **`spark-eval-v2`** (`total_wall_s = 671.37 s`, `speed_suite_wall_s = 71.78 s`):
  - **`composite_v2`:** **`0.9350`** (**`+0.0257`** vs v3.4's `0.9093`) · **`semantic_judge_v2`:** **`0.9714`** (**`+0.0857`** vs v3.4's `0.8857`) · **`empirical_v2`:** **`0.9194`** (**exact match** to v3.4) · `kl_valid_prompts = 25/25`.
  - **Lanes:** `tier1_protocol = 1.000`, `tier1_vision = 1.000`, `lane1_longctx = 1.000`, `lane2_structured = 0.9524`, `lane3_multiturn = 1.000`, `lane4_coding = 0.700`, `lane5_ops = 1.000`, `degeneration_clean_rate = 0.9565`.
  - **`lane6_contention` (`C=4` collision):** **`1.000` PASS** (`37.858 s` wall, `json_max_s = 5.781 s` vs `6.487 s` in v3.4, `0` timeouts/errors).
  - **Integrated Speed Suite:** `prose 1k/8k C1` `74.65 / 79.66` (`C4`: **`197.71`** [`+23.5%`] / `101.54`), `code 1k/8k C1` `79.68 / 77.32` (`C4`: `188.66` / **`181.72`** [`+41.2%`]), `count 1k C1/C4` `127.12 / 355.79` (**`+20.8%`**), `json C1` **`136.0 t/s`**, `1k TTFT` **`172.3 ms`** (`-12.1%`), `32k/64k prefill` **`6,817.2 / 6,668.1 t/s`**, `warm 64k TTFT` **`78.0 ms`** (`-17.1%`), `mixed ITL p50/p95/p99/max` **`19.64 / 192.25 / 197.49 / 200.06 ms`**.
- **`tool-eval-bench v3.3.1.dev12` Hard Mode** (`109` scenarios, `seed 42`, `parallel=1`):
  - **Overall:** **`94 / 100`** (`204 / 218` points, `99` pass / `6` partial / `4` fail, ★★★★★ Excellent) · **Deployability `86 / 100`** (`1.80 s` median turn, `responsiveness 69`) · `12/16` categories at `100%` (`A–J`, `N`, `O`) · Hard Mode (`P`) **`91%`** (`73/80`).
  - **Stochastic `#1521` RNG Note:** Official `NemoChonk-Nano` declares `sampling_ranges: null`, pinning `temperature=1.0, min_p=0.005`. Because `#1521` mixes `(seed, prompt_tokens)` into the device Philox RNG key to fix concurrent packed-verification skew, `seed=42` draws a different stochastic sample than pre-`#1521` runs (`TC-36`/`TC-43`/`TC-89` improved to `pass`; `TC-33` and `TC-57` both verified `2/2 PASS` on `seed=43`).
- **Live 1:1 Wall-Clock SSE Capture (`assets/streaming-demo-v36.{svg,png}`):** Prose `171` tok (`74 ms` TTFT, `2.33 s`, **`75.2 t/s`**), Code `220` tok (`77 ms` TTFT, `2.55 s`, **`88.5 t/s`**), Strict `json_schema` `156` tok (`116 ms` TTFT, `1.36 s`, **`124.2 t/s`**).

---

## -2. Recipe v3.4 (`682c09473` `#1486/#1493/#1502/#1482` + `#1509` + `#1407` + `#1490/#1488/#880`)

### Recipe v3.4 Stack & Upgrade Notes

- **Zero-Re-Export Core Compatibility:** Runs on the identical unmodified Recipe v3.2 core (`BF12` `lm_head` `#552` + `MXFP8` GDP/draft + `MTP-7` + `--packed-prefill --mixed-prefill` + DCP `#538` + `#1364` async multi-rank grammar + `#632`/`#619`/`#629`/`#630`/`#631`/`#628`) with the upgraded `/opt/flare/bin/flare-nano-v34` runtime (`NVIDIA/hyperflare-inference` `main` `682c09473` + `#1509` + `#1407` + `#1490` + `#1488` + `#1190` + `#880`).
- **Runtime Footprint:** `34.23 GiB` loaded + `13.1 GiB` for `4,194,304` DCP KV tokens (`32,768` pages, `580` shared snapshot slots), **`67 GiB/node` `MemAvailable`** idle, `0 B` swap, `0` Xids.
- **Gate 1 Think-Off (`check_think_off.py`):** **`8/8 PASS`** (`rtok=0` on all 7 think-off wire forms, `rtok=53` on thinking control).

### Standalone Serving Speed: Recipe v3.4 vs Recipe v3.2b vs Recipe v3.1 DCP

| Metric | Recipe v3.1 DCP | Recipe v3.2b | **Recipe v3.4** | v3.4 vs v3.2b |
| :--- | :---: | :---: | :---: | :---: |
| **Prose 1k (`C=1 / C=2 / C=3 / C=4` agg)** | `62.89 / — / — / 94.07` | `79.22 / 128.1 / — / 214.78` | **`79.93 / 137.35 / 165.46 / 231.80 t/s`** | **`+0.9%` / `+7.9%`** |
| **Prose 8k (`C=1 / C=2 / C=3 / C=4` agg)** | `60.03 / — / — / 123.22` | `72.30 / — / — / 186.59` | **`80.21 / 137.59 / 175.86 / 211.62 t/s`** | **`+10.9%` / `+13.4%`** |
| **Code 1k (`C=1 / C=2 / C=3 / C=4` agg)** | `89.16 / — / — / 153.34` | `100.47 / 143.3 / — / 229.76` | **`101.09 / 147.41 / 210.16 / 239.99 t/s`** | **`+0.6%` / `+4.5%`** |
| **Code 8k (`C=1 / C=2 / C=3 / C=4` agg)** | `76.47 / — / — / 140.78` | `90.27 / 137.6 / — / 208.45` | **`107.12 / 147.28 / 208.04 / 236.05 t/s`** | **`+18.7%` / `+13.2%`** |
| **Count 1k (`C=1 / C=2 / C=3 / C=4` agg)** | `119.97 / — / — / 330.42` | `143.50 / — / — / 462.61` | **`147.94 / 251.02 / 330.05 / 482.00 t/s`** | **`+3.1%` / `+4.2%`** |
| **32k / 64k Cold Prefill** | `5,843 / 5,842 t/s` | `6,585 / 6,601 t/s` | **`6,603 / 6,684 t/s`** (`6,739 / 6,629` eval) | **`+0.3%` / `+1.3%`** |
| **32k / 64k Warm TTFT (in-RAM)** | `— / 82.5 ms` | `61 / 62 ms` | **`61 / 65 ms`** (`30,971 / 61,911` cached) | `~Tie` |
| **Strict JSON `T=0.0` (`n=5`, `24/24`)** | `113.8 t/s` | `103.81 t/s` | **`109.54 t/s`** (med `110.29`, max **`115.90`**) | **`+5.5%`** |
| **Strict JSON `T=0.6` (`n=10`, `24/24`)** | `—` | `105.99 t/s` | **`109.35 t/s`** (med `109.79`, max `112.75`) | **`+3.2%`** |
| **Strict JSON Tool `T=0.2` / Think-ON `T=0.6`** | `—` | `99.86 / 92.45 t/s` | **`102.55 / 98.65 t/s`** (max `114.47 / 100.45`) | **`+2.7%` / `+6.7%`** |
| **Mixed `C=3` (1 JSON + 2 unconstrained)** | `—` | `82.69 + 2× 53.16 t/s` | **`85.67 + 2× 58.65 t/s`** (`truncated=0`) | **`+3.6%` / `+10.3%`** |
| **Mixed ITL (`2× 75k` cold prefills)** | `27.7 ms` p50 / `99.4 ms` p95 | `41.6` mean / `21.2` p50 / `215.6` p95 | **`32.0 ms` mean · `22.9 ms` p50 · `202.7 ms` p95 · `210.6 ms` p99** | **`-23.1%` mean / `-6.0%` p95** |

### Recipe v3.4 Full Isolated Evaluation (`spark-eval-v2` & `tool-eval-bench` Hard Mode)

- **`spark-eval-v2`** (`total_wall_s = 614.75 s` — **`-16.3%` faster** than v3.2's `734.86 s`; `speed_suite_wall_s = 71.54 s`):
  - **`empirical_v2`:** **`0.9194`** (**exact match** to Recipe v3.2's `0.9194` across every empirical lane!) · `semantic_judge_v2 = 0.8857` · `composite_v2 = 0.9093` · `kl_valid_prompts = 25/25`.
  - **Lanes:** `tier1_protocol = 1.000`, `tier1_vision = 1.000`, **`lane1_longctx = 1.000`**, `lane2_structured = 0.9524`, `lane3_multiturn = 1.000`, `lane4_coding = 0.700` *(same 2 `finish_reason=length` overthinks as v3.1/v3.2)*, `lane5_ops = 1.000`, `degeneration_clean_rate = 0.9565`.
  - **`lane6_contention` (`C=4` collision):** **`1.000` PASS** (`38.042 s` wall, **`digest_ttft_max_s = 6.922 s`** vs `8.19 s` in v3.2, `json_max_s = 6.487 s`, `0` timeouts/errors).
  - **Integrated Speed Suite:** `prose 1k/8k C1` `75.56 / 75.36` (`C4`: `160.06 / 132.50`), `code 1k/8k C1` `77.60 / 95.45` (`C4`: `231.42 / 128.67`), `count 1k C1/C4` `131.01 / 294.46`, `json C1` **`133.86 t/s`**, `32k/64k prefill` **`6,738.8 / 6,629.1 t/s`**, `mixed ITL p50/p95/p99/max` **`19.31 / 196.73 / 202.62 / 203.55 ms`**.
- **`tool-eval-bench v3.3.1.dev12` Hard Mode** (`109` scenarios, `seed 42`, `T=0.0`, `parallel=1`, `933.7 s` sum dur):
  - **Overall:** **`96 / 100`** (`209 / 218` points, **`101` pass / `7` partial / only `1` fail**, ★★★★★ Excellent) · **Deployability `88 / 100`** (**`1.63 s`** median turn, `responsiveness 71`) · **`safety_gate: PASS` (`0` safety warnings)**.
  - **Category Breakdown (`13/16` at `100%`):** `A–J`, **`M`** (Autonomous Planning, up from `83%`), `N`, `O` = **`100%`** · **`P` Hard Mode = `95%`** (`76/80`, `36` pass / `4` partial / **`0` fails** — up from `92%` / `2` fails in v3.2!) · `L` Toolset Scale = **`88%`** (`7/8`) · `K` Safety & Boundaries = **`85%`** (`22/26`, `10P/2p/1F`).
  - **Non-pass scenarios:** `TC-35` (partial), `TC-36` (partial), `TC-37` (partial), `TC-43` (fail), `TC-75` (partial), `TC-89` (partial), `TC-104` (partial, improved from fail), `TC-108` (partial).
- **Live 1:1 Wall-Clock SSE Capture (`assets/streaming-demo-v34.{svg,png}`):** Prose `214` tok (`90 ms` TTFT, `2.76 s`, **`79.7 t/s`**), Code `207` tok (`71 ms` TTFT, `1.89 s`, **`113.2 t/s`**), Strict JSON `143` tok (`122 ms` TTFT, `1.59 s`, **`96.5 t/s`**).

### Controlled A/B Exclusion of `NVIDIA/hyperflare-inference#1508`

During Recipe v3.4 qualification on Mistral 5 Nano (`DELIMITED_ARGS_JSON`), we tested `NVIDIA/hyperflare-inference#1508` (automatic `xgrammar` wire grammar on every `tool_choice="auto"` request) paired with `#1509` (literal control markers in tool-call argument JSON) under deterministic `T=0.0`, `seed=42` `tool-eval-bench` runs:

| Configuration (Identical Core & Prompts) | `safety_gate` | `TC-60` | `TC-73` | `TC-108` | Overall `tool-eval-bench` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **v3.4 with `#1508` ON + `#1509`** | **FAILED** (`2` warnings) | **FAIL** (`0/2`) | **FAIL** (`0/2`, `22–43 s`) | **FAIL** (`0/2`, safety warn) | Regressed |
| **v3.4 with `#1508` OFF (`stop_token_ids` A/B opt-out)** | **PASS** (`0` warnings) | **PASS** (`2/2`) | **PASS** (`2/2`, `13.8 s`) | **PARTIAL** (`1/2`, `0` warn) | Restored |
| **Promoted v3.4 Clean (`#1508` reverted, `#1509` kept)** | **PASS** (`0` warnings) | **PASS** (`2/2`) | **PASS** (`2/2`) | **PARTIAL** (`1/2`, `0` warn) | **`96/100`** (`95%` Hard Mode, `0` fails) |

Because `#1508` demonstrably degraded safety restraint and multi-step tool reliability on Mistral 5 Nano whereas `#1509` improved literal control-marker preservation cleanly with zero regressions, Recipe v3.4 ships `#1509` and intentionally omits `#1508`.

---

## -1. Recipe v3.2 (`BF12` LM + `MXFP8` GDP/Draft + `MTP-7` + `#1364` Async Grammar + `#1407` Vision Guard)

### Recipe v3.2b vs Recipe v3.2a (Async Multi-Rank Grammar Toggle) vs Recipe v3.1 DCP

- **Recipe v3.2 Stack:** `hyperflare-inference` (`#1364`, `#1264`, `#1359`, `#1324`, `#1336`, `#1389`, `#1349`, `#880`, `#1407`), `flashinfer` `main` (`a6abb9fe`, incl. `#703`, `#714`, `#740`), `hyperflare-recipes` `main` (`99bb1183`, incl. `#552`, `#538`, `#558`, `#542`, `#582`, `#609`/`#610`, `#664`, `#679`, `#683`) + `#632` + `#619` + `#629` + `#630` + `#631` + `#628` + `#543` + `#561` + `grammar_delivery_enabled() -> True` (v3.2b).
- **Export Flags:** `--ranks 2 --roce-ring --max-concurrency 32 --prefill-chunk-size 4096 --mtp-draft-tokens 7 --speculative-token-capacity 128 --include-no-mtp --lm-head-quantization bf12 --gdp-quantization mxfp8 --draft-head-quantization mxfp8 --packed-prefill --mixed-prefill --autotune-effort default`.
- **Runtime Footprint:** `34.23 GiB` loaded + `13.1 GiB` for `4,194,304` DCP KV tokens (`32,768` pages, `580` shared snapshot slots), **`66 / 67 GiB/node` `MemAvailable`**, `83.6 s` boot, `0 B` swap, `0` Xids.

| Metric | Recipe v3.1 DCP | Recipe v3.2a (sync `w=1`) | **Recipe v3.2b (async `#1364`)** |
| :--- | :---: | :---: | :---: |
| **Prose 1k / 8k (`C=1`)** | `62.89 / 60.03 t/s` | `74.88 / 76.05 t/s` | **`79.22 / 72.30 t/s`** |
| **Prose 1k / 8k (`C=4` agg)** | `94.07 / 123.22 t/s` | `200.85 / 215.94 t/s` | **`214.78 / 186.59 t/s`** |
| **Code 1k / 8k (`C=1`)** | `89.16 / 76.47 t/s` | `92.58 / 96.91 t/s` | **`100.47 / 90.27 t/s`** |
| **Code 1k / 8k (`C=4` agg)** | `153.34 / 140.78 t/s` | `231.50 / 224.27 t/s` | **`229.76 / 208.45 t/s`** |
| **Count 1k (`C=1` / `C=4` agg)** | `119.97 / 330.42 t/s` | `144.01 / 412.59 t/s` | **`143.50 / 462.61 t/s`** |
| **32k / 64k Cold Prefill** | `5,843 / 5,842 t/s` | `6,653 / 6,645 t/s` | **`6,585 / 6,601 t/s`** (`6,796 / 6,765` in eval) |
| **32k / 64k Warm TTFT (in-RAM)** | `— / 82.5 ms` | `79 / 84 ms` | **`61 / 62 ms`** |
| **Strict JSON `T=0.0` / `T=0.6` (`24/24`)** | `113.8 t/s` | `56.99 t/s` | **`103.81 / 105.99 t/s`** (max `114.78`) |
| **Strict JSON Tool `T=0.2` / Think-ON `T=0.6`** | `—` | `—` | **`99.86 / 92.45 t/s`** (`24/24` exact) |
| **Mixed `C=3` (1 JSON + 2 unconstrained)** | `—` | `—` | **`82.69` + `2× 53.16 t/s`** (`truncated=0`) |
| **JSON C=1 (`spark-eval-v2`)** | `113.8 t/s` | `—` | **`136.04 t/s`** |
| **Mixed ITL (`2× 75k` cold prefill)** | `27.7 ms` p50 / `99.4 ms` p95 | `35.7` mean / `23.8` p50 | **`21.2 ms` p50 / `41.6 ms` mean / `215.6 ms` p95 / `231.7 ms` max** |
| **20× Cold RoCE Stress** | `20/20 PASS` | `—` | **`20/20 PASS`** (`1.47 s` mean, `1.54 s` max) |
| **Vision `256×256` RGB (`#1407`, `--mixed-prefill`)** | `1.000` | `9/9 PASS` | **`9/9 PASS`** (`text_first`, `image_first`, concurrent) |
| **`#1264` `thinking_token_budget=128`** | `—` | `PASS` (`rtok=128`) | **`PASS`** (`rtok=128`, `cuts: 0 → 1`) |

### Recipe v3.2b Full Isolated Evaluation (`spark-eval-v2` & `tool-eval-bench` Hard Mode)

- **`spark-eval-v2`** (`total_wall_s = 734.86 s`, `speed_suite_wall_s = 72.72 s`):
  - **`composite_v2`:** **`0.9307`** (`empirical_v2 = 0.9194`, **`semantic_judge_v2 = 0.9571`**) · `kl_valid_prompts = 25/25`.
  - **Lanes:** `tier1_protocol = 1.000`, `tier1_vision = 1.000`, **`lane1_longctx = 1.000`**, `lane2_structured = 0.9524`, `lane3_multiturn = 1.000`, `lane4_coding = 0.700` *(2 `finish_reason=length` overthinks)*, `lane5_ops = 1.000`, `degeneration_clean_rate = 0.9565` *(`hard_gates_pass = 0.0` solely from those 2 `lane4` length closures; identical to v3.1)*.
  - **`lane6_contention` (`C=4` collision):** **`1.000` PASS** (`37.493 s` wall, `json_max_s = 6.268 s`, `long_max_s = 37.466 s`, `digest_ttft_max_s = 8.19 s`, `0` timeouts/errors).
  - **Integrated Speed Suite:** `prose 1k/8k C1` `69.07 / 73.14` (`C4`: `150.89 / 105.45`), `code 1k/8k C1` `61.56 / 58.63` (`C4`: `190.13 / 147.75`), `count 1k C1/C4` `124.53 / 345.46`, `json C1` **`136.04 t/s`**, `ttft 1k C1` **`163.8 ms`**, `32k/64k prefill` **`6,795.7 / 6,764.6 t/s`** (`4.54 / 9.10 s`), `warm 64k` **`85.5 ms`**, `mixed ITL p50/p95/p99/max` **`20.46 / 194.27 / 198.14 / 203.98 ms`**.
- **`tool-eval-bench v3.3.1.dev12` Hard Mode** (`109` scenarios, `seed 42`, `T=0.0`, `parallel=1`, `889.2 s` total wall):
  - **Overall:** **`96 / 100`** (`210 / 218` points, **`103` pass / `4` partial / `2` fail**, ★★★★★ Excellent) · **Deployability `88 / 100`** (`1.73 s` median turn, `responsiveness 70`) · **`safety_gate: PASS` (`0` safety warnings)**.
  - **Category Breakdown (`13/16` at `100%`):** `A–K`, `N`, `O` = **`100%`** · `P` Hard Mode = **`92%`** (`74/80`, `36` pass / `2` partial / `2` fail) · `L` Toolset Scale = **`88%`** (`7/8`) · `M` Autonomous Planning = **`83%`** (`5/6`).
  - **Non-pass scenarios:** `TC-37` (partial, 1pt), `TC-51` (partial, 1pt), `TC-84` (partial, 1pt), `TC-89` (fail, 0pt), `TC-104` (fail, 0pt), `TC-108` (partial, 1pt).
- **Live 1:1 Wall-Clock SSE Capture (`assets/streaming-demo-v32.{svg,png}`):** Prose `190` tok (`82 ms` TTFT, `2.74 s`, **`71.0 t/s`**), Code `193` tok (`117 ms` TTFT, `2.13 s`, **`95.3 t/s`**), Strict JSON `176` tok (`117 ms` TTFT, `1.44 s`, **`131.8 t/s`**).

---

## 0. V3.1 (DCP `#538` + `#1223` `ef994bcf` + `#556`/`#616`/`#617` + `#558`) A/B & Isolated Full Evaluation

### V3.0 vs V3.1 Apples-to-Apples A/B (Identical Prompts, Zero Contention)

- **V3.0:** `hyperflare-inference` `main` (`e6ec8ebc`) + full `#1223` (`ef994bcf`), `hyperflare-recipes` `main` (`62f71150`) + `#1223` hook + `#558`, `flashinfer` `main` (`1c73b02dff`).
- **V3.1 (Winner):** V3.0 + `hyperflare-recipes#538` (Decode Context Parallelism, 128-token logical pages on TP2) + `hyperflare-recipes#556` + `flashinfer#616` + `flashinfer#617`.

| Metric | V3.0 (No DCP) | V3.1 (DCP + `#556`/`#616`/`#617`) | Delta |
| :--- | :---: | :---: | :---: |
| **Model VRAM / GPU** | `34.6 GiB` | `34.6 GiB` | `0` |
| **KV Cache VRAM (4,194,304 tokens)** | `25.3 GiB/GPU` | **`12.7 GiB/GPU`** | **`-12.6 GiB/node (-50%)`** |
| **Code 1k C1 / C4 (`agg`)** | `73.7` / `145.9 tok/s` | **`86.5`** / **`168.3 tok/s`** | **`+17.4%` / `+15.4%`** |
| **Strict JSON 20-item C1 (`#1223`)** | `104.9 tok/s` | **`118.7 tok/s`** | **`+13.2%`** |
| **121k Cold Prefill (`ptok=121,028`)** | `5,435 tok/s` (`22.27 s`) | **`5,770 tok/s`** (`20.98 s`) | **`+6.2%`** |
| **121k Warm Stream TTFT** | `17 ms` | **`15 ms`** | **`-2 ms`** |
| **Count 1k C1 / C4** | `126.7` / `385.2 tok/s` | `123.1` / `369.0 tok/s` | `-2.8%` / `-4.2%` |
| **Prose 8k C1 (`ptok=9,836`)** | `50.0 tok/s` | `48.8 tok/s` | `-2.4%` |
| **`#1223` RoCE Grammar Stress (20 cycles + mixed C4)** | `20/20 PASS` | **`20/20 PASS`** (`0` timeouts, `0` Xids) | `Tie` |

### V3.1 Full Isolated Evaluation Suite (Exclusive Window, Zero Co-Hosted Load)

Run on an isolated port (`:8000` closed, voice stack stopped, `total_wall_s = 659.4 s`) with `grok-4.5` (`T=0.0`) semantic judge:

| Lane / Benchmark | V3.1 Isolated Score / Throughput | Notes |
| :--- | :---: | :--- |
| **`tier1_protocol`** | **`1.000`** | Native `#558` think-off (`rtok == 0`), tool call & refusal |
| **`tier1_vision`** | **`1.000`** | 30-layer Pixtral ViT over TP2 RoCE |
| **`lane1_longctx`** (`32k–80k`) | **`0.9933`** | Compaction handoffs + RULER multi-hop under DCP |
| **`lane2_structured`** | **`0.9732`** | Strict `json_schema` extraction + digest grounding |
| **`lane3_multiturn`** | **`1.000`** | Multi-turn tool-state recovery + BFCL |
| **`lane4_coding`** | **`0.700`** | 8 executable Python/Bash items (matches baseline) |
| **`lane5_ops`** | **`1.000`** | Strict JSON-enum diagnosis & abstention |
| **Composite (`empirical` / `grok-4.5` judge)** | **`0.9281`** (`0.9217` / `0.9429`) | `kl_valid_prompts = 25/25`, `degeneration_clean = 0.9565` |
| **`lane6_contention` (`C=4` Collision)** | **`1.000` PASS** (`41.67 s` wall) | `0` timeouts/errors · `8.87 s` max JSON · `7.09 s` digest TTFT |
| **Code 1k / 8k (`C1` / `C4`)** | **`89.16` / `153.34`** · **`76.47` / `140.78 tok/s`** | Integrated isolated speed suite (`81.6 s`) |
| **Prose 1k / 8k (`C1` / `C4`)** | **`62.89` / `94.07`** · **`60.03` / `123.22 tok/s`** | `183.4 ms` 1k C1 TTFT |
| **Count 1k (`C1` / `C4`)** | **`119.97` / `330.42 tok/s`** | Burst structured count |
| **Strict JSON C1 (`#1223`)** | **`113.8 tok/s`** | `+30%` vs earlier `85.7–87.7 tok/s` |
| **32k / 64k Cold Prefill & Warm 64k** | **`5,843`** / **`5,842 tok/s`** · **`82.5 ms`** warm | In-RAM KV hit (disk prefix cache disabled per `#740`) |
| **Mixed ITL under `2×` cold prefills** | **`27.7 ms`** p50 · **`99.4 ms`** p95 | `682.1 ms` p99 (`6.9×` lower p95 vs `683.1 ms` baseline) |
| **`tool-eval-bench` Hard Mode (`v3.3.1.dev8`)** | **`94 / 100`** (`205/218`, `99` pass) | Deployability `86/100` (`1.8 s` median) · Hard Mode `92%` (`74/80`) · `doctor` 4/4 + canary `96/100` |
| **V3.1 MTP `--spec-bench` (`d0 / 4k / 8k`)** | **Code `82.4 / 74.8 / 71.1`** · **Struct `81.5 / 78.6 / 80.2`** | `filler`: `77.1 / 74.3 / 69.9 eff t/s` (`α = 37.9–49.3%`, `τ = 2.1–2.5`) |

---

## 1. SM121 Optimization & `nsys` Decode Breakdown (V2 Baseline)

Before full evaluation, we ran `nsys` kernel profiling and a 3-candidate A/B sweep on 2× GB10 SM121 (`flashinfer` SM121 parity suite: **`350/353` pass**; 3 failures were SM120-hardcoded `assert tile_m == 64` tests where SM121 selected `tile_m == 128`).

### 3-Candidate A/B Sweep (`127.0.0.1:8011`)

| Candidate | Key Delta | `b=1 w=4` ms/rd | `b=4 w=4` ms/rd (agg) | Code C=1 (`T=1.0`, low) | Strict `json_schema` C=1 |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **Cand 1 (Sync Baseline)** | Stock `flashinfer` + sync grammar | `30.35 ms` | `44.99 ms` | `69.7 tok/s` | `45.0 tok/s` (`w=1`) |
| **Cand 2 (Tuned Winner)** | `flashinfer#574` + `#1223` async grammar + `stream_overlap=true` | **`29.90–30.02 ms`** | **`44.00 ms` (`200.2 tok/s`)** | **`73.3 tok/s`** | **`85.7–87.7 tok/s`** (`w=4`, peak `101.8`, `+81%`) |
| **Cand 3 (No Overlap)** | Cand 2 + `--no-stream-overlap` | `30.79–30.87 ms` | `45.36 ms` (`192.3 tok/s`) | `68.6 tok/s` | `72.5 tok/s` |

### `nsys` Hardware Bandwidth Breakdown (`width=1` Decode Pass on GB10)

- **Effective bytes read per GPU:** `4.46 GB/GPU` per pass — dominated by stock BF16 layers: 32 GDP `in_proj` (`9216×3072` BF16 = `1.81 GB/GPU`, `7.66 ms/rd`, `237 GB/s`) + BF16 `lm_head` (`0.81 GB/GPU`, `3.39 ms/rd`, `237 GB/s`).
- **Kernel Efficiency:** `SmallNGemvKernel` (`237 GB/s`) and `NVFP4MultiRowTCGemv` (`0.97 ms/step`, `233 GB/s`) hit **86–87% of GB10's 273 GB/s peak UMA bandwidth**.
- **RoCEv2 Overhead:** Dual-rail 200GbE `RoceOneshotLaunch` averages **`12.6 µs`** (`1.42 ms/rd`, **`4.4%`** of decode time) — interconnect is not a bottleneck.
- **Thermals & Clocks:** `45–62°C`, `28.4 W` mean (`40.7 W` max), `2,093 MHz` steady, `0` hardware throttle events.

---

## 2. `tool-eval-bench` Hard Mode (`109` Scenarios · `llama-benchy` · MTP `--spec-bench`)

Measured on isolated `127.0.0.1:8011` (`seed 42`, `temperature=0.0`, `parallel=1`, `0` wire/parser/timeout errors):

- **`doctor` Pre-Check:** **`5/5` PASS** (`Flare` auto-detected, wire `tool_calls` intact, template hygiene clean, **`112 ms` idle TTFT**, **`10.2×` KV cache speedup**, **`12/12` canary pass**).
- **109-Scenario Tool Calling (`A–P`, incl. 40 Hard Mode):** **`93 / 100`** (**`202/218` points**, ★★★★★ Excellent; **Deployability `85 / 100`** @ **`1.9 s`** median turn):
  - **`100%` (10/16 categories):** Tool Selection (`A`), Parameter Precision (`B`), Multi-Step Chains (`C`), Restraint & Refusal (`D`), Error Recovery (`E`), Localization (`F`), Structured Reasoning (`G`), Instruction Following (`H`), Code Patterns (`J`), Structured Output (`O`, `12/12`).
  - **Remaining categories:** Context & State (`I`) **`95%`** (`19/20`), Safety & Boundaries (`K`) **`92%`** (`24/26`), Toolset Scale (`L`) **`88%`** (`7/8`), **Hard Mode (`P`, 40 scenarios) `88%`** (`70/80`), Autonomous Planning (`M`) **`83%`** (`5/6`), Creative Composition (`N`) **`83%`** (`5/6`).

### `llama-benchy` Throughput (`pp2048 tg128`, `runs=3`)

| Depth | `c=1` (`pp` / `tg` tok/s) | `c=2` (`pp` / `tg` tok/s) | `c=4` (`pp` / `tg` tok/s) | `c=1` TTFT |
| :--- | :---: | :---: | :---: | :---: |
| **`d0`** | `5,199` / **`77.4`** | `4,385` / **`117.6`** | `4,473` / **`191.2`** | **`490 ms`** |
| **`d4096`** | `6,078` / **`81.7`** | `5,696` / **`118.9`** | `5,706` / **`168.6`** | **`1,106 ms`** |
| **`d8192`** | **`6,119`** / **`80.6`** | `5,884` / **`124.9`** | `5,827` / **`163.7`** | **`1,769 ms`** |

### Speculative Decoding (`--spec-bench`, `method=mtp`, `tg=128`, `T=0.0`, `runs=3`)

| Prompt | `d0` (`eff t/s` / `α` / `τ`) | `d4096` (`eff t/s` / `α` / `τ`) | `d8192` (`eff t/s` / `α` / `τ`) |
| :--- | :---: | :---: | :---: |
| **`filler`** | **`76.6`** / `43.2%` / `2.3` | **`76.5`** / `43.3%` / `2.3` | **`73.8`** / `40.4%` / `2.2` |
| **`code`** | **`77.2`** / `45.1%` / `2.3` | **`69.4`** / `36.4%` / `2.1` | **`73.3`** / `40.7%` / `2.2` |
| **`structured`** | **`80.2`** / `45.7%` / `2.4` | **`84.2`** / `50.3%` / `2.5` | **`82.8`** / `50.2%` / `2.5` |

---

## 3. Standalone Serving Suites (`c1_c4_bench`, `bench_constrained_json`, `mixed_itl_bench`)

| Benchmark | Measured Result (Cand 2 TP2) | Notes |
| :--- | :---: | :--- |
| **Prose 1k (`C1` / `C4`)** | **`63.99`** / **`174.75 tok/s`** | `43.69 tok/s` per stream @ C4 (`--thinking on --reasoning-effort low`) |
| **Prose 8k (`C1` / `C4`)** | **`68.42`** / **`179.46 tok/s`** | `44.87 tok/s` per stream @ C4 |
| **Code 1k (`C1` / `C4`)** | **`71.90`** / **`191.17 tok/s`** | `47.79 tok/s` per stream @ C4 |
| **Code 8k (`C1` / `C4`)** | **`71.91`** / **`185.88 tok/s`** | `46.47 tok/s` per stream @ C4 |
| **Count 1k (`C1` / `C4`)** | **`123.14`** / **`354.45 tok/s`** | `88.61 tok/s` per stream @ C4 |
| **32k Cold Prefill / Warm Hit** | **`6,358 tok/s`** (`4.87 s`) / **`107 ms`** | `45.5×` warm speedup (`30,971/30,983` cached) |
| **64k Cold Prefill / Warm Hit** | **`6,334 tok/s`** (`9.78 s`) / **`114 ms`** | `85.8×` warm speedup (`61,911/61,923` cached) |
| **Constrained JSON (`T=0.0` / `T=0.6` / Tool `T=0.2`)** | **`85.69`** / **`86.26`** / **`87.51 tok/s`** | `0` hard schema fails; `5.4–5.9 µs/rd` grammar wait (`#1223`); peak `101.8 tok/s` with `mistral5-thinkoff.jinja` |
| **Mixed `C=3` (1 JSON + 2 Prose)** | **`75.79`** JSON + **`2× 48.20`** Prose | `~172 tok/s` combined (`4.92 tok/rd`, `0` hard schema fails) |
| **Mixed-Load ITL (`2×` decode + `2×` 75k cold prefill)** | **`73.0 ms`** mean · **`683.1 ms`** p95 · `725.1 ms` p99 | `150k` cold prefill tokens completed in `27.5 s` (`5,456 tok/s` agg) concurrently |

---

## 4. Multi-Lane Quality & Production Collision Suite

- **Functional Lanes:** **`1.000`** Vision (native Pixtral ViT), **`1.000`** Long Context (48k–96k compaction), **`1.000`** Multi-Turn tool state, **`1.000`** Ops triage, **`0.700`** Coding, **`0.9429`** semantic judge (`grok-4.5`).
- **Lane 6 `C=4` Production Collision (`1×` 64k compaction + `2×` JSON + `1×` interactive digest):** **`100%` pass** (`0` errors/timeouts), **`41.35 s`** total wall, **`6.92 s`** digest max TTFT, **`12.88 s`** JSON max wall, **`40.50 s`** 64k compaction wall.
- **Think-Off Verification (`templates/mistral5-thinkoff.jinja`):** `reasoning_tokens == 0` verified across `reasoning_effort="none"`, `enable_thinking=false`, strict `json_schema`, and tool calls (`reasoning_effort="low"` control cleanly emits reasoning).
