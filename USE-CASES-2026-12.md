# Muse Glimmer 1.5 30B — use-case playbook and follow-up testing (2026-12-19)

This playbook turns the measured Q4/Q5 baseline audit into per-use-case
recommendations for this machine (RTX 4090 24 GB, 128 GB DDR5-4000, display on
the RTX 4090, Windows 11, llama.cpp b13510) and records the follow-up tests run
to validate each recommendation. Every number was measured on this machine on
2026-12-19 unless marked upstream. Full baseline report:
[MUSE-GLIMMER-15-30B-2026-12.md](MUSE-GLIMMER-15-30B-2026-12.md). Ready-made
server presets and client settings: [PRESETS-2026-12.md](PRESETS-2026-12.md).
Cross-engine Basalt-RTX40 test: [BASALT-2026-12-19.md](BASALT-2026-12-19.md).
CUDA 13 rebuild and 64K–260K context sweep:
[BASALT-CUDA13-2026-12-19.md](BASALT-CUDA13-2026-12-19.md).

## Configurations referenced below

| Short name | Quant / flags | Context | Decode (tok/s) | Peak VRAM / free | Notes |
|---|---|---:|---:|---:|---|
| **Q4-32K** | `UD-Q4_K_XL`, mmproj Q4_K_M on GPU, no drafter | 32,768 | 53.40–53.56 (mean 53.50) | 18,064 / 6,075 MiB | default recommendation; 11.73 s load |
| **Q4-DFlash** | Q4-32K + `dflash-...-Q4_K_M.gguf` (`draft-dflash2`), mmproj GPU | 32,768 | 97.42 (256-token ×3); 103.14 (128-token ×3) | 20,346–20,408 / 3,731–3,793 MiB | +1.75 GiB drafter; validated subset all pass |
| **Q5-32K** | `UD-Q5_K_XL`, mmproj Q4_K_M on GPU, no drafter | 32,768 | 41.00–41.03 (mean 41.02) | 23,248 / 891 MiB | tight headroom; 15.81 s load |
| **Q5-DFlash-CPUproj** | Q5-32K + DFlash + `--no-mmproj-offload` | 32,768 | 82.39 (256-token ×3) | 23,490–23,602 / 537–649 MiB | experimental; CPU vision 20.2 s/image |
| **Q4-262K** | Q4-32K with `-Context 262144`, mmproj GPU | 262,144 | 53.56 | 19,830–19,844 / 4,295–4,309 MiB | tested 180,415-token prefill + vision |
| **Q5-128K-CPUproj** | Q5-32K with `-Context 131072 -NoMmapProjOffload` | 131,072 | ~41 | 21,946–21,966 / 2,173–2,193 MiB | tested 90,368-token prefill; CPU vision slow |

All configs use `--flash-attn on --cache-type-k q8_0 --cache-type-v q8_0
--jinja --parallel 1`, batch 2048 / ubatch 512, 16 threads, sampling temp 1.0 /
top_p 0.95 / top_k 64 / seed 42, and Muse `reasoning_effort` `low` unless noted.
Server helpers: `scripts/start_muse_glimmer.ps1` / `stop_muse_glimmer.ps1`.

## Recommendations by use case

| Use case | Recommended config | Measured evidence / why | Avoid / caveats |
|---|---|---|---|
| **Quick chat, Q&A, summaries, classification** | **Q4-32K** (or **Q4-DFlash** for lowest latency) | Q4 smoke `MUSE_GLIMMER_OK` 1.17 s, JSON 4.45 s, 53.5 tok/s; Q4-DFlash speeds short answers ~2× (reasoning low 7.21 s vs 14.73 s; thinking 1.12 s vs 2.30 s). `low` effort already solved the six-problem suite 6/6 in 14.7 s vs 146.2 s for `xhigh`. | `xhigh` is not needed for simple questions and can spend 7,633 completion tokens/146 s on the six-problem prompt. `reasoning_effort low` still emits `reasoning_content`; leave token budget for it. |
| **Coding assistant / local agent / tool calling** | **Q4-DFlash** when ~3.8 GiB free VRAM is acceptable; else **Q4-32K**. | Tool calls: Q4 low 2/2 (3.01 s), Q4 `xhigh` 2/2 (5.67 s), Q4-DFlash 2/2 (1.31 s), Q5 low 2/2 (3.86 s). Code: `is_prime` 6/6 and `merge_intervals` 8/8 on Q4 and Q5, and on both DFlash suites (1.31–3.04 s). `low`/`medium` for routine edits; docs recommend `high`/`xhigh` for hard coding/agents. | Only short synthetic tasks and single-turn tool calls were tested; no repository-scale agent loop or multi-turn tool execution. Q4-DFlash does not increase Q4 context beyond 32K in the tested config. Keep Q4 for long codebases (below). |
| **Long-context code / logs / retrieval (>32K)** | **Q4-262K** for up to 262K tested; **Q5-128K-CPUproj** for text-only if Q5 quality is wanted. | Q4-262K: 180,415-token prompt prefilled at **2,576 tok/s** (72.1 s) with needle `48217` ✓, decode still **53.56 tok/s**, vision 4/4 in 5.10 s; VRAM 19.8 GiB / 4.3 GiB free. Q5-128K-CPUproj: 90,368 tokens at **2,821 tok/s** (33.4 s), needle ✓; VRAM 21.9 GiB. | Q5-128K with GPU mmproj loads (23,526 MiB used) but prefill collapsed to **249.9 tok/s** (90,368 tokens took 363 s) with 99.9% util at only 136.7 W mean — avoid that combination. Q5 CPU vision takes **19.6 s** just to encode the test image (22.36 s total). 1,048,576-token train context was **not** tested; 262K is the largest tested context. |
| **Vision / screenshot QA / OCR / charts** | **Q4-32K** or **Q4-DFlash** (GPU mmproj); **Q5-32K** if Q5 quality is preferred. | Synthetic PNG QA 4/4 on both: Q4 5.13 s (image prefill 0.60 s), Q5 3.01 s (0.57 s), Q4-DFlash 1.31 s, Q4-262K 5.10 s, Q5-DFlash-CPUproj 4/4 but 20.24 s. Both keep mmproj on GPU at 32K. | Only one synthetic PNG (code `48217` + red circle / blue square / green triangle); no real screenshots/dense documents/charts. Default image cap is 1,024 tokens (model supports 4,096 via `--image-max-tokens`, untested). Avoid CPU mmproj for vision unless VRAM forces it. |
| **Video / screen-recording QA** | **Q4-32K** (GPU mmproj) with generous `max_tokens` (≥1024 for Q5; Q4 used 360). | 3 s synthetic MP4 (code `73915`, 30 frames, 11,578 bytes, `assets/video-test.mp4`): Q4 returned `73915` in **7.55 s** (397 prompt tokens, 360 completion tokens, 0.73 s prompt eval). Q5 with `max_tokens=512` hit the cap while still reasoning (no final answer); with **1024** it returned `73915` in **20.89 s** (397 / 821 tokens). | Single 3 s synthetic clip, not a real screen recording; longer videos and `--video-fps` tuning were not tested. Q5 needs a larger token cap and is ~2.8× slower end-to-end. Keep ffmpeg/ffprobe in PATH. |
| **Maximum interactive throughput** | **Q4-DFlash** | 256-token ×3 decode **76.45–86.78 tok/s Q5-DFlash** vs **94.84–102.45 Q4-DFlash**; Q4-DFlash mean **97.42** vs Q4 baseline **53.50** (+82%). DFlash accepted **451/933 = 48.3%** (Q4) and **467/889 = 52.5%** (Q5) on 256-token runs (128-token probe: 55.3% Q4 / 51.3% Q5). Full Q4 DFlash subset passed (smoke, prefill 3×, reasoning low 6/6, thinking, JSON, code 6/6, code2 8/8, tool 2/2, vision 4/4). | Q4-DFlash peak VRAM 20,346 MiB (3,793 MiB free). Q5-DFlash-CPUproj leaves only 537 MiB free, needs CPU mmproj, vision takes 20.24 s, and its single reasoning-low sample scored 5/6 (`D=3025`) vs 6/6 for Q5 baseline — treat Q5 DFlash as experimental. DFlash acceptance per draft position is not printed by b13510; aggregate only. |
| **Quality-leaning single task (within Muse)** | **Q5-32K** for short text/vision tasks; otherwise stay Q4. | Upstream Unsloth KLD is lower for Q5_K_XL (0.0105) than Q4_K_XL (0.01330 INT4 QAT), but our quick suite did not separate them: both 6/6 at all four efforts; JSON valid, code 6/6, code2 8/8, tool 2/2 and vision 4/4 on both. Q5 is 30% slower decode, 5.55 GiB larger, and leaves 891 MiB VRAM free. | Q5 cannot do fast 128K text with GPU mmproj (prefill collapse above), cannot host DFlash with GPU mmproj, and has no measured quality advantage in this audit. A single Q5+DFlash reasoning-low sample scored 5/6 (`D=3025`); that is one sample at temp 1.0, not proof of Q5 inferiority. Do not assume Q5 is better for your task without testing it. |
| **Multi-app desktop / VRAM headroom** | **Q4-32K** (6.1 GiB free) or **Q4-32K** with `--no-mmproj` if vision is not needed. | Q4 baseline leaves 6,075 MiB free; Q4-DFlash 3,793 MiB; Q5-32K 891 MiB; Q5-DFlash-CPUproj 537 MiB. Only one Muse server on `:18097`; single slot (`--parallel 1`). | Q5/Q5-DFlash should not run alongside other GPU work; no concurrency/parallel-slot benchmark was run for Muse. Keep the desktop's ~1.05 GiB VRAM baseline in mind. |
| **Fastest path to try in OpenCode / API** | **Q4-32K** on `http://127.0.0.1:18097/v1` (alias `muse-glimmer-1.5-30b-ud-q4_k_xl`); enable DFlash if you accept 3.8 GiB free VRAM. | Q4 baseline is the most tested configuration (full suite + long context + vision + video); Q4-DFlash validated subset passed and roughly halves latency. | OpenCode is not configured for Muse in this audit (do not edit `opencode.jsonc` unless asked). The previous local DeepSeek Coder server also uses `:18097`; stop Muse before starting it. Qwen4/Swift `:18099` stays the separate daily-driver stack. |

### How Muse compares with the other local stacks on this PC

Use the separate repositories for their measured details; the table is a
qualitative routing guide for this machine's existing audits:

- **Qwen4-35B-A3B Swift IQ3_S + MTP (Strata, `:18099`)** — the established
  daily OpenCode stack: much higher decode throughput (242.9 tok/s at 128K in
  its audit), 262,144 default context, strong tool/coding results, lower VRAM
  (~19.1–19.7 GiB). Keep it for fast, long-context agent work unless Muse's
  upstream higher agentic benchmark scores (e.g. Terminal-Bench 4.1 34.9 vs
  21.2 per Unsloth/Meta) are the deciding factor for a task.
- **ISTA-DAS-Coder (DeepSeek V4.1, Strata, `:18097`)** — ~20.9 tok/s decode,
  code-focused with high prefill; slower than Muse Q4 but a different model
  family; stop one server before starting the other.
- **Muse Glimmer 1.5 30B** — choose for (a) multimodal image/video work, (b)
  quality-sensitive coding/agent tasks where 32K context is enough (or 262K
  on Q4 without DFlash), and (c) interactive ~53–100 tok/s generation with
  low VRAM pressure on Q4. It is not a drop-in replacement for Swift's
  262K-context daily speed; its long context is Q4-only beyond 32K in our
  tests.
- **DeepSeek `UD-IQ3_XXS`** (llama.cpp/patched Strata) — slower, lower-RAM
  headroom; not recommended over Muse/Qwen4 for normal use.

## Follow-up testing performed (2026-12-19)

All raw JSON/CSV/samples are in `results/muse-glimmer-2026-12/`. Baseline final
files are `muse-q4_k_xl-ctx32768-20261219-201557.*` and
`muse-q5_k_xl-ctx32768-20261219-201203.*`. Follow-up runs:

| Test | Raw files | Result |
|---|---|---|
| Extended decode (128→256 tok ×3, no drafter) | `muse-q4_k_xl-usecase-retest-20261219-204459.*`, `muse-q5_k_xl-usecase-retest-20261219-204717.*` | Q4 53.54 / 53.42 / 53.54 (mean 53.50); Q5 41.04 / 41.00 / 40.97 (mean 41.00) — confirms 128-token result. |
| Reasoning effort sweep (low/medium/high/xhigh) | baseline files + `muse-q4_k_xl-effort-medium-high-20261219-204527.*`, `muse-q5_k_xl-effort-medium-high-20261219-204752.*` | Every arm 6/6 with the exact JSON answer. Q4 tokens/time: low 773/14.73 s, medium 1,727/32.92 s, high 2,351/44.65 s, xhigh 7,633/146.20 s. Q5: low 907/22.38 s, medium 1,458/36.29 s, high 3,348/82.87 s, xhigh 5,050/125.01 s. One sample each at temp 1.0; high/xhigh length is variable, and `xhigh` needs `max_tokens` ≥8192 (4096 truncated). |
| Tool calling (single-turn, two tools) | included in retest files; Q4 xhigh `muse-q4_k_xl-tool-xhigh-20261219-210423.*` | All low runs 2/2 and Q4 xhigh 2/2: `get_weather{city:"Tokyo",unit:"celsius"}` + `read_file{path:"README.md"}`; finish `tool_calls`. Q4 low 3.01 s / 146 tok; Q4 xhigh 5.67 s / 279 tok; Q5 low 3.86 s / 145 tok. No multi-turn execution tested. |
| Second code task (`merge_intervals`, 8 cases) | in retest/DFlash files | 8/8 on Q4, Q5, Q4-DFlash and Q5-DFlash; Q4 2.99 s, Q5 4.49 s, Q4-DFlash 1.31 s, Q5-DFlash 1.56 s. |
| Vision image QA | baseline + `muse-q4_k_xl-ctx262144-vision-decode-20261219-210522.*`, `muse-q5_k_xl-ctx131072-cpummproj-vision-20261219-210001.*`, DFlash subset files | 4/4 on Q4 & Q5 baseline, Q4/Q5 DFlash (Q5 CPU 20.24 s), Q4-262K 5.10 s; Q5-128K-CPUproj 22.36 s (image prefill 19.63 s). |
| Video code QA (3 s MP4, `73915`) | `muse-q4_k_xl-video-20261219-210651.*`, `muse-q5_k_xl-video-20261219-210722.*` (512 cap FAIL), `muse-q5_k_xl-video-1024-20261219-210844.*` (OK), preliminary ad-hoc `muse-q4_k_xl-video-test-20261219-210448.json` | Q4 7.55 s → `73915` ✓. Q5 with 512-token cap hit length while reasoning (no answer); with 1024 cap 20.89 s → `73915` ✓. Video generated by `scripts/make_video_asset.py`; asset sha256 `cc11b68b…db1c2`. |
| Long context Q4 262K | `muse-q4_k_xl-ctx262144-prefill-20261219-205021.*`, `muse-q4_k_xl-ctx262144-vision-decode-20261219-210522.*`, engine/launch logs | 180,415-token prefill 2,576 tok/s, needle ✓, 72.1 s; decode 53.56 mean; vision 4/4 5.10 s; peak VRAM 19,830 MiB / 4,309 free. |
| Long context Q5 128K (GPU vs CPU projector) | `muse-q5_k_xl-ctx131072-prefill-20261219-205213.*`, `muse-q5_k_xl-ctx131072-cpummproj-prefill-20261219-205918.*`, `...-cpummproj-vision-20261219-210001.*`, engine/launch logs | GPU mmproj: loads (23,526 MiB) but 90,368-token prefill collapses to 249.9 tok/s (362 s) — do not use. CPU mmproj: same prompt 2,821 tok/s (33.4 s), needle ✓; vision 4/4 at 19.6 s image prefill/22.36 s total. |
| DFlash validation + extended decode | `muse-q4_k_xl-dflash-usecase-20261219-210058.*`, `muse-q5_k_xl-dflash-cpummproj-usecase-20261219-210204.*`, earlier `...-dflash-decode-...` probes | Q4: 256-token decode 102.45/94.96/94.84 (mean 97.42), accepted 451/933 (48.3%); all subset checks pass (reasoning low 6/6, thinking, JSON, code 6/6, code2 8/8, tool 2/2, vision 4/4 1.31 s, prefill 3/3). Q5: 256-token decode 76.45/83.95/86.78 (mean 82.39), accepted 467/889 (52.5%); subset passes except reasoning low 5/6 (`D=3025` vs 385), vision 4/4 20.24 s CPU, VRAM free min 537 MiB. |
| Identity / caveat checks | baseline files | Both quants answered `"I am Muse Spark, developed by Meta."`; observed only. |
| Real prompts (coding + real screenshot + 67k-token codebase QA) | `real-short-q4-low-20261219-213050.*`, `real-short-q4-high-20261219-213114.*`, `real-short-q4-dflash-low-20261219-213247.*`, `real-short-q5-low-20261219-213328.*`, `real-long-q4-262k-20261219-213421.*`, `real-long-q5-131k-cpummproj-20261219-213521.*` | All pass. Coding: Q4 low 12.72 s, Q4 high 52.37 s, Q4-DFlash 6.27 s, Q5 low 19.30 s. Screenshot 4/4: Q4 low 3.96 s, high 11.36 s, Q4-DFlash 2.10 s, Q5 low 4.99 s. 67,429-token codebase QA 5/5: Q4 262K 25.59 s (3,180 tok/s prefill), Q5 131K CPUproj 31.99 s (2,941 tok/s). Details: [REAL-PROMPTS-2026-12.md](REAL-PROMPTS-2026-12.md). OpenCode option `strata-muse/muse-q4kxl-32k` added and smoke-tested. |

### Cross-engine alternative: Basalt-RTX40 (tested 2026-12-19)

[Basalt-RTX40](BASALT-2026-12-19.md) (Ada fork of upstream Basalt 0.10.0,
self-built source `143e1d220` with CUDA 12.9) ran the byte-exact Meta NVFP4
pack on the same RTX 4090 at 32K and 262K context (`--kv int8 --vision
dynamic --spec 16`), 18,923 MiB VRAM used / 5,216 MiB free at 32K load:

- **Throughput:** 128-token ×3 decode mean **152.23 tok/s** (vs 53.40 Q4 and
  103.14 Q4-DFlash llama.cpp; cross-engine/cross-quant, not A/B);
  `basalt-bench` spec16 conv/struct/prose **146.0 / 547.1 / 108.0 tok/s**,
  spec0 ~49–50 tok/s, 16K prefill 3,057 tok/s.
- **Passed:** identity, JSON, `is_prime` 6/6, `merge_intervals` 8/8, vision
  4/4 (2.01 s), video `73915` (2.18 s, shared FFmpeg 9 DLLs needed), real
  coding 2.88 s, screenshot 4/4 2.16 s, 67,429-token codebase QA 5/5 in
  28.12 s at 262K (prefill 2,610 tok/s vs llama.cpp 3,180; decode 191.1 vs
  46.3 tok/s), six-problem reasoning `xhigh` 6/6 and targeted low/medium/high
  6/6.
- **Gaps:** single-turn two-tool test **1/2** (`read_file` missing; 4/4
  retests got only `get_weather`); one nonce-prefixed `low` six-problem sample
  4/6 (targeted low 6/6 twice). Upstream Basalt 0.10.0 is Blackwell-only; no
  official fork release with Muse existed at test time.
- **CUDA 13 rebuild + 64K–260K context sweep** (`BASALT-CUDA13-2026-12-19.md`):
  same source built with CUDA 13.0.88 / cuBLAS 13.0.2; engine fixtures within
  noise; 262,144-context server suite passed (decode 143.80 mean, vision 4/4
  1.97 s, video `73915` 1.74 s, reasoning low/xhigh 6/6, code 6/6 + 8/8; tool
  still 1/2). Context sweep actual prompts **65,542 / 131,048 / 196,611 /
  259,995 tokens** all passed with prefill **2,614.7 / 2,197.9 / 1,883.4 /
  1,657.0 tok/s** and decode **176.5 / 162.3 / 145.8 / 121.2 tok/s**; walls
  25.58 / 60.21 / 105.05 / 157.66 s; peak 21,265 MiB used / 2,874 free at
  259,995. Real 67,429-token QA 5/5 in 27.04 s. Testing context standard is
  documented in all three audit repos' `AGENTS.md` (64K/128K/256K sweep;
  262,144 default where it fits).

### Interpretation and limits of the testing

- **Quality conclusions are bounded by the suite:** six arithmetic problems,
  one 17×23 probe, one JSON schema, two small code tasks (`is_prime`,
  `merge_intervals`), one single-turn two-tool call, one synthetic image and
  one 3 s video. Quality saturated at `low` for every arm; no benchmark here
  proves Q5_K_XL is more accurate than Q4_K_XL or that DFlash preserves every
  answer (`Q5-DFlash` had one reasoning-low 5/6 sample while baseline Q5 was
  6/6; with one sample at temp 1.0 and a small suite this is not proof of a
  DFlash quality regression, but verify on your own tasks).
- **Single-sample traps observed:** Q5 video with 512 cap failed only because
  reasoning consumed the cap; increasing to 1024 passed. Q5 at 131K with GPU
  mmproj loads and answers but prefill is 10× slower; CPU projector fixes it
  at the cost of 30× slower image encoding. Q5 `xhigh` at 4096 cap truncated;
  8192 finished and passed. Keep budgets generous, especially for reasoning
  and video.
- **Not tested:** 1M context, real long-form video/screen recordings,
  multi-image batches, `--image-max-tokens` >1024, concurrency/parallel slots,
  `f16` KV cache, BF16 mmproj, tool execution/multi-turn agent loops, and
  long-run thermal stability. DFlash acceptance per position and lossless
  equivalence are not available in the b13510 server logs.
- **Sampling:** `reasoning_effort=low` for all fast cells; `medium`/`high`/
  `xhigh` only in the reasoning sweep and Q4 tool xhigh. Muse template has no
  "off"; `low` still emits reasoning tokens that count toward completion.
  `temperature=1.0`, `top_p=0.95`, `top_k=64`, `seed=42`; deterministic
  `temperature=0` for smoke/prefill/vision/video.
- **Machine:** DDR5-4000 (not 5200), RTX 4090 driving display, idle VRAM
  ~1.05 GiB, driver 616.92. Only one server on `:18097` at a time.

## Reproduction commands for the follow-up tests

```powershell
cd D:\Github\muse-glimmer-1.5-30b-rtx4090-audit
$py = 'D:\Strata0213\terminal\current\python\python.exe'
$llama = 'C:\Users\MSI\muse-glimmer-bench\llama-b13510\bin\llama-server.exe'

# Q4 default (32K) + baseline retest (decode 256x3, tool, code2)
.\scripts\start_muse_glimmer.ps1 -Quant Q4_K_XL -Context 32768 -Run
$srvPid = [int](Get-Content .\logs\muse-glimmer-q4_k_xl-ctx32768.pid -Raw).Trim()
& $py scripts\bench_muse_glimmer.py --url http://127.0.0.1:18097 `
  --model muse-glimmer-1.5-30b-ud-q4_k_xl `
  --engine-label "llama.cpp-b13510-Muse-Glimmer-1.5-30B-UD-Q4_K_XL-ctx32768-kv-q8_0-mmproj-Q4_K_M" `
  --config .\logs\muse-glimmer-q4_k_xl-ctx32768-launch.json `
  --server-log .\logs\muse-glimmer-q4_k_xl-ctx32768-stderr.log `
  --llama-server $llama --llama-pid $srvPid --tests decode,tool,code2 `
  --decode-reps 3 --decode-max-tokens 256 --tool-max-tokens 2048 --code2-max-tokens 1024 `
  --out .\results\muse-glimmer-2026-12\muse-q4_k_xl-usecase-<timestamp>.json

# Effort sweep (medium/high; low/xhigh come from the final suite)
& $py scripts\bench_muse_glimmer.py ... --tests reasoning --reasoning-arms medium,high `
  --reasoning-max-tokens 8192 --out .\results\...\muse-q4_k_xl-effort-<timestamp>.json

# Tool xhigh, video, vision
& $py scripts\bench_muse_glimmer.py ... --tests tool --default-effort xhigh --tool-max-tokens 4096 ...
& $py scripts\bench_muse_glimmer.py ... --tests video --video-file assets\video-test.mp4 --video-max-tokens 1024 ...
& $py scripts\bench_muse_glimmer.py ... --tests vision --vision-max-tokens 512 ...
.\scripts\stop_muse_glimmer.ps1 -Label muse-glimmer-q4_k_xl-ctx32768

# Long context Q4 262K
.\scripts\start_muse_glimmer.ps1 -Quant Q4_K_XL -Context 262144 -Run
$srvPid = [int](Get-Content .\logs\muse-glimmer-q4_k_xl-ctx262144.pid -Raw).Trim()
& $py scripts\bench_muse_glimmer.py ... --config .\logs\muse-glimmer-q4_k_xl-ctx262144-launch.json `
  --server-log .\logs\muse-glimmer-q4_k_xl-ctx262144-stderr.log --llama-pid $srvPid `
  --tests vision,decode --decode-reps 3 --decode-max-tokens 128 ...
& $py scripts\bench_muse_glimmer.py ... --tests prefill --prefill-targets 262144 --prefill-max-tokens 512 ...
.\scripts\stop_muse_glimmer.ps1 -Label muse-glimmer-q4_k_xl-ctx262144

# Q5 128K with CPU projector (fast text, slow vision)
.\scripts\start_muse_glimmer.ps1 -Quant Q5_K_XL -Context 131072 -NoMmapProjOffload `
  -Label muse-glimmer-q5_k_xl-ctx131072-cpummproj -Run
.\scripts\start_muse_glimmer.ps1 -Quant Q5_K_XL -Context 32768 -Dflash -NoMmapProjOffload `
  -Label muse-glimmer-q5_k_xl-ctx32768-dflash-cpummproj -Run
```

Current state after the 2026-12-19 CUDA 13 Basalt test: Q4-32K baseline is
running on `http://127.0.0.1:18097/v1` (PID **57160**, alias
`muse-glimmer-1.5-30b-ud-q4_k_xl`, 32K context, no DFlash, 18,187 MiB VRAM
used / 5,952 MiB free). Launch presets are in
[PRESETS-2026-12.md](PRESETS-2026-12.md). OpenCode has four
`strata-muse` options (`muse-q4kxl-32k`, `muse-q4kxl-262k`, `muse-q5kxl-32k`,
`muse-q5kxl-131k`); clean backups are
`opencode.jsonc.bak-before-muse-20261219-clean` (7,766 bytes) and
`opencode.jsonc.bak-before-muse-presets-20261219-223602` (8,848 bytes). All
Q5/DFlash/long-context servers, the Basalt test server on 18098, the DeepSeek
Coder server and the Swift server are stopped. Stop with
`.\scripts\stop_muse_glimmer.ps1 -Label muse-glimmer-q4_k_xl-ctx32768`.
