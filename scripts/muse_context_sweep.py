"""Muse Glimmer 1.5 long-context sweep: needle retrieval at 64K-260K scale.

Sends deterministic `make_prompt` needle documents at requested prompt-token
targets (calibrated against the server's own template/tokenizer), streams a
short answer request, and records actual prompt/completion tokens, prefill and
decode speed, needle correctness, and GPU/RAM samples. Works against any
OpenAI-compatible endpoint exposing /apply-template and /tokenize (tested with
Basalt-RTX40 on port 18098).
"""

import argparse
import csv
import datetime as dt
import json
import os
import platform
import sys
import threading
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bench_muse_glimmer import NEEDLE_CODE, gpu_query, make_prompt, ram_query  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


def now_iso():
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def post_json(url, path, payload, timeout):
    req = urllib.request.Request(
        url.rstrip("/") + path,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": "Bearer local"},
    )
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read().decode("utf-8", "replace")
            return {"status": "OK", "http_status": r.status, "json": json.loads(body), "wall_s": round(time.time() - t0, 4)}
    except urllib.error.HTTPError as exc:
        return {"status": "FAIL", "http_status": exc.code, "error": exc.read().decode("utf-8", "replace")[:3000],
                "wall_s": round(time.time() - t0, 4)}
    except Exception as exc:
        return {"status": "FAIL", "http_status": None, "error": f"{type(exc).__name__}: {exc}",
                "wall_s": round(time.time() - t0, 4)}


def count_prompt_tokens(url, model, content, effort, max_tokens, timeout):
    """Exact rendered prompt tokens via /apply-template + /tokenize."""
    template_payload = {
        "model": model,
        "messages": [{"role": "user", "content": content}],
        "max_tokens": max_tokens,
        "chat_template_kwargs": {"reasoning_effort": effort},
    }
    t = post_json(url, "/apply-template", template_payload, timeout)
    if t.get("status") != "OK":
        return None, f"apply-template failed: {t.get('error')}"
    rendered = (t.get("json") or {}).get("prompt")
    if not isinstance(rendered, str):
        return None, "apply-template returned no prompt"
    k = post_json(url, "/tokenize", {"content": rendered, "parse_special": True}, timeout)
    if k.get("status") != "OK":
        return None, f"tokenize failed: {k.get('error')}"
    toks = (k.get("json") or {}).get("tokens")
    if not isinstance(toks, list):
        return None, "tokenize returned no tokens"
    return len(toks), ""


class Sampler(threading.Thread):
    def __init__(self, interval, out_csv):
        super().__init__(daemon=True)
        self.interval = interval
        self.out_csv = out_csv
        self.cell = "idle_before"
        self.samples = []
        self.stop_evt = threading.Event()

    def run(self):
        while not self.stop_evt.is_set():
            g = gpu_query()
            r = ram_query()
            s = {
                "time": now_iso(), "cell": self.cell,
                "gpu_used_mib": g.get("memory_used_mib"), "gpu_free_mib": g.get("memory_free_mib"),
                "gpu_util_pct": g.get("util_pct"), "gpu_power_w": g.get("power_w"),
                "gpu_temp_c": g.get("temp_c"), "ram_used_gib": r.get("used_gib"),
                "ram_avail_gib": r.get("avail_gib"),
            }
            self.samples.append(s)
            self.stop_evt.wait(self.interval)

    def summary(self, cell):
        rows = [s for s in self.samples if s["cell"] == cell]
        def vals(key):
            return [float(s[key]) for s in rows if s.get(key) is not None]
        def agg(key):
            v = vals(key)
            return None if not v else {"min": min(v), "max": max(v), "mean": round(sum(v) / len(v), 2)}
        return {"samples": len(rows), "gpu_used_mib": agg("gpu_used_mib"), "gpu_free_mib": agg("gpu_free_mib"),
                "gpu_power_w": agg("gpu_power_w"), "gpu_temp_c": agg("gpu_temp_c"), "ram_used_gib": agg("ram_used_gib")}

    def write_csv(self):
        rows = [s for s in self.samples if s.get("gpu_used_mib") is not None]
        if not rows:
            return
        with open(self.out_csv, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)

    def stop(self):
        self.stop_evt.set()


def main():
    ap = argparse.ArgumentParser(description="Muse Glimmer 1.5 calibrated long-context needle sweep")
    ap.add_argument("--url", default="http://127.0.0.1:18098")
    ap.add_argument("--model", default="Muse Glimmer 1.5 30B NVFP4")
    ap.add_argument("--engine-label", default="")
    ap.add_argument("--targets", type=int, nargs="+", default=[65536, 131072, 196608, 258000],
                    help="target rendered prompt tokens (calibrated against server tokenizer)")
    ap.add_argument("--max-context", type=int, default=0, help="server configured max context (metadata)")
    ap.add_argument("--max-tokens", type=int, default=512)
    ap.add_argument("--effort", default="low")
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--top-p", type=float, default=0.95)
    ap.add_argument("--top-k", type=int, default=64)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--timeout", type=float, default=3600.0)
    ap.add_argument("--sampler-interval", type=float, default=1.0)
    ap.add_argument("--config", default="")
    ap.add_argument("--server-log", default="")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    out_path = os.path.abspath(args.out)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    base_csv = os.path.splitext(out_path)[0] + ".csv"
    samples_csv = os.path.splitext(out_path)[0] + "-samples.csv"
    cfg = None
    if args.config and os.path.isfile(args.config):
        try:
            cfg = json.load(open(args.config, encoding="utf-8-sig"))
        except Exception:
            cfg = None

    models = post_json(args.url, "/v1/models", {}, 15)
    result = {
        "schema_version": 1,
        "suite": "muse-glimmer-15-long-context-sweep",
        "created_at": now_iso(),
        "metadata": {
            "url": args.url, "model": args.model, "engine_label": args.engine_label,
            "targets": args.targets, "max_context": args.max_context, "max_tokens": args.max_tokens,
            "effort": args.effort, "sampling": {"temperature": args.temperature, "top_p": args.top_p,
                                                  "top_k": args.top_k, "seed": args.seed},
            "protocol": {
                "prompt": "make_prompt(target_gen, seed=10+idx) with nonce prefix; needle=48217 near middle",
                "calibration": "server /apply-template + /tokenize; one-step scale correction to target +/-1%",
                "cache": "unique nonce prefix per request; record reused tokens",
                "needle_expected": NEEDLE_CODE,
            },
            "system": {"platform": platform.platform(), "python": platform.python_version(),
                       "gpu": gpu_query(), "ram": ram_query()},
            "config": cfg, "models": models.get("json") if models.get("status") == "OK" else models,
        },
        "runs": [],
    }

    def persist():
        result["updated_at"] = now_iso()
        tmp = out_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(result, fh, indent=2, ensure_ascii=False)
        os.replace(tmp, out_path)
        fields = ["target", "status", "calibrated_prompt_tokens", "prompt_tokens", "completion_tokens",
                  "reasoning_tokens", "prefill_tok_s", "decode_tok_s", "prompt_ms", "total_s",
                  "finish_reason", "correct", "peak_gpu_used_mib", "min_gpu_free_mib", "peak_ram_used_gib",
                  "error"]
        with open(base_csv, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=fields)
            w.writeheader()
            for r in result["runs"]:
                sm = r.get("sampling", {})
                w.writerow({
                    "target": r.get("target"), "status": r.get("status"),
                    "calibrated_prompt_tokens": r.get("calibrated_prompt_tokens"),
                    "prompt_tokens": r.get("prompt_tokens"), "completion_tokens": r.get("completion_tokens"),
                    "reasoning_tokens": r.get("reasoning_tokens"), "prefill_tok_s": r.get("prefill_tok_s"),
                    "decode_tok_s": r.get("decode_tok_s"), "prompt_ms": (r.get("timings") or {}).get("prompt_ms"),
                    "total_s": r.get("total_s"), "finish_reason": r.get("finish_reason"),
                    "correct": r.get("correct"),
                    "peak_gpu_used_mib": (sm.get("gpu_used_mib") or {}).get("max"),
                    "min_gpu_free_mib": (sm.get("gpu_free_mib") or {}).get("min"),
                    "peak_ram_used_gib": (sm.get("ram_used_gib") or {}).get("max"),
                    "error": (r.get("error") or "")[:300],
                })

    sampler = Sampler(args.sampler_interval, samples_csv)
    sampler.cell = "idle_before"
    sampler.start()
    time.sleep(max(1.0, args.sampler_interval))
    try:
        for idx, target in enumerate(args.targets, 1):
            cell = f"target_{target}"
            sampler.cell = cell
            nonce = os.urandom(5).hex()
            prompt_content = ""
            calibrated, cal_err = None, ""
            # Initial calibration guess: filler text is ~5.64 chars/token, while
            # make_prompt multiplies target by 4.0 chars; ~1.41x target_gen is a
            # good first estimate for rendered tokens.
            gen_target = int(target * 1.412)
            for attempt in range(4):
                base_prompt = make_prompt(gen_target, seed=10 + idx)
                content = f"Benchmark nonce {nonce}.\n{base_prompt}"
                n, cal_err = count_prompt_tokens(args.url, args.model, content, args.effort, args.max_tokens, 60)
                if n is None:
                    break
                calibrated = n
                if abs(n - target) <= max(128, int(target * 0.005)):
                    break
                gen_target = max(1000, int(gen_target * (target / n)))
            if calibrated is None:
                row = {"target": target, "status": "FAIL", "error": f"calibration: {cal_err}",
                       "gpu_before": gpu_query(), "gpu_after": gpu_query()}
                result["runs"].append(row)
                print(f"target={target} FAIL calibration: {cal_err}", flush=True)
                persist()
                continue
            prompt_content = content
            payload = {
                "model": args.model,
                "messages": [{"role": "user", "content": prompt_content}],
                "max_tokens": args.max_tokens,
                "temperature": args.temperature,
                "top_p": args.top_p,
                "top_k": args.top_k,
                "min_p": 0.0,
                "seed": args.seed,
                "stream": False,
                "cache_prompt": False,
                "chat_template_kwargs": {"reasoning_effort": args.effort},
            }
            g_before = gpu_query()
            t0 = time.time()
            res = post_json(args.url, "/v1/chat/completions", payload, args.timeout)
            wall = round(time.time() - t0, 4)
            g_after = gpu_query()
            row = {
                "target": target, "status": res.get("status"), "http_status": res.get("http_status"),
                "error": res.get("error", ""), "wall_s": wall,
                "calibrated_prompt_tokens": calibrated, "prompt_chars": len(prompt_content),
                "target_gen": gen_target, "nonce": nonce, "effort": args.effort,
                "gpu_before": g_before, "gpu_after": g_after,
            }
            if res.get("status") == "OK":
                j = res["json"]
                choice = (j.get("choices") or [{}])[0]
                msg = choice.get("message") or {}
                content = msg.get("content") or ""
                reasoning = msg.get("reasoning_content") or msg.get("reasoning") or ""
                usage = j.get("usage") or {}
                tm = j.get("timings") or {}
                row.update({
                    "prompt_tokens": usage.get("prompt_tokens"),
                    "completion_tokens": usage.get("completion_tokens"),
                    "reasoning_tokens": (usage.get("completion_tokens_details") or {}).get("reasoning_tokens"),
                    "finish_reason": choice.get("finish_reason"),
                    "content": content, "reasoning_chars": len(reasoning), "reasoning_tail": reasoning[-600:],
                    "usage": usage, "timings": tm,
                    "prefill_tok_s": tm.get("prompt_per_second"),
                    "decode_tok_s": tm.get("predicted_per_second"),
                    "ttft_source_ms": tm.get("prompt_ms"),
                    "total_s": wall, "correct": NEEDLE_CODE in content,
                })
                row["status"] = "OK" if row["correct"] and row.get("finish_reason") == "stop" else "FAIL"
                if row["status"] == "FAIL":
                    row["error"] = "needle code mismatch or non-stop finish"
            row["sampling"] = sampler.summary(cell)
            result["runs"].append(row)
            print(f"target={target} status={row['status']} prompt={row.get('prompt_tokens')} "
                  f"prefill={row.get('prefill_tok_s')} tok/s dec={row.get('decode_tok_s')} tok/s "
                  f"wall={wall}s correct={row.get('correct')} err={str(row.get('error'))[:100]}", flush=True)
            persist()
    finally:
        sampler.cell = "idle_after"
        time.sleep(max(1.0, args.sampler_interval))
        sampler.stop()
        sampler.join(timeout=5)
        sampler.write_csv()
        result["sampling_summary"] = {
            "idle_before": sampler.summary("idle_before"),
            "idle_after": sampler.summary("idle_after"),
            "cells": {r["target"]: r.get("sampling", {}) for r in result["runs"]},
            "samples_csv": samples_csv,
        }
        persist()
        print("saved", out_path, flush=True)


if __name__ == "__main__":
    main()
