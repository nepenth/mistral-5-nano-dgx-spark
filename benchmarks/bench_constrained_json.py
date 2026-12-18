#!/usr/bin/env python3
"""Benchmark & exactness validator for grammar-constrained JSON decoding on Hyperflare.

Tests realistic multi-fact structured extraction schemas (mix of strict JSON structure
and free-text prose fields), tool-call schemas, greedy + stochastic sampling,
Think-ON -> JSON transitions, and mixed constrained + unconstrained concurrency.
"""

import argparse
import concurrent.futures
import json
import math
import statistics
import sys
import time
import urllib.error
import urllib.request
from typing import Any

CONSOLIDATION_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["summary", "facts", "tags"],
    "properties": {
        "summary": {"type": "string"},
        "tags": {
            "type": "array",
            "items": {"type": "string"},
        },
        "facts": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": [
                    "what",
                    "why",
                    "when",
                    "where",
                    "who",
                    "fact_type",
                    "entities",
                    "confidence",
                ],
                "properties": {
                    "what": {"type": "string"},
                    "why": {"type": "string"},
                    "when": {"type": "string"},
                    "where": {"type": "string"},
                    "who": {"type": "array", "items": {"type": "string"}},
                    "fact_type": {
                        "type": "string",
                        "enum": ["decision", "event", "preference", "observation", "plan"],
                    },
                    "entities": {"type": "array", "items": {"type": "string"}},
                    "confidence": {"type": "number"},
                },
            },
        },
    },
}

TOOL_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["tool_name", "rationale", "arguments", "priority"],
    "properties": {
        "tool_name": {
            "type": "string",
            "enum": ["search_docs", "run_benchmark", "inspect_logs", "schedule_job"],
        },
        "rationale": {"type": "string"},
        "priority": {"type": "string", "enum": ["low", "medium", "high"]},
        "arguments": {
            "type": "object",
            "additionalProperties": False,
            "required": ["target", "query", "limit"],
            "properties": {
                "target": {"type": "string"},
                "query": {"type": "string"},
                "limit": {"type": "integer"},
            },
        },
    },
}

TRANSCRIPTS = [
    (
        "During Tuesday's architecture review in Building 4, Alice Chen and Marcus Vance "
        "decided to migrate the telemetry ingestion pipeline from Kafka 3.4 to Redpanda by "
        "mid-October because tail latency spiked above 420ms whenever partition rebalancing "
        "coincided with nightly warehouse backfills. Elena Rostova observed that memory "
        "fragmentation in the Go collector dropped by 38 percent after switching to pooled "
        "byte buffers on the staging cluster in us-east-2. The team also agreed to keep "
        "Prometheus retention at 30 days on local NVMe drives and archive older rollups "
        "into object storage every Sunday at 02:00 UTC. Marcus prefers strict JSON schema "
        "validation at the edge gateway rather than downstream consumers so malformed "
        "telemetry is rejected immediately."
    ),
    (
        "At the quarterly hardware planning meeting in Austin, Priya Nair presented thermal "
        "benchmarks for the new dual-socket liquid-cooled compute nodes. Running sustained "
        "FP8 matrix workloads kept coolant return temperatures below 34 degrees Celsius, "
        "whereas the air-cooled baseline throttled GPU boost clocks by 14 percent after "
        "twenty minutes. David Kim plans to deploy twelve liquid-cooled racks in Hall B "
        "before November and decommission the legacy InfiniBand QDR switches that caused "
        "packet drops during checkpoint synchronization. Sarah Jenkins noted that the "
        "firmware update released last Friday resolved PCIe Gen5 link retraining warnings "
        "across all tested motherboards."
    ),
    (
        "In yesterday's incident postmortem for the billing service outage, Omar Farooq "
        "explained that a silent schema migration added a non-nullable column without a "
        "default value on the primary PostgreSQL replica in eu-central-1. Within four "
        "minutes, retry storms from the checkout microservice exhausted all 500 database "
        "connections. Claire Dubois implemented circuit breakers with exponential jitter "
        "and moved migration checks into the CI staging gate so destructive DDL statements "
        "require two senior approvals. The engineering group decided to run weekly chaos "
        "drills on Wednesday mornings starting next month to verify failover behavior under "
        "realistic checkout traffic."
    ),
    (
        "During the robotics lab standup in Zurich, Lukas Weber reported that the new "
        "force-torque wrist sensor reduced peg-in-hole insertion failures from 11 percent "
        "to under 1.2 percent on brushed aluminum housings. Mei-Ling Zhou observed that "
        "quantizing the vision encoder to INT8 cut inference latency from 19ms to 7.4ms "
        "on the embedded Jetson module without hurting grasp pose accuracy. They plan to "
        "record 2,500 additional teleoperation trajectories next week in Cell 3 and retrain "
        "the diffusion policy with randomized lighting before the client demonstration."
    ),
    (
        "At the database performance workshop in Seattle, Hannah Brooks and Mateo Silva "
        "compared tiered LSM compaction strategies for time-series sensor streams. Write "
        "amplification fell by 45 percent when switching from leveled to universal "
        "compaction for append-only partitions older than six hours, although point-lookup "
        "p99 latency rose slightly from 3.1ms to 4.8ms. Hannah prefers keeping leveled "
        "compaction on the hot metadata index while enabling universal compaction on raw "
        "sensor tables. Mateo will benchmark Zstandard dictionary compression on 4KB blocks "
        "by Friday to see if SSD endurance improves over a thirty-day replay."
    ),
]


def validate_schema(obj: Any, schema: dict[str, Any], path: str = "$") -> list[str]:
    errs: list[str] = []
    t = schema.get("type")
    if t == "object":
        if not isinstance(obj, dict):
            return [f"{path}: expected object, got {type(obj).__name__}"]
        req = schema.get("required", [])
        for k in req:
            if k not in obj:
                errs.append(f"{path}: missing required key {k!r}")
        props = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            for k in obj:
                if k not in props:
                    errs.append(f"{path}: unexpected extra key {k!r}")
        for k, v in obj.items():
            if k in props:
                errs.extend(validate_schema(v, props[k], f"{path}.{k}"))
    elif t == "array":
        if not isinstance(obj, list):
            return [f"{path}: expected array, got {type(obj).__name__}"]
        item_schema = schema.get("items")
        if item_schema:
            for i, item in enumerate(obj):
                errs.extend(validate_schema(item, item_schema, f"{path}[{i}]"))
    elif t == "string":
        if not isinstance(obj, str):
            return [f"{path}: expected string, got {type(obj).__name__}"]
        if "enum" in schema and obj not in schema["enum"]:
            errs.append(f"{path}: value {obj!r} not in enum {schema['enum']}")
    elif t == "integer":
        if not isinstance(obj, int) or isinstance(obj, bool):
            return [f"{path}: expected integer, got {type(obj).__name__}"]
    elif t == "number":
        if not isinstance(obj, (int, float)) or isinstance(obj, bool) or math.isnan(obj):
            return [f"{path}: expected number, got {type(obj).__name__}"]
    return errs


def fetch_metrics(base_url: str) -> dict[str, float]:
    out: dict[str, float] = {}
    try:
        with urllib.request.urlopen(f"{base_url}/metrics", timeout=10) as resp:
            text = resp.read().decode("utf-8", errors="replace")
        for line in text.splitlines():
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            if len(parts) >= 2:
                try:
                    out[parts[0]] = float(parts[-1])
                except ValueError:
                    pass
    except Exception:
        pass
    return out


def stream_chat(
    base_url: str,
    model: str,
    messages: list[dict[str, str]],
    *,
    temperature: float = 0.0,
    max_tokens: int = 1024,
    enable_thinking: bool = False,
    schema_name: str | None = None,
    schema: dict[str, Any] | None = None,
    seed: int | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": True,
        "stream_options": {"include_usage": True},
        "chat_template_kwargs": {"enable_thinking": enable_thinking},
    }
    if seed is not None:
        payload["seed"] = seed
    if schema is not None:
        payload["response_format"] = {
            "type": "json_schema",
            "json_schema": {
                "name": schema_name or "structured_output",
                "strict": True,
                "schema": schema,
            },
        }
    req = urllib.request.Request(
        f"{base_url}/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    t0 = time.perf_counter()
    first_tok_t: float | None = None
    content_parts: list[str] = []
    reasoning_parts: list[str] = []
    usage: dict[str, Any] = {}
    finish_reason = None
    with urllib.request.urlopen(req, timeout=180) as resp:
        for raw_line in resp:
            line = raw_line.decode("utf-8", errors="replace").strip()
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            chunk = json.loads(data)
            if chunk.get("usage"):
                usage = chunk["usage"]
            choices = chunk.get("choices") or []
            if choices:
                delta = choices[0].get("delta") or {}
                if choices[0].get("finish_reason"):
                    finish_reason = choices[0]["finish_reason"]
                c = delta.get("content")
                r = delta.get("reasoning_content") or delta.get("reasoning")
                if (c or r) and first_tok_t is None:
                    first_tok_t = time.perf_counter()
                if c:
                    content_parts.append(c)
                if r:
                    reasoning_parts.append(r)
    t1 = time.perf_counter()
    content = "".join(content_parts)
    reasoning = "".join(reasoning_parts)
    comp_toks = int(usage.get("completion_tokens", 0))
    prompt_toks = int(usage.get("prompt_tokens", 0))
    ttft = (first_tok_t - t0) if first_tok_t is not None else (t1 - t0)
    decode_s = max(1e-6, (t1 - first_tok_t) if first_tok_t is not None else (t1 - t0))
    decode_tps = max(0, comp_toks - 1) / decode_s if comp_toks > 1 else comp_toks / max(1e-6, t1 - t0)
    e2e_tps = comp_toks / max(1e-6, t1 - t0)

    schema_errors: list[str] = []
    parsed = None
    if schema is not None:
        try:
            parsed = json.loads(content)
            schema_errors = validate_schema(parsed, schema)
        except Exception as exc:
            schema_errors = [f"JSON parse error: {exc}"]

    return {
        "prompt_tokens": prompt_toks,
        "completion_tokens": comp_toks,
        "ttft_s": ttft,
        "total_s": t1 - t0,
        "decode_s": decode_s,
        "decode_tps": decode_tps,
        "e2e_tps": e2e_tps,
        "finish_reason": finish_reason,
        "content_len": len(content),
        "reasoning_len": len(reasoning),
        "schema_ok": len(schema_errors) == 0,
        "schema_errors": schema_errors,
        "content_preview": content[:160],
    }


def metric_delta(before: dict[str, float], after: dict[str, float], keys: list[str]) -> dict[str, float]:
    out: dict[str, float] = {}
    for k in keys:
        for mk in after:
            if k in mk:
                out[mk] = after.get(mk, 0.0) - before.get(mk, 0.0)
    return out


def summarize(label: str, results: list[dict[str, Any]], m_before: dict[str, float], m_after: dict[str, float]) -> dict[str, Any]:
    decode_tps = [r["decode_tps"] for r in results]
    e2e_tps = [r["e2e_tps"] for r in results]
    toks = [r["completion_tokens"] for r in results]
    fails = [r for r in results if not r["schema_ok"]]
    deltas = metric_delta(
        m_before,
        m_after,
        [
            "speculative",
            "accepted",
            "draft",
            "decode_steps",
            "constrained",
            "grammar",
            "tokens_generated",
        ],
    )
    print(f"\n=== {label} (n={len(results)}) ===", flush=True)
    print(
        f"  decode tok/s: mean={statistics.mean(decode_tps):.2f}  median={statistics.median(decode_tps):.2f}  "
        f"min={min(decode_tps):.2f}  max={max(decode_tps):.2f}",
        flush=True,
    )
    truncated = sum(1 for r in results if r["finish_reason"] == "length")
    non_trunc_fails = [r for r in fails if r["finish_reason"] != "length"]
    print(
        f"  e2e    tok/s: mean={statistics.mean(e2e_tps):.2f}  avg_out_toks={statistics.mean(toks):.1f}  "
        f"schema_ok={len(results) - len(fails)}/{len(results)}  truncated={truncated}  hard_schema_fails={len(non_trunc_fails)}",
        flush=True,
    )
    if fails:
        for f in fails[:3]:
            print(
                f"  FAIL (finish={f['finish_reason']}, toks={f['completion_tokens']}): {f['schema_errors']} | preview={f['content_preview']!r}",
                flush=True,
            )
    tot_rounds = sum(v for k, v in deltas.items() if k.startswith("flare_speculative_rounds_total{"))
    tot_emitted = sum(v for k, v in deltas.items() if k.startswith("flare_speculative_emitted_tokens_total{"))
    w8_rounds = sum(v for k, v in deltas.items() if k.startswith("flare_speculative_rounds_total{") and 'width="8"' in k)
    w8_emitted = sum(v for k, v in deltas.items() if k.startswith("flare_speculative_emitted_tokens_total{") and 'width="8"' in k)
    if tot_rounds > 0:
        print(
            f"  speculative:  tok/round={tot_emitted / tot_rounds:.2f} (total {int(tot_emitted)}/{int(tot_rounds)})  "
            f"w8_tok/round={(w8_emitted / w8_rounds) if w8_rounds > 0 else 0.0:.2f} (w8 {int(w8_emitted)}/{int(w8_rounds)})",
            flush=True,
        )
    interesting = {k: round(v, 3) for k, v in deltas.items() if abs(v) > 0}
    if interesting:
        print(f"  metrics_delta: {json.dumps(interesting, sort_keys=True)}", flush=True)
    return {
        "label": label,
        "n": len(results),
        "decode_tps_mean": round(statistics.mean(decode_tps), 2),
        "decode_tps_median": round(statistics.median(decode_tps), 2),
        "e2e_tps_mean": round(statistics.mean(e2e_tps), 2),
        "avg_tokens": round(statistics.mean(toks), 1),
        "tok_per_round": round(tot_emitted / tot_rounds, 3) if tot_rounds > 0 else None,
        "w8_tok_per_round": round(w8_emitted / w8_rounds, 3) if w8_rounds > 0 else None,
        "schema_pass": len(results) - len(fails),
        "hard_schema_fails": len(non_trunc_fails),
        "truncated": truncated,
        "schema_total": len(results),
        "metrics_delta": interesting,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="http://127.0.0.1:8000")
    ap.add_argument("--model", default="spark-llm")
    ap.add_argument("--stochastic-runs", type=int, default=10)
    ap.add_argument("--output-json", default="")
    args = ap.parse_args()

    # Warmup
    print(f"Warming up {args.base_url} model={args.model}...", flush=True)
    stream_chat(
        args.base_url,
        args.model,
        [{"role": "user", "content": "Say hello in one sentence."}],
        temperature=0.0,
        max_tokens=32,
        enable_thinking=False,
    )

    summary_rows: list[dict[str, Any]] = []

    # 1. Greedy Consolidation JSON (Think-OFF)
    m0 = fetch_metrics(args.base_url)
    res_greedy = []
    for i, tr in enumerate(TRANSCRIPTS):
        msgs = [
            {
                "role": "system",
                "content": (
                    "Extract a comprehensive structured memory record from the notes. "
                    "Write thorough, detailed prose for 'summary', 'what', and 'why' fields. "
                    "Extract 4 to 6 distinct facts."
                ),
            },
            {"role": "user", "content": f"Notes:\n{tr}"},
        ]
        res_greedy.append(
            stream_chat(
                args.base_url,
                args.model,
                msgs,
                temperature=0.0,
                max_tokens=2048,
                enable_thinking=False,
                schema_name="memory_consolidation",
                schema=CONSOLIDATION_SCHEMA,
            )
        )
    m1 = fetch_metrics(args.base_url)
    summary_rows.append(summarize("Consolidation JSON (T=0.0, Think-OFF)", res_greedy, m0, m1))

    # 2. Stochastic Consolidation JSON (T=0.6, Think-OFF)
    m0 = fetch_metrics(args.base_url)
    res_stoch = []
    for i in range(args.stochastic_runs):
        tr = TRANSCRIPTS[i % len(TRANSCRIPTS)]
        msgs = [
            {
                "role": "system",
                "content": (
                    "Extract a comprehensive structured memory record from the notes. "
                    "Write thorough, detailed prose for 'summary', 'what', and 'why' fields. "
                    "Extract 4 to 6 distinct facts."
                ),
            },
            {"role": "user", "content": f"Notes (run {i+1}):\n{tr}"},
        ]
        res_stoch.append(
            stream_chat(
                args.base_url,
                args.model,
                msgs,
                temperature=0.6,
                max_tokens=2048,
                enable_thinking=False,
                schema_name="memory_consolidation",
                schema=CONSOLIDATION_SCHEMA,
                seed=1000 + i,
            )
        )
    m1 = fetch_metrics(args.base_url)
    summary_rows.append(summarize("Consolidation JSON (T=0.6, Think-OFF)", res_stoch, m0, m1))

    # 3. Short Strict Tool-Call JSON (T=0.2, Think-OFF)
    m0 = fetch_metrics(args.base_url)
    res_tool = []
    tool_prompts = [
        "Investigate why p99 latency increased on cluster B after Tuesday's deploy.",
        "Run a repeatable throughput benchmark on the new NVFP4 draft head.",
        "Search the architecture docs for Redpanda partition rebalance tuning.",
        "Schedule a nightly compression replay job on raw sensor partitions.",
        "Inspect kernel logs on node 4 for PCIe Gen5 retraining warnings.",
    ]
    for i, tp in enumerate(tool_prompts):
        res_tool.append(
            stream_chat(
                args.base_url,
                args.model,
                [
                    {"role": "system", "content": "Select the best tool and explain your rationale clearly."},
                    {"role": "user", "content": tp},
                ],
                temperature=0.2,
                max_tokens=384,
                enable_thinking=False,
                schema_name="tool_call",
                schema=TOOL_SCHEMA,
                seed=2000 + i,
            )
        )
    m1 = fetch_metrics(args.base_url)
    summary_rows.append(summarize("Tool-Call JSON (T=0.2, Think-OFF)", res_tool, m0, m1))

    # 4. Think-ON -> JSON transition (T=0.6)
    m0 = fetch_metrics(args.base_url)
    res_think = []
    for i in range(3):
        tr = TRANSCRIPTS[i]
        res_think.append(
            stream_chat(
                args.base_url,
                args.model,
                [
                    {
                        "role": "system",
                        "content": "Think briefly, then output the structured memory record JSON.",
                    },
                    {"role": "user", "content": f"Notes:\n{tr}"},
                ],
                temperature=0.6,
                max_tokens=2560,
                enable_thinking=True,
                schema_name="memory_consolidation",
                schema=CONSOLIDATION_SCHEMA,
                seed=3000 + i,
            )
        )
    m1 = fetch_metrics(args.base_url)
    summary_rows.append(summarize("Consolidation JSON (T=0.6, Think-ON)", res_think, m0, m1))

    # 5. Mixed Concurrency (1 Constrained JSON + 2 Unconstrained Interactive Prose concurrently)
    m0 = fetch_metrics(args.base_url)
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
        f_json = ex.submit(
            stream_chat,
            args.base_url,
            args.model,
            [
                {"role": "system", "content": "Extract a detailed structured memory record with 5 facts."},
                {"role": "user", "content": f"Notes:\n{TRANSCRIPTS[0]}"},
            ],
            temperature=0.6,
            max_tokens=2048,
            enable_thinking=False,
            schema_name="memory_consolidation",
            schema=CONSOLIDATION_SCHEMA,
            seed=4001,
        )
        f_u1 = ex.submit(
            stream_chat,
            args.base_url,
            args.model,
            [{"role": "user", "content": "Explain how speculative decoding preserves exact target distributions in 300 words."}],
            temperature=0.6,
            max_tokens=512,
            enable_thinking=False,
            seed=4002,
        )
        f_u2 = ex.submit(
            stream_chat,
            args.base_url,
            args.model,
            [{"role": "user", "content": "Explain how LSM-tree compaction balances write amplification and read latency in 300 words."}],
            temperature=0.6,
            max_tokens=512,
            enable_thinking=False,
            seed=4003,
        )
        r_json = f_json.result()
        r_u1 = f_u1.result()
        r_u2 = f_u2.result()
    m1 = fetch_metrics(args.base_url)
    summary_rows.append(summarize("Mixed C=3: Constrained JSON lane", [r_json], m0, m1))
    summary_rows.append(summarize("Mixed C=3: Unconstrained lanes", [r_u1, r_u2], m0, m1))

    total_schema_pass = sum(r["schema_pass"] for r in summary_rows if "Unconstrained" not in r["label"])
    total_schema_runs = sum(r["schema_total"] for r in summary_rows if "Unconstrained" not in r["label"])
    print(f"\nOVERALL SCHEMA EXACTNESS: {total_schema_pass}/{total_schema_runs}")

    if args.output_json:
        with open(args.output_json, "w") as f:
            json.dump({"base_url": args.base_url, "model": args.model, "rows": summary_rows}, f, indent=2)
    return 0 if total_schema_pass == total_schema_runs else 1


if __name__ == "__main__":
    sys.exit(main())
