#!/usr/bin/env python3
"""C1..C4 prose, code, count, and 32k/64k prefix-cache benchmark with optional
1-second GB10 GPU telemetry sidecar and multi-repeat C=1 medians."""

import argparse
import json
import os
import statistics
import subprocess
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

parser = argparse.ArgumentParser(description="C1..C4 decode, code, count, and prefix-cache benchmark")
parser.add_argument("url")
parser.add_argument("model")
parser.add_argument("json_out", nargs="?", default=None)
parser.add_argument(
    "--thinking",
    choices=("off", "on"),
    default=os.environ.get("BENCH_THINKING", "off"),
    help="Run with thinking strictly disabled (off) or enabled (on, reasoning_effort=medium)",
)
parser.add_argument(
    "--reasoning-effort",
    default=None,
    help="Optional explicit reasoning_effort override (e.g. none, low, medium, high)",
)
parser.add_argument(
    "--repeats",
    type=int,
    default=1,
    help="Repeats for C=1 Prose/Code cells to compute noise-resistant medians (default: 1)",
)
parser.add_argument(
    "--telemetry",
    action="store_true",
    help="Sample 1-second nvidia-smi GPU telemetry (temp, power, clock, throttle) during the run",
)
args = parser.parse_args()

URL = args.url
MODEL = args.model
JSON_OUT = args.json_out
THINKING_MODE = args.thinking
REASONING_EFFORT = args.reasoning_effort or ("none" if THINKING_MODE == "off" else "medium")
REPEATS = max(1, args.repeats)
RESULTS = {
    "model": MODEL,
    "url": URL,
    "thinking": THINKING_MODE,
    "reasoning_effort": REASONING_EFFORT,
    "c1_repeats": REPEATS,
    "prose": {},
    "code": {},
    "count": {},
    "prefix": {},
}


class GpuTelemetrySampler:
    """1-second nvidia-smi sidecar for GB10 thermal/power/clock/throttle observability."""

    def __init__(self, enabled: bool):
        self.enabled = enabled
        self._stop = threading.Event()
        self._thread = None
        self.samples = []

    def start(self):
        if not self.enabled:
            return
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self):
        cmd = [
            "nvidia-smi",
            "--query-gpu=temperature.gpu,power.draw,clocks.current.graphics,clocks_event_reasons.active",
            "--format=csv,noheader,nounits",
        ]
        while not self._stop.is_set():
            try:
                out = subprocess.check_output(cmd, stderr=subprocess.DEVNULL, timeout=2).decode().strip()
                if out:
                    parts = [p.strip() for p in out.splitlines()[0].split(",")]
                    if len(parts) >= 3:
                        temp = float(parts[0]) if parts[0] not in ("", "N/A", "[N/A]") else None
                        pwr = float(parts[1]) if parts[1] not in ("", "N/A", "[N/A]") else None
                        clk = float(parts[2]) if parts[2] not in ("", "N/A", "[N/A]") else None
                        reason = parts[3] if len(parts) >= 4 else "0x0"
                        self.samples.append({
                            "t": time.time(),
                            "temp_c": temp,
                            "power_w": pwr,
                            "clock_mhz": clk,
                            "throttle_hex": reason,
                        })
            except Exception:
                pass
            self._stop.wait(1.0)

    def stop_and_summarize(self, total_output_tokens: int, total_wall_s: float) -> dict | None:
        if not self.enabled:
            return None
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=3.0)
        temps = [s["temp_c"] for s in self.samples if s["temp_c"] is not None]
        pwrs = [s["power_w"] for s in self.samples if s["power_w"] is not None]
        clks = [s["clock_mhz"] for s in self.samples if s["clock_mhz"] is not None]
        # Bits other than idle(0x1)/app_clocks(0x2)/sw_power_cap(0x4) indicate thermal/hw throttle
        hw_throttled = 0
        for s in self.samples:
            try:
                mask = int(s["throttle_hex"], 16)
                if mask & ~0x7:
                    hw_throttled += 1
            except Exception:
                pass
        mean_pwr = statistics.mean(pwrs) if pwrs else 0.0
        mean_tok_s = total_output_tokens / max(total_wall_s, 1e-6)
        return {
            "samples": len(self.samples),
            "temp_min_c": round(min(temps), 1) if temps else None,
            "temp_max_c": round(max(temps), 1) if temps else None,
            "power_mean_w": round(mean_pwr, 2) if pwrs else None,
            "power_max_w": round(max(pwrs), 2) if pwrs else None,
            "clock_min_mhz": round(min(clks), 0) if clks else None,
            "clock_median_mhz": round(statistics.median(clks), 0) if clks else None,
            "hw_throttle_samples": hw_throttled,
            "tok_per_watt_overall": round(mean_tok_s / mean_pwr, 3) if mean_pwr > 0 else None,
        }


def call_stream(messages, max_tokens=400, ignore_eos=False):
    payload = {
        "model": MODEL,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": 0,
        "stream": True,
        "stream_options": {"include_usage": True},
        "reasoning_effort": REASONING_EFFORT,
    }
    if THINKING_MODE == "off":
        payload["thinking"] = {"type": "disabled"}
        payload["chat_template_kwargs"] = {"thinking": False, "enable_thinking": False}
    else:
        payload["thinking"] = {"type": "enabled"}
        payload["chat_template_kwargs"] = {"thinking": True, "enable_thinking": True}
    if ignore_eos:
        payload["ignore_eos"] = True
    req = urllib.request.Request(
        URL,
        data=json.dumps(payload).encode(),
        headers={"content-type": "application/json"},
    )
    t0 = time.perf_counter()
    ttft = None
    usage = None
    chunks = 0
    reasoning_chunks = 0
    with urllib.request.urlopen(req, timeout=300) as resp:
        for raw in resp:
            line = raw.decode("utf-8", "ignore").strip()
            if not line.startswith("data: "):
                continue
            data = line[6:]
            if data == "[DONE]":
                break
            obj = json.loads(data)
            if obj.get("usage"):
                usage = obj["usage"]
            choices = obj.get("choices") or []
            if choices:
                delta = choices[0].get("delta") or {}
                if delta.get("reasoning_content"):
                    reasoning_chunks += 1
                if delta.get("content") or delta.get("reasoning_content"):
                    if ttft is None:
                        ttft = time.perf_counter() - t0
                    chunks += 1
    wall = time.perf_counter() - t0
    ctok = usage["completion_tokens"] if usage else chunks
    ptok = usage["prompt_tokens"] if usage else 0
    rtok = (
        (usage.get("completion_tokens_details") or {}).get("reasoning_tokens", reasoning_chunks)
        if usage
        else reasoning_chunks
    )
    cached = (
        (usage.get("prompt_tokens_details") or {}).get("cached_tokens", 0)
        if usage
        else 0
    )
    gen_s = max(wall - (ttft or 0.0), 1e-6)
    return {
        "ptok": ptok,
        "cached": cached,
        "ctok": ctok,
        "rtok": rtok,
        "ttft_ms": (ttft or wall) * 1000.0,
        "wall_s": wall,
        "dec_tok_s": (ctok - 1) / gen_s if ctok > 1 else 0.0,
    }


def run_cell(make_msgs, c: int, max_tokens: int, repeats: int):
    runs = []
    for rep in range(repeats):
        msgs_list = make_msgs(rep)
        with ThreadPoolExecutor(max_workers=c) as ex:
            res = list(ex.map(lambda m: call_stream(m, max_tokens), msgs_list))
        agg = sum(r["dec_tok_s"] for r in res)
        avg = agg / c
        ttfts = sorted(r["ttft_ms"] for r in res)
        ttft_med = ttfts[len(ttfts) // 2]
        rtoks = [r["rtok"] for r in res]
        runs.append({
            "agg": agg,
            "avg": avg,
            "ttft_med": ttft_med,
            "ptok": res[0]["ptok"],
            "ctok": [r["ctok"] for r in res],
            "rtok": rtoks,
        })
    aggs = [r["agg"] for r in runs]
    med_idx = sorted(range(len(runs)), key=lambda i: runs[i]["agg"])[len(runs) // 2]
    chosen = runs[med_idx]
    return chosen, aggs


base_para = (
    "Distributed systems synchronize state across nodes using consensus, "
    "replication, and deterministic ordering of events. "
)

print(
    f"=== C1..C4 BENCHMARK: {MODEL} @ {URL} (thinking={THINKING_MODE}, effort={REASONING_EFFORT}, c1_repeats={REPEATS}) ===",
    flush=True,
)

sampler = GpuTelemetrySampler(args.telemetry)
sampler.start()
bench_t0 = time.perf_counter()
total_out_toks = 0

# 1. C1, C2, C3, C4 prose @ ~1k & ~8k prompt (256 output tokens, salted -> zero cache hit)
for depth_label, reps in (("1k", 55), ("8k", 450)):
    for c in (1, 2, 3, 4):
        n_rep = REPEATS if c == 1 else 1
        def make_prose(rep_idx, depth_label=depth_label, reps=reps, c=c):
            salt = f"{time.time():.6f}-r{rep_idx}"
            return [
                [{
                    "role": "user",
                    "content": (
                        f"Salt-{depth_label}-C{c}-{i}-{salt}: "
                        + (base_para * reps)
                        + "\nWrite a detailed 350-word technical explanation of RDMA Write ordering guarantees."
                    ),
                }]
                for i in range(c)
            ]
        chosen, aggs = run_cell(make_prose, c, 256, n_rep)
        total_out_toks += sum(chosen["ctok"]) * n_rep
        if THINKING_MODE == "off" and any(rt > 0 for rt in chosen["rtok"]):
            raise AssertionError(f"Thinking OFF violated on PROSE {depth_label} C={c}: rtok={chosen['rtok']}")
        rep_note = f" | reps={[round(x, 2) for x in aggs]}" if n_rep > 1 else ""
        print(
            f"PROSE {depth_label} C={c}: per_stream={chosen['avg']:6.2f} tok/s | agg={chosen['agg']:6.2f} tok/s | "
            f"ttft_med={chosen['ttft_med']:7.0f}ms | ptok={chosen['ptok']} | ctok={chosen['ctok']} | rtok={chosen['rtok']}{rep_note}",
            flush=True,
        )
        entry = {
            "per_stream": round(chosen["avg"], 2),
            "agg": round(chosen["agg"], 2),
            "ttft_med_ms": round(chosen["ttft_med"], 1),
            "ptok": chosen["ptok"],
            "ctok": chosen["ctok"],
            "rtok": chosen["rtok"],
        }
        if n_rep > 1:
            entry["repeats_agg"] = [round(x, 2) for x in aggs]
        RESULTS["prose"][f"{depth_label}_c{c}"] = entry

# 1b. C1, C2, C3, C4 code generation @ ~1k & ~8k prompt (320 output tokens, salted -> zero cache hit)
code_tasks = [
    "Write a complete, production-ready Python asyncio token-bucket rate limiter class with sliding window metrics, unit-testable clock injection, and type hints. Output only code.",
    "Write a complete Rust thread-safe bounded MPMC ring buffer with wait-free try_push/try_pop, graceful close semantics, and doc comments. Output only code.",
    "Write a complete Go HTTP reverse proxy middleware with circuit breaker, exponential backoff retries, structured slog logging, and graceful shutdown. Output only code.",
    "Write a complete TypeScript deterministic LRU cache with TTL expiry, byte-size eviction budget, and iterator support. Output only code.",
]
for depth_label, reps in (("1k", 55), ("8k", 450)):
    for c in (1, 2, 3, 4):
        n_rep = REPEATS if c == 1 else 1
        def make_code(rep_idx, depth_label=depth_label, reps=reps, c=c):
            salt = f"{time.time():.6f}-r{rep_idx}"
            return [
                [{
                    "role": "user",
                    "content": (
                        f"CodeSalt-{depth_label}-C{c}-{i}-{salt}: "
                        + (base_para * reps)
                        + "\n"
                        + code_tasks[i % len(code_tasks)]
                    ),
                }]
                for i in range(c)
            ]
        chosen, aggs = run_cell(make_code, c, 320, n_rep)
        total_out_toks += sum(chosen["ctok"]) * n_rep
        if THINKING_MODE == "off" and any(rt > 0 for rt in chosen["rtok"]):
            raise AssertionError(f"Thinking OFF violated on CODE {depth_label} C={c}: rtok={chosen['rtok']}")
        rep_note = f" | reps={[round(x, 2) for x in aggs]}" if n_rep > 1 else ""
        print(
            f"CODE  {depth_label} C={c}: per_stream={chosen['avg']:6.2f} tok/s | agg={chosen['agg']:6.2f} tok/s | "
            f"ttft_med={chosen['ttft_med']:7.0f}ms | ptok={chosen['ptok']} | ctok={chosen['ctok']} | rtok={chosen['rtok']}{rep_note}",
            flush=True,
        )
        entry = {
            "per_stream": round(chosen["avg"], 2),
            "agg": round(chosen["agg"], 2),
            "ttft_med_ms": round(chosen["ttft_med"], 1),
            "ptok": chosen["ptok"],
            "ctok": chosen["ctok"],
            "rtok": chosen["rtok"],
        }
        if n_rep > 1:
            entry["repeats_agg"] = [round(x, 2) for x in aggs]
        RESULTS["code"][f"{depth_label}_c{c}"] = entry

# 2. C1, C2, C3, C4 counting (high-MTP workload matching serving-metrics style, 400 tokens, 1k prompt)
for c in (1, 2, 3, 4):
    def make_count(rep_idx, c=c):
        salt = f"{time.time():.6f}-r{rep_idx}"
        return [
            [{
                "role": "user",
                "content": (
                    f"CountSalt-C{c}-{i}-{salt}: "
                    + (base_para * 55)
                    + "\nCount from 1 to 200 separated by commas with no other text."
                ),
            }]
            for i in range(c)
        ]
    chosen, _ = run_cell(make_count, c, 400, 1)
    total_out_toks += sum(chosen["ctok"])
    if THINKING_MODE == "off" and any(rt > 0 for rt in chosen["rtok"]):
        raise AssertionError(f"Thinking OFF violated on COUNT 1k C={c}: rtok={chosen['rtok']}")
    print(
        f"COUNT 1k C={c}: per_stream={chosen['avg']:6.2f} tok/s | agg={chosen['agg']:6.2f} tok/s | "
        f"ttft_med={chosen['ttft_med']:7.0f}ms | ptok={chosen['ptok']} | ctok={chosen['ctok']} | rtok={chosen['rtok']}",
        flush=True,
    )
    RESULTS["count"][f"1k_c{c}"] = {
        "per_stream": round(chosen["avg"], 2),
        "agg": round(chosen["agg"], 2),
        "ttft_med_ms": round(chosen["ttft_med"], 1),
        "ptok": chosen["ptok"],
        "ctok": chosen["ctok"],
        "rtok": chosen["rtok"],
    }

# 3. System-message prefix cache check (32k & 64k shared system doc, distinct user questions)
for target_k in (32, 64):
    reps = target_k * 1024 // 18
    sys_doc = f"SysDoc-{target_k}k-{time.time():.6f}:\n" + (base_para * reps)
    r_cold = call_stream(
        [
            {"role": "system", "content": sys_doc},
            {"role": "user", "content": "Summarize the core theme in 40 words."},
        ],
        64,
    )
    r_warm = call_stream(
        [
            {"role": "system", "content": sys_doc},
            {"role": "user", "content": "List three key mechanisms mentioned in 40 words."},
        ],
        64,
    )
    total_out_toks += r_cold["ctok"] + r_warm["ctok"]
    cold_pp_tps = r_cold["ptok"] / max(r_cold["ttft_ms"] / 1000.0, 1e-6)
    print(
        f"PREFIX {target_k}k COLD: ptok={r_cold['ptok']} cached={r_cold['cached']} "
        f"ttft={r_cold['ttft_ms']:.0f}ms ({cold_pp_tps:.0f} tok/s) dec={r_cold['dec_tok_s']:.2f} tok/s",
        flush=True,
    )
    print(
        f"PREFIX {target_k}k WARM: ptok={r_warm['ptok']} cached={r_warm['cached']} "
        f"ttft={r_warm['ttft_ms']:.0f}ms dec={r_warm['dec_tok_s']:.2f} tok/s",
        flush=True,
    )
    RESULTS["prefix"][f"{target_k}k"] = {
        "cold_ptok": r_cold["ptok"],
        "cold_ttft_ms": round(r_cold["ttft_ms"], 1),
        "cold_pp_tok_s": round(cold_pp_tps, 1),
        "warm_cached": r_warm["cached"],
        "warm_ttft_ms": round(r_warm["ttft_ms"], 1),
        "speedup_x": round(r_cold["ttft_ms"] / max(r_warm["ttft_ms"], 1e-6), 1),
    }

telem = sampler.stop_and_summarize(total_out_toks, time.perf_counter() - bench_t0)
if telem is not None:
    RESULTS["telemetry"] = telem
    print(
        f"GPU TELEMETRY ({telem['samples']}s): temp={telem['temp_min_c']}..{telem['temp_max_c']}C | "
        f"power={telem['power_mean_w']}W mean (max {telem['power_max_w']}W) | "
        f"clock={telem['clock_min_mhz']}..{telem['clock_median_mhz']}MHz | "
        f"hw_throttle={telem['hw_throttle_samples']}",
        flush=True,
    )

if JSON_OUT:
    with open(JSON_OUT, "w") as f:
        json.dump(RESULTS, f, indent=2)
    print(f"Saved JSON summary to {JSON_OUT}", flush=True)
