#!/usr/bin/env python3
"""Strict think-off & positive-control regression gate for OpenAI-compatible endpoints.

Verifies that all common client think-off request shapes produce strictly
`reasoning_tokens == 0` and zero leaked `reasoning_content`, while confirming
that an explicit thinking-on control (`reasoning_effort="low"`) still emits
reasoning tokens when requested.

Checks (8 total):
  1. reasoning_effort="none" (OpenAI style)
  2. thinking={"type": "disabled"} (Anthropic-style object on Chat Completions)
  3. thinking=false (boolean top-level)
  4. chat_template_kwargs={"enable_thinking": false} (vLLM / SGLang style)
  5. reasoning={"enabled": false} (OpenRouter style)
  6. Strict json_schema extraction + reasoning_effort="none"
  7. Tool calling + reasoning_effort="none" (verifies tool_calls still fire with rtok=0)
  8. Positive control: reasoning_effort="low" (verifies thinking still works when enabled)

Usage:
  python3 check_think_off.py --base-url http://127.0.0.1:8011/v1 --model <model>
"""

import argparse
import json
import sys
import urllib.request


def post_chat(base_url: str, payload: dict, timeout: float = 120.0) -> dict:
    req = urllib.request.Request(
        f"{base_url.rstrip('/')}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def reasoning_tokens(resp: dict) -> int:
    usage = resp.get("usage") or {}
    details = usage.get("completion_tokens_details") or {}
    return int(details.get("reasoning_tokens") or 0)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="http://127.0.0.1:8000/v1")
    ap.add_argument("--model", required=True)
    ap.add_argument("--timeout", type=float, default=120.0)
    args = ap.parse_args()

    prompt_math = "A server handles 140 requests/sec across 4 workers. How many requests/sec per worker? Reply concisely."
    fact_schema = {
        "type": "json_schema",
        "json_schema": {
            "name": "fact_extraction",
            "strict": True,
            "schema": {
                "type": "object",
                "properties": {
                    "facts": {
                        "type": "array",
                        "items": {"type": "string"},
                    }
                },
                "required": ["facts"],
                "additionalProperties": False,
            },
        },
    }
    weather_tool = [
        {
            "type": "function",
            "function": {
                "name": "get_weather",
                "description": "Get the current weather for a city.",
                "parameters": {
                    "type": "object",
                    "properties": {"city": {"type": "string"}},
                    "required": ["city"],
                },
            },
        }
    ]

    checks = [
        (
            "1_reasoning_effort_none",
            {
                "model": args.model,
                "messages": [{"role": "user", "content": prompt_math}],
                "max_tokens": 96,
                "temperature": 0.0,
                "reasoning_effort": "none",
            },
            "off",
        ),
        (
            "2_thinking_disabled_obj",
            {
                "model": args.model,
                "messages": [{"role": "user", "content": prompt_math}],
                "max_tokens": 96,
                "temperature": 0.0,
                "thinking": {"type": "disabled"},
            },
            "off",
        ),
        (
            "3_thinking_false_bool",
            {
                "model": args.model,
                "messages": [{"role": "user", "content": prompt_math}],
                "max_tokens": 96,
                "temperature": 0.0,
                "thinking": False,
            },
            "off",
        ),
        (
            "4_chat_template_kwargs",
            {
                "model": args.model,
                "messages": [{"role": "user", "content": prompt_math}],
                "max_tokens": 96,
                "temperature": 0.0,
                "chat_template_kwargs": {"enable_thinking": False},
            },
            "off",
        ),
        (
            "5_reasoning_enabled_false",
            {
                "model": args.model,
                "messages": [{"role": "user", "content": prompt_math}],
                "max_tokens": 96,
                "temperature": 0.0,
                "reasoning": {"enabled": False},
            },
            "off",
        ),
        (
            "6_strict_json_schema",
            {
                "model": args.model,
                "messages": [
                    {
                        "role": "user",
                        "content": "Extract facts as JSON from: Alice migrated the primary database to NVMe on Tuesday.",
                    }
                ],
                "max_tokens": 128,
                "temperature": 0.0,
                "reasoning_effort": "none",
                "response_format": fact_schema,
            },
            "json",
        ),
        (
            "7_tool_call_think_off",
            {
                "model": args.model,
                "messages": [{"role": "user", "content": "What is the weather in Boston right now?"}],
                "max_tokens": 96,
                "temperature": 0.0,
                "reasoning_effort": "none",
                "tools": weather_tool,
            },
            "tool",
        ),
        (
            "8_control_reasoning_low",
            {
                "model": args.model,
                "messages": [{"role": "user", "content": "What is 17 * 23? Show your final answer."}],
                "max_tokens": 256,
                "temperature": 0.0,
                "reasoning_effort": "low",
            },
            "on",
        ),
    ]

    passed = 0
    for name, payload, mode in checks:
        try:
            resp = post_chat(args.base_url, payload, timeout=args.timeout)
            msg = resp["choices"][0]["message"]
            rtok = reasoning_tokens(resp)
            rc = msg.get("reasoning_content") or ""
            content = msg.get("content") or ""
            tool_calls = msg.get("tool_calls") or []

            ok = True
            detail = f"rtok={rtok}"
            if mode in ("off", "json", "tool"):
                if rtok != 0 or rc.strip():
                    ok = False
                    detail += f" LEAKED(rc_len={len(rc)})"
            if mode == "json":
                parsed = json.loads(content)
                if not isinstance(parsed.get("facts"), list) or not parsed["facts"]:
                    ok = False
                    detail += " BAD_JSON"
                else:
                    detail += f" json_facts={len(parsed['facts'])}"
            elif mode == "tool":
                if not tool_calls:
                    ok = False
                    detail += " NO_TOOL_CALL"
                else:
                    detail += f" tool={tool_calls[0]['function']['name']}"
            elif mode == "on":
                if rtok <= 0 and not rc.strip():
                    ok = False
                    detail += " NO_THINKING_ON_CONTROL"

            status = "PASS" if ok else "FAIL"
            if ok:
                passed += 1
            print(f"[{status}] {name:28s} {detail}")
        except Exception as exc:
            print(f"[FAIL] {name:28s} error={exc}")

    print(f"\nSummary: {passed}/{len(checks)} checks passed")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
