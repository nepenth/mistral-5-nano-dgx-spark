#!/usr/bin/env python3
"""Mid-decode cancellation safety + deterministic N128K needle-in-a-haystack benchmark.

Inspired by pcific-bench / scenario-bench cancellation and N128K gates, tailored for
OpenAI-compatible Hyperflare/vLLM servers (strict think-off, zero third-party deps).
"""

import argparse
import http.client
import json
import re
import statistics
import sys
import threading
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor


def active_requests(base_url: str) -> int | None:
    try:
        txt = urllib.request.urlopen(f"{base_url}/metrics", timeout=5).read().decode()
        m = re.search(r"^flare_active_requests\s+([0-9.]+)$", txt, re.M)
        return int(float(m.group(1))) if m else None
    except Exception:
        return None


def make_payload(model: str, messages: list[dict], max_tokens: int, stream: bool = True) -> bytes:
    return json.dumps({
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": 0.0,
        "stream": stream,
        "stream_options": {"include_usage": True} if stream else None,
        "reasoning_effort": "none",
        "thinking": {"type": "disabled"},
        "chat_template_kwargs": {"thinking": False, "enable_thinking": False},
    }).encode()


def run_cancel_trial(base_url: str, model: str, trial_idx: int, cancel_after_chunks: int = 20) -> dict:
    parsed = urllib.parse.urlparse(base_url)
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or (443 if parsed.scheme == "https" else 80)

    canary_code = f"CANARY-{trial_idx:02d}-7391"
    canary_result = {}

    def run_canary():
        payload = make_payload(
            model,
            [{
                "role": "user",
                "content": (
                    f"Repeat the exact code {canary_code} five times separated by spaces, "
                    "followed by a concise 80-word summary of TCP congestion control."
                ),
            }],
            max_tokens=160,
            stream=False,
        )
        req = urllib.request.Request(
            f"{base_url}/v1/chat/completions",
            data=payload,
            headers={"Content-Type": "application/json"},
        )
        t0 = time.perf_counter()
        with urllib.request.urlopen(req, timeout=120) as r:
            d = json.loads(r.read())
        msg = d["choices"][0]["message"]
        text = msg.get("content") or ""
        rtok = (d.get("usage", {}).get("completion_tokens_details") or {}).get("reasoning_tokens", 0)
        canary_result.update({
            "ok": text.count(canary_code) >= 5 and rtok == 0,
            "rtok": rtok,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            "ctok": d["usage"]["completion_tokens"],
        })

    canary_thread = threading.Thread(target=run_canary, daemon=True)
    canary_thread.start()

    # Stream 0: long generation cancelled abruptly mid-decode
    conn = http.client.HTTPConnection(host, port, timeout=120)
    body = make_payload(
        model,
        [{
            "role": "user",
            "content": (
                f"CancelTrial-{trial_idx}-{time.time():.6f}: Write a comprehensive 1500-word "
                "monograph explaining NVMe queue pairs, PCIe TLP ordering, and RDMA Verbs."
            ),
        }],
        max_tokens=1024,
        stream=True,
    )
    conn.request("POST", "/v1/chat/completions", body=body, headers={"Content-Type": "application/json"})
    resp = conn.getresponse()
    assert resp.status == 200, f"cancel stream HTTP {resp.status}"

    chunks = 0
    while chunks < cancel_after_chunks:
        line = resp.readline()
        if not line:
            break
        s = line.decode("utf-8", "ignore").strip()
        if s.startswith("data: ") and s != "data: [DONE]":
            chunks += 1

    # Abruptly sever the TCP socket mid-generation
    t_cancel = time.perf_counter()
    conn.close()

    # Wait for canary to finish cleanly
    canary_thread.join(timeout=120)
    assert canary_result.get("ok"), f"Canary corrupted or failed on trial {trial_idx}: {canary_result}"

    # Poll /metrics until active_requests == 0 (slot fully retired, zero zombie slots)
    t_drain_start = time.perf_counter()
    drained_ms = None
    while time.perf_counter() - t_drain_start < 15.0:
        act = active_requests(base_url)
        if act is None or act == 0:
            drained_ms = round((time.perf_counter() - t_cancel) * 1000.0, 1)
            break
        time.sleep(0.02)
    assert drained_ms is not None, "Zombie slot detected: flare_active_requests did not return to 0"

    # Follow-up probe on the freed slot
    t_probe = time.perf_counter()
    probe_req = urllib.request.Request(
        f"{base_url}/v1/chat/completions",
        data=make_payload(model, [{"role": "user", "content": "Reply with exactly OK."}], 16, stream=False),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(probe_req, timeout=60) as r:
        pd = json.loads(r.read())
    probe_ms = round((time.perf_counter() - t_probe) * 1000.0, 1)
    probe_ok = "OK" in (pd["choices"][0]["message"].get("content") or "")

    return {
        "trial": trial_idx,
        "canceled_after_chunks": chunks,
        "drain_and_canary_ms": drained_ms,
        "canary": canary_result,
        "followup_probe_ms": probe_ms,
        "followup_ok": probe_ok,
    }


def run_n128k(base_url: str, model: str, target_tokens: int = 128000) -> list[dict]:
    """Deterministic needle-in-a-haystack at 15%, 50%, 85% depth of ~128K tokens."""
    filler_unit = (
        "Telemetry record: node rack-04 thermal sensor steady at 48.2C, "
        "fabric link utilization 14.7 percent, packet drops zero, epoch nominal.\n"
    )
    # ~39 tokens per numbered filler_unit line -> ~3,280 lines ≈ 128k tokens
    n_lines = max(200, int(target_tokens // 39))
    results = []
    for idx, frac in enumerate((0.15, 0.50, 0.85)):
        needle_code = f"ORBIT-{idx + 1}-{7421 + idx * 137}"
        insert_at = int(n_lines * frac)
        salt = f"N128K-{idx}-{time.time():.6f}\n"
        lines = [salt]
        lines.extend(f"[{i:05d}] {filler_unit}" for i in range(insert_at))
        lines.append(
            f"[{insert_at:05d}] IMPORTANT ARCHIVE VERIFICATION KEY: "
            f"The secret calibration passkey for sector gamma is {needle_code}.\n"
        )
        lines.extend(f"[{i:05d}] {filler_unit}" for i in range(insert_at + 1, n_lines))
        haystack = "".join(lines)

        payload = make_payload(
            model,
            [
                {"role": "system", "content": "You are a precise document retrieval assistant. Extract exact keys verbatim."},
                {"role": "user", "content": haystack + "\nQuestion: What is the exact secret calibration passkey for sector gamma? Reply with ONLY the passkey."},
            ],
            max_tokens=32,
            stream=True,
        )
        req = urllib.request.Request(
            f"{base_url}/v1/chat/completions",
            data=payload,
            headers={"Content-Type": "application/json"},
        )
        t0 = time.perf_counter()
        ttft = None
        parts = []
        usage = None
        with urllib.request.urlopen(req, timeout=600) as resp:
            for raw in resp:
                s = raw.decode("utf-8", "ignore").strip()
                if not s.startswith("data: "):
                    continue
                body = s[6:]
                if body == "[DONE]":
                    break
                obj = json.loads(body)
                if obj.get("usage"):
                    usage = obj["usage"]
                choices = obj.get("choices") or []
                if choices:
                    delta = choices[0].get("delta") or {}
                    tok = delta.get("content") or ""
                    if tok:
                        if ttft is None:
                            ttft = time.perf_counter() - t0
                        parts.append(tok)
        wall = time.perf_counter() - t0
        answer = "".join(parts).strip()
        ptok = usage["prompt_tokens"] if usage else 0
        rtok = (usage.get("completion_tokens_details") or {}).get("reasoning_tokens", 0) if usage else 0
        ttft_s = ttft or wall
        pp_tps = ptok / max(ttft_s, 1e-6)
        passed = (needle_code in answer) and (rtok == 0)
        row = {
            "depth_pct": int(frac * 100),
            "ptok": ptok,
            "rtok": rtok,
            "ttft_s": round(ttft_s, 2),
            "prefill_tok_s": round(pp_tps, 1),
            "expected": needle_code,
            "answer": answer[:80],
            "pass": passed,
        }
        print(
            f"  N128K depth={row['depth_pct']:2d}%: {'PASS' if passed else 'FAIL'} | "
            f"ptok={ptok} ttft={row['ttft_s']:.2f}s ({row['prefill_tok_s']:.0f} tok/s) | "
            f"rtok={rtok} | answer={row['answer']!r}",
            flush=True,
        )
        results.append(row)
    return results


def main() -> None:
    ap = argparse.ArgumentParser(description="Cancel-safety + N128K needle-in-a-haystack benchmark")
    ap.add_argument("--base-url", default="http://127.0.0.1:8000")
    ap.add_argument("--model", required=True)
    ap.add_argument("--cancel-trials", type=int, default=5)
    ap.add_argument("--n128k-tokens", type=int, default=128000)
    ap.add_argument("--skip-n128k", action="store_true")
    ap.add_argument("--output-json", default=None)
    args = ap.parse_args()

    out = {"base_url": args.base_url, "model": args.model, "cancel": [], "n128k": []}

    print(f"=== Cancel-Safety & Drain Probe ({args.cancel_trials} trials) ===", flush=True)
    for i in range(args.cancel_trials):
        r = run_cancel_trial(args.base_url, args.model, i)
        out["cancel"].append(r)
        print(
            f"  trial {i}: canary_ok={r['canary']['ok']} ({r['canary']['elapsed_ms']}ms) | "
            f"followup_ok={r['followup_ok']} ({r['followup_probe_ms']}ms) | "
            f"drain_total={r['drain_and_canary_ms']}ms",
            flush=True,
        )
    cancel_pass = sum(1 for r in out["cancel"] if r["canary"]["ok"] and r["followup_ok"])
    med_probe = statistics.median(r["followup_probe_ms"] for r in out["cancel"]) if out["cancel"] else 0.0
    print(f"CANCEL SUMMARY: {cancel_pass}/{args.cancel_trials} PASS | median follow-up probe={med_probe:.1f}ms", flush=True)

    if not args.skip_n128k:
        print(f"=== Deterministic N128K Needle-in-a-Haystack (~{args.n128k_tokens} tokens) ===", flush=True)
        out["n128k"] = run_n128k(args.base_url, args.model, args.n128k_tokens)
        n_pass = sum(1 for r in out["n128k"] if r["pass"])
        print(f"N128K SUMMARY: {n_pass}/{len(out['n128k'])} PASS", flush=True)

    if args.output_json:
        with open(args.output_json, "w") as f:
            json.dump(out, f, indent=2)

    all_ok = (cancel_pass == args.cancel_trials) and all(r["pass"] for r in out["n128k"])
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
