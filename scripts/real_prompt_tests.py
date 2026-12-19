"""Real-prompt follow-up tests for Muse Glimmer 1.5 (2026-12-19).

Suites:
  short : (1) realistic Python coding task: JSONL access-log summary program,
          executed against a fixed fixture and compared with expected JSON;
          (2) real screenshot QA on assets/screenshot-round2.png (Qwen4
          visual-QA Round 2 page, 1440x900); validated JSON checks.
  long  : codebase retrieval from a real source file (Strata serve/server.py,
          first N chars) asking for five constants spread across the excerpt.

Uses the llama.cpp OpenAI API (non-streaming; server timings included).
Saves raw JSON and CSV. No model files or repository code are modified.
"""

import argparse
import base64
import csv
import datetime as dt
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


def now_iso():
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def sh(cmd, timeout=15):
    try:
        return subprocess.check_output(cmd, timeout=timeout, stderr=subprocess.STDOUT, text=True).strip()
    except Exception as exc:
        return f"ERR:{exc}"


def gpu_line():
    return sh(["nvidia-smi", "--query-gpu=memory.used,memory.free", "--format=csv,noheader"])


def ask(url, payload, timeout):
    t0 = time.time()
    req = urllib.request.Request(
        url.rstrip("/") + "/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": "Bearer local"},
    )
    rec = {"wall_s": None, "status": "OK", "error": "", "http_status": None}
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read().decode("utf-8", "replace")
            j = json.loads(body)
            rec["http_status"] = r.status
            rec["wall_s"] = round(time.time() - t0, 4)
            msg = (j.get("choices") or [{}])[0].get("message") or {}
            rec.update({
                "content": msg.get("content") or "",
                "reasoning_chars": len(msg.get("reasoning_content") or msg.get("reasoning") or ""),
                "reasoning_tail": (msg.get("reasoning_content") or msg.get("reasoning") or "")[-500:],
                "finish_reason": (j.get("choices") or [{}])[0].get("finish_reason"),
                "usage": j.get("usage") or {},
                "timings": j.get("timings") or {},
                "response_id": j.get("id"),
            })
    except urllib.error.HTTPError as exc:
        rec["status"] = "FAIL"
        rec["http_status"] = exc.code
        rec["wall_s"] = round(time.time() - t0, 4)
        rec["error"] = exc.read().decode("utf-8", "replace")[:2000]
    except Exception as exc:
        rec["status"] = "FAIL"
        rec["wall_s"] = round(time.time() - t0, 4)
        rec["error"] = f"{type(exc).__name__}: {exc}"
    return rec


def base_payload(model, messages, max_tokens, effort, temperature):
    return {
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "top_p": 0.95,
        "top_k": 64,
        "min_p": 0.0,
        "seed": 42,
        "stream": False,
        "cache_prompt": False,
        "chat_template_kwargs": {"reasoning_effort": effort},
    }


def strip_fences(text):
    code = (text or "").strip()
    if code.startswith("```"):
        code = re.sub(r"^```[a-zA-Z0-9]*\n?", "", code)
        code = re.sub(r"\n?```\s*$", "", code)
    return code.strip()


CODING_PROMPT = """Write a complete standalone Python 3 program. The program reads a JSON Lines file path from sys.argv[1]. Each valid line is a JSON object with keys: "ts" (string), "level" (string: INFO, WARN or ERROR), "path" (string), "latency_ms" (number). Requirements:
- Ignore blank lines. Count lines that are not valid JSON objects as bad_lines (do not crash).
- total_events = number of valid event objects.
- error_events = number of valid events whose level is "ERROR".
- p95_latency_ms = nearest-rank 95th percentile of latency_ms over valid events: sort latencies ascending, rank = ceil(0.95 * n), take the rank-th value (1-indexed); output as a number.
- top_path = the most frequent path among valid events; if there is a tie, choose the lexicographically smallest path.
- Print ONLY one JSON object to stdout with exactly these keys: total_events, error_events, p95_latency_ms, top_path, bad_lines.
- Use main() and the if __name__ == "__main__": guard. Output ONLY Python code, with no markdown fences and no explanation."""

FIXTURE_VALID = [
    {"ts": "2026-12-19T10:00:00Z", "level": "INFO", "path": "/api/items", "latency_ms": 12.5},
    {"ts": "2026-12-19T10:00:01Z", "level": "INFO", "path": "/api/items", "latency_ms": 15.0},
    {"ts": "2026-12-19T10:00:02Z", "level": "ERROR", "path": "/api/orders", "latency_ms": 120.0},
    {"ts": "2026-12-19T10:00:03Z", "level": "INFO", "path": "/api/users", "latency_ms": 30.0},
    {"ts": "2026-12-19T10:00:04Z", "level": "WARN", "path": "/api/items", "latency_ms": 42.5},
    {"ts": "2026-12-19T10:00:05Z", "level": "INFO", "path": "/health", "latency_ms": 2.0},
    {"ts": "2026-12-19T10:00:06Z", "level": "ERROR", "path": "/api/orders", "latency_ms": 250.0},
    {"ts": "2026-12-19T10:00:07Z", "level": "INFO", "path": "/api/items", "latency_ms": 18.0},
    {"ts": "2026-12-19T10:00:08Z", "level": "INFO", "path": "/api/users", "latency_ms": 25.0},
    {"ts": "2026-12-19T10:00:09Z", "level": "ERROR", "path": "/api/orders", "latency_ms": 75.0},
    {"ts": "2026-12-19T10:00:10Z", "level": "INFO", "path": "/api/items", "latency_ms": 20.0},
    {"ts": "2026-12-19T10:00:11Z", "level": "INFO", "path": "/api/orders", "latency_ms": 35.0},
    {"ts": "2026-12-19T10:00:12Z", "level": "INFO", "path": "/api/users", "latency_ms": 28.0},
    {"ts": "2026-12-19T10:00:13Z", "level": "WARN", "path": "/api/items", "latency_ms": 55.0},
    {"ts": "2026-12-19T10:00:14Z", "level": "INFO", "path": "/health", "latency_ms": 1.5},
    {"ts": "2026-12-19T10:00:15Z", "level": "ERROR", "path": "/api/orders", "latency_ms": 500.0},
    {"ts": "2026-12-19T10:00:16Z", "level": "INFO", "path": "/api/items", "latency_ms": 22.0},
    {"ts": "2026-12-19T10:00:17Z", "level": "INFO", "path": "/api/users", "latency_ms": 27.0},
    {"ts": "2026-12-19T10:00:18Z", "level": "INFO", "path": "/api/orders", "latency_ms": 40.0},
    {"ts": "2026-12-19T10:00:19Z", "level": "INFO", "path": "/api/items", "latency_ms": 45.0},
]


def coding_expected():
    import math
    ev = FIXTURE_VALID
    lats = sorted(float(e["latency_ms"]) for e in ev)
    rank = math.ceil(0.95 * len(lats))
    counts = {}
    for e in ev:
        counts[e["path"]] = counts.get(e["path"], 0) + 1
    top = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
    return {"total_events": len(ev), "error_events": sum(1 for e in ev if e["level"] == "ERROR"),
            "p95_latency_ms": lats[rank - 1], "top_path": top, "bad_lines": 1}


def run_coding(args):
    payload = base_payload(
        args.model, [{"role": "user", "content": CODING_PROMPT}], args.coding_max_tokens,
        args.effort, 1.0)
    rec = ask(args.url, payload, args.timeout)
    rec["prompt_chars"] = len(CODING_PROMPT)
    if rec.get("status") != "OK":
        rec["correct"] = False
        return rec
    code = strip_fences(rec.get("content", ""))
    rec["code_chars"] = len(code)
    rec["code_head"] = code[:800]
    expected = coding_expected()
    rec["expected"] = expected
    fixture = "\n".join(json.dumps(e) for e in FIXTURE_VALID) + "\n{this is not valid json\n\n"
    passed = False
    out_txt = err_txt = ""
    try:
        with tempfile.TemporaryDirectory(prefix="muse-real-code-") as td:
            py = os.path.join(td, "logsum.py")
            fx = os.path.join(td, "input.jsonl")
            open(py, "w", encoding="utf-8").write(code)
            open(fx, "w", encoding="utf-8").write(fixture)
            pr = subprocess.run([sys.executable, py, fx], capture_output=True, text=True, timeout=30)
            out_txt = (pr.stdout or "").strip()
            err_txt = (pr.stderr or "").strip()
            if pr.returncode == 0 and out_txt:
                try:
                    got = json.loads(out_txt)
                    passed = all(got.get(k) == expected[k] for k in expected)
                    if not passed:
                        rec["mismatch"] = {k: {"got": got.get(k), "want": expected[k]} for k in expected if got.get(k) != expected[k]}
                except Exception as exc:
                    rec["mismatch"] = f"stdout not JSON: {exc}"
            else:
                rec["error"] = f"program exit={pr.returncode} stderr={err_txt[:800]}"
    except Exception as exc:
        rec["error"] = f"{type(exc).__name__}: {exc}"
    rec["stdout"] = out_txt[:800]
    rec["stderr"] = err_txt[:800]
    rec["correct"] = passed
    return rec


SCREENSHOT_PROMPT = (
    "Look at this screenshot of a local web page and reply with ONLY a JSON object with exactly "
    'these keys: "scene" (one short sentence describing the main visual scene), '
    '"mechanical_pod_visible" (boolean), "has_humans_or_animals" (boolean), '
    '"hud_visible" (boolean). No markdown fences, no commentary.'
)


def run_screenshot(args):
    path = os.path.abspath(args.screenshot)
    blob = open(path, "rb").read()
    b64 = base64.b64encode(blob).decode("ascii")
    messages = [{"role": "user", "content": [
        {"type": "image_url", "image_url": {"url": "data:image/png;base64," + b64}},
        {"type": "text", "text": SCREENSHOT_PROMPT},
    ]}]
    payload = base_payload(args.model, messages, args.screenshot_max_tokens, args.effort, 0.0)
    rec = ask(args.url, payload, args.timeout)
    rec["image_path"] = path
    rec["image_bytes"] = len(blob)
    rec["image_sha256"] = hashlib.sha256(blob).hexdigest()
    rec["expected"] = {"mechanical_pod_visible": True, "has_humans_or_animals": False,
                       "hud_visible": True, "scene_keywords": ["water", "slalom", "gate", "pod", "channel", "ring"]}
    if rec.get("status") != "OK":
        rec["correct"] = 0
        rec["of"] = 4
        return rec
    content = rec.get("content", "").strip()
    match = None
    for m in re.finditer(r"\{[^{}]*\}", content):
        try:
            obj = json.loads(m.group(0))
        except Exception:
            continue
        if isinstance(obj, dict) and {"scene", "mechanical_pod_visible", "has_humans_or_animals", "hud_visible"} <= set(obj):
            match = obj
            break
    rec["answer_json"] = match
    checks = []
    if match:
        checks = [
            bool(match.get("mechanical_pod_visible")) is True,
            bool(match.get("has_humans_or_animals")) is False,
            bool(match.get("hud_visible")) is True,
            any(k in str(match.get("scene", "")).lower() for k in rec["expected"]["scene_keywords"]),
        ]
    rec["correct"] = sum(1 for c in checks if c)
    rec["of"] = 4
    rec["parse_error"] = "" if match else "no JSON object with expected keys in content"
    return rec


def default_corpus_file():
    """Resolve long corpus path from env or scripts/config.local.json."""
    env = os.environ.get("MUSE_LONG_CORPUS_FILE")
    if env and env.strip():
        return env.strip()
    cfg_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.local.json")
    try:
        with open(cfg_path, encoding="utf-8-sig") as fh:
            cfg = json.load(fh)
        val = cfg.get("long_corpus_file")
        if isinstance(val, str) and val.strip():
            return val.strip()
    except Exception:
        pass
    return ""


LONG_QUESTIONS = [
    ("answer_room_min_cap", r"^ANSWER_ROOM_MIN_CAP\s*=\s*(\d+)", lambda m: int(m.group(1))),
    ("image_url_max_mib", r"^IMAGE_URL_MAX\s*=\s*(\d+)\s*<<\s*(\d+)", lambda m: (int(m.group(1)) << int(m.group(2))) >> 20),
    ("split_max_lanes", r"^SPLIT_MAX_LANES\s*=\s*(\d+)", lambda m: int(m.group(1))),
    ("ds41_slot_gb_default", r'^DS41_SLOT_GB_DEFAULT\s*=\s*"([^"]+)"', lambda m: m.group(1)),
    ("openai_max_stop", r"^OPENAI_MAX_STOP\s*=\s*(\d+)", lambda m: int(m.group(1))),
]
LONG_PROMPT_TMPL = """Read the following excerpt of Strata's serve/server.py. Answer in JSON only, with exactly these keys: {keys}. Reply with ONLY the JSON object, no markdown fences, no commentary.

--- BEGIN CODE EXCERPT ---
{corpus}
--- END CODE EXCERPT ---"""


def run_long(args):
    text = open(args.corpus_file, encoding="utf-8").read()[:args.corpus_chars]
    expected = {}
    for key, pat, conv in LONG_QUESTIONS:
        m = re.search(pat, text, re.M)
        if not m:
            raise RuntimeError(f"fact {key} not found in {args.corpus_chars}-char corpus slice")
        expected[key] = conv(m)
    keys = ", ".join(f'"{k}"' for k, _, _ in LONG_QUESTIONS)
    prompt = LONG_PROMPT_TMPL.format(keys=keys, corpus=text)
    payload = base_payload(args.model, [{"role": "user", "content": prompt}], args.long_max_tokens, args.effort, 0.0)
    rec = ask(args.url, payload, args.timeout)
    rec["corpus_path"] = args.corpus_file
    rec["corpus_chars"] = len(text)
    rec["corpus_sha256"] = hashlib.sha256(text.encode("utf-8")).hexdigest()
    rec["prompt_chars"] = len(prompt)
    rec["expected"] = expected
    if rec.get("status") != "OK":
        rec["correct"] = 0
        rec["of"] = len(expected)
        return rec
    content = rec.get("content", "").strip()
    match = None
    for m in re.finditer(r"\{[^{}]*\}", content):
        try:
            obj = json.loads(m.group(0))
        except Exception:
            continue
        if isinstance(obj, dict) and set(expected) <= set(obj):
            match = obj
            break
    rec["answer_json"] = match
    passed = 0
    if match:
        for k, want in expected.items():
            got = match.get(k)
            if str(got) == str(want):
                passed += 1
    rec["correct"] = passed
    rec["of"] = len(expected)
    rec["parse_error"] = "" if match else "no JSON object with expected keys in content"
    return rec


def main():
    ap = argparse.ArgumentParser(description="Muse Glimmer real-prompt tests")
    ap.add_argument("--url", default="http://127.0.0.1:18097")
    ap.add_argument("--model", default="muse-glimmer-1.5-30b-ud-q4_k_xl")
    ap.add_argument("--engine-label", default="")
    ap.add_argument("--suite", choices=["short", "long"], default="short")
    ap.add_argument("--effort", default="low")
    ap.add_argument("--config", default="")
    ap.add_argument("--server-log", default="")
    ap.add_argument("--screenshot", default="assets/screenshot-round2.png")
    ap.add_argument("--coding-max-tokens", type=int, default=2048)
    ap.add_argument("--screenshot-max-tokens", type=int, default=1024)
    ap.add_argument("--long-max-tokens", type=int, default=1024)
    ap.add_argument("--corpus-file", default="",
                    help="source file for --suite long (or set MUSE_LONG_CORPUS_FILE / "
                         "long_corpus_file in scripts/config.local.json)")
    ap.add_argument("--corpus-chars", type=int, default=280000)
    ap.add_argument("--timeout", type=float, default=900.0)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    if args.suite == "long":
        if not args.corpus_file:
            args.corpus_file = default_corpus_file()
        if not args.corpus_file:
            raise SystemExit(
                "Missing --corpus-file for --suite long. Pass --corpus-file PATH, set "
                "MUSE_LONG_CORPUS_FILE, or copy scripts/config.example.json to "
                "scripts/config.local.json and set 'long_corpus_file'."
            )

    out_path = os.path.abspath(args.out)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    base_csv = os.path.splitext(out_path)[0] + ".csv"
    before = gpu_line()
    result = {
        "schema_version": 1,
        "kind": "muse-glimmer-real-prompts",
        "suite": args.suite,
        "created_at": now_iso(),
        "metadata": {
            "url": args.url,
            "model": args.model,
            "engine_label": args.engine_label,
            "effort": args.effort,
            "config": args.config,
            "server_log": args.server_log,
            "gpu_before": before,
            "gpu_after_request": None,
            "platform": platform.platform(),
            "python": platform.python_version(),
        },
        "tests": {},
    }
    if args.suite == "short":
        result["tests"]["coding"] = run_coding(args)
        print("coding", "OK" if result["tests"]["coding"].get("correct") else "FAIL",
              "wall_s=", result["tests"]["coding"].get("wall_s"),
              "comp=", (result["tests"]["coding"].get("usage") or {}).get("completion_tokens"), flush=True)
        result["tests"]["screenshot"] = run_screenshot(args)
        print("screenshot", result["tests"]["screenshot"].get("correct"), "/4",
              "wall_s=", result["tests"]["screenshot"].get("wall_s"),
              "content=", repr((result["tests"]["screenshot"].get("content") or "")[:180]), flush=True)
    else:
        result["tests"]["long_context"] = run_long(args)
        t = result["tests"]["long_context"]
        print("long_context", t.get("correct"), "/", t.get("of"),
              "wall_s=", t.get("wall_s"),
              "prompt_tokens=", (t.get("usage") or {}).get("prompt_tokens"), flush=True)
    result["metadata"]["gpu_after_request"] = gpu_line()
    result["updated_at"] = now_iso()
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=2, ensure_ascii=False)
    rows = []
    for name, r in result["tests"].items():
        tm = r.get("timings") or {}
        rows.append({
            "test": name, "status": r.get("status"), "correct": r.get("correct"), "of": r.get("of"),
            "wall_s": r.get("wall_s"), "prompt_tokens": (r.get("usage") or {}).get("prompt_tokens"),
            "completion_tokens": (r.get("usage") or {}).get("completion_tokens"),
            "reasoning_chars": r.get("reasoning_chars"), "finish_reason": r.get("finish_reason"),
            "prompt_tok_s": tm.get("prompt_per_second"), "decode_tok_s": tm.get("predicted_per_second"),
            "error": r.get("error") or r.get("parse_error") or "",
        })
    with open(base_csv, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print("saved", out_path, flush=True)


if __name__ == "__main__":
    main()
