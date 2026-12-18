#!/usr/bin/env python3
"""Mixed-load decode ITL benchmark: measure inter-token latency (p50/p95/p99/max)
of 2 active streaming decode requests while injecting 8k/32k cold prefills on the side."""

import argparse
import asyncio
import json
import statistics
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor


def stream_decode(url: str, model: str, req_id: int, max_tokens: int, prompt: str) -> dict:
    payload = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": 0.95,
        "top_p": 0.95,
        "stream": True,
        "chat_template_kwargs": {"enable_thinking": False},
    }).encode()
    req = urllib.request.Request(
        f"{url}/chat/completions",
        data=payload,
        headers={"Content-Type": "application/json"},
    )
    t0 = time.perf_counter()
    timestamps = []
    content_chunks = 0
    with urllib.request.urlopen(req, timeout=180) as resp:
        for raw in resp:
            line = raw.decode("utf-8", errors="ignore").strip()
            if not line.startswith("data: "):
                continue
            body = line[6:]
            if body == "[DONE]":
                break
            try:
                obj = json.loads(body)
            except json.JSONDecodeError:
                continue
            choices = obj.get("choices") or []
            if choices:
                delta = choices[0].get("delta") or {}
                if delta.get("content") or delta.get("reasoning_content"):
                    timestamps.append(time.perf_counter())
                    content_chunks += 1
    t_end = time.perf_counter()
    itls_ms = [(timestamps[i] - timestamps[i - 1]) * 1000.0 for i in range(1, len(timestamps))]
    ttft_ms = (timestamps[0] - t0) * 1000.0 if timestamps else None
    return {
        "req_id": req_id,
        "chunks": content_chunks,
        "ttft_ms": round(ttft_ms, 1) if ttft_ms is not None else None,
        "total_s": round(t_end - t0, 3),
        "itls_ms": itls_ms,
    }


def cold_prefill(url: str, model: str, tag: str, target_words: int) -> dict:
    # Unique per-call prefix so it never hits prefix cache
    body = f"[cold-{tag}-{time.time_ns()}] " + " ".join(
        f"token{i % 997}_seq{tag}" for i in range(target_words)
    )
    payload = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": f"Summarize the last number in 5 words:\n{body}"}],
        "max_tokens": 16,
        "temperature": 0.95,
        "top_p": 0.95,
        "stream": False,
        "chat_template_kwargs": {"enable_thinking": False},
    }).encode()
    req = urllib.request.Request(
        f"{url}/chat/completions",
        data=payload,
        headers={"Content-Type": "application/json"},
    )
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = json.loads(resp.read().decode())
    dt = time.perf_counter() - t0
    usage = data.get("usage") or {}
    return {
        "tag": tag,
        "prompt_tokens": usage.get("prompt_tokens"),
        "cached_tokens": (usage.get("prompt_tokens_details") or {}).get("cached_tokens", 0),
        "elapsed_s": round(dt, 3),
    }


def pct(vals: list[float], p: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    idx = min(len(s) - 1, max(0, int(round((p / 100.0) * (len(s) - 1)))))
    return round(s[idx], 1)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:8011/v1")
    ap.add_argument("--model", required=True)
    ap.add_argument("--decode-tokens", type=int, default=384)
    ap.add_argument("--prefill-words", type=int, default=8000, help="Approx ~16k-20k tokens per cold prefill")
    args = ap.parse_args()

    prompt_a = "Write a detailed 500-word technical essay explaining Linux RDMA RoCEv2 queue pairs, completion queues, and memory registration."
    prompt_b = "Write a detailed 500-word technical essay explaining NVFP4 block-scaled quantization, E4M3 scale factors, and Tensor Core MMA pipelines."

    with ThreadPoolExecutor(max_workers=4) as pool:
        f_a = pool.submit(stream_decode, args.url, args.model, 0, args.decode_tokens, prompt_a)
        f_b = pool.submit(stream_decode, args.url, args.model, 1, args.decode_tokens, prompt_b)
        time.sleep(1.5)
        f_p1 = pool.submit(cold_prefill, args.url, args.model, "p1", args.prefill_words)
        time.sleep(2.5)
        f_p2 = pool.submit(cold_prefill, args.url, args.model, "p2", args.prefill_words)

        r_a = f_a.result()
        r_b = f_b.result()
        r_p1 = f_p1.result()
        r_p2 = f_p2.result()

    all_itls = r_a["itls_ms"] + r_b["itls_ms"]
    summary = {
        "decode_streams": [
            {k: v for k, v in r.items() if k != "itls_ms"} for r in (r_a, r_b)
        ],
        "cold_prefills": [r_p1, r_p2],
        "itl_samples": len(all_itls),
        "itl_mean_ms": round(statistics.mean(all_itls), 1) if all_itls else 0.0,
        "itl_p50_ms": pct(all_itls, 50),
        "itl_p95_ms": pct(all_itls, 95),
        "itl_p99_ms": pct(all_itls, 99),
        "itl_max_ms": round(max(all_itls), 1) if all_itls else 0.0,
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
