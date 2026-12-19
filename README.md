# Muse Glimmer 1.5 30B on one RTX 4090 + 128 GB RAM — UD-Q4_K_XL vs UD-Q5_K_XL audit

Audit of **Muse Glimmer 1.5 30B** (`unsloth/Muse-Glimmer-1.5-30B-GGUF`,
revision `2f2d818a542e31d00203291df69713c8fbbf11bf`) on an RTX 4090 24 GB,
128 GB DDR5 and an i9-13900K under Windows 11. Every number here was measured
on this machine unless marked upstream.

**Verdict:** Both quantizations run fully on the GPU with llama.cpp **b13510**
at 32,768 context, q8_0 KV cache and the Q4_K_M vision projector.
**`UD-Q4_K_XL` decodes 53.35–53.44 tok/s** (mean **53.40**) and
**`UD-Q5_K_XL` decodes 41.01–41.03 tok/s** (mean **41.02**): Q4 is **30%
faster** and leaves **6.1 GiB VRAM free** versus 891 MiB for Q5. Prefill
reaches **2,067–3,471 tok/s** across 564–22,719-token prompts, and both quants
passed the six-problem reasoning suite at `low` and `xhigh`, the 17×23 probe,
strict JSON, `is_prime` code execution and the 4-field image QA. Optional
**DFlash-2** roughly doubles decode (**103 tok/s Q4**, **80 tok/s Q5**) but
Q5 needs `--no-mmproj-offload` to fit and leaves only 649 MiB VRAM free.

Full report: [MUSE-GLIMMER-15-30B-2026-12.md](MUSE-GLIMMER-15-30B-2026-12.md).

Use-case recommendations and follow-up validation: [USE-CASES-2026-12.md](USE-CASES-2026-12.md). Real-prompt checks and the OpenCode options are in [REAL-PROMPTS-2026-12.md](REAL-PROMPTS-2026-12.md). Ready-made server presets and client settings are in [PRESETS-2026-12.md](PRESETS-2026-12.md). Cross-engine follow-up on Basalt-RTX40 is in [BASALT-2026-12-19.md](BASALT-2026-12-19.md); the CUDA 13 rebuild and 64K–260K context sweep are in [BASALT-CUDA13-2026-12-19.md](BASALT-CUDA13-2026-12-19.md).

## Machine state at measurement

- RTX 4090 24 GB (24,563 MiB, driver 616.92); **display on the RTX 4090**
  (1920×1080@60; Intel UHD 770 idle); desktop idle VRAM ~1.05 GiB.
- 4×32 GB Corsair DDR5-5200 running at **4000 MT/s** (not the 5200 audit
  baseline); i9-13900K 24C/32T; 127.7 GiB visible RAM; Windows 11.
- Engine: **llama.cpp b13510** (`1.2.0-dev`, build 13510, commit `7ba3a0f95`,
  Clang 22.1.8, Windows CUDA 12.4 release) in
  `C:\Users\MSI\muse-glimmer-bench\llama-b13510\bin`.
- Models in `D:\llm-models\Muse-Glimmer-1.5-30B-GGUF\` (41,011,614,304 bytes
  / 38.20 GiB total, SHA-256 verified):

| Component | Size | Notes |
|---|---:|---|
| `Muse-Glimmer-1.5-30B-UD-Q4_K_XL.gguf` | 14.61 GiB (15.69 GB) | Q4_K-Small, 4.50 BPW; INT4 QAT conversion |
| `Muse-Glimmer-1.5-30B-UD-Q5_K_XL.gguf` | 20.28 GiB (21.78 GB) | Q5_K-Medium, 6.25 BPW |
| `mmproj-Muse-Glimmer-1.5-30B-Q4_K_M.gguf` | 1.55 GiB | vision projector (Q4_K_M, INT4 exact per docs) |
| `dflash-Muse-Glimmer-1.5-30B-Q4_K_M.gguf` | 1.75 GiB | optional DFlash-2 drafter |

## Measured results (same config for both quants)

Server: `--ctx-size 32768 --n-gpu-layers 99 --flash-attn on --cache-type-k
q8_0 --cache-type-v q8_0 --jinja --parallel 1 --mmproj ...Q4_K_M.gguf`,
port 18097, sampling `temperature=1.0`, `top_p=0.95`, `top_k=64`, seed 42
(recommended Muse settings); `reasoning_effort` `low` unless stated.

| Cell | UD-Q4_K_XL | UD-Q5_K_XL |
|---|---:|---:|
| Decode 128 tok × 3 | **53.42 / 53.44 / 53.35 tok/s** (mean 53.40) | **41.01 / 41.03 / 41.03 tok/s** (mean 41.02) |
| Prefill + needle @564 / @1,633 | **2,378 / 2,961 tok/s** ✓ | **2,067 / 2,850 tok/s** ✓ |
| Prefill + needle @5,885 / @22,719 | **3,464 / 3,471 tok/s** ✓ | **3,175 / 3,189 tok/s** ✓ |
| Six-problem, effort low | **6/6** (773 tok, 14.73 s) | **6/6** (907 tok, 22.38 s) |
| Six-problem, effort xhigh | **6/6** (7,633 tok, 146.20 s) | **6/6** (5,050 tok, 125.01 s) |
| Thinking probe 17×23, xhigh | `391` ✓ (2.30 s) | `391` ✓ (3.81 s) |
| Strict JSON / code `is_prime` | valid / 6/6 ✓ | valid / 6/6 ✓ |
| Vision image QA (synthetic PNG) | **4/4** ✓ (239 tok, 5.13 s) | **4/4** ✓ (99 tok, 3.01 s) |
| Load ready / VRAM peak / min free | **11.73 s / 18,064 / 6,075 MiB** | **15.81 s / 23,248 / 891 MiB** |
| Peak RAM used / min avail | 49.0 / 78.7 GiB | 54.6 / 73.1 GiB |
| GPU power / temp peak | 451.6 W / 74 °C | 450.8 W / 75 °C |

- Both quants answered the identity prompt `"I am Muse Spark, developed by
  Meta."` (observed reply; not "Muse Glimmer 1.5").
- `reasoning_effort low` still produces some `reasoning_content`; Muse's chat
  template has no "off" setting (only low/medium/high/xhigh). Six-problem
  `xhigh` runs used `max_tokens=8192`; both finished with `stop`.
- Prefill prompt counts are actual tokens (564/1,633/5,885/22,719) for
  requested target sizes 512/2048/8192/32768. Single-sample prefill; decode
  three runs; differences below 5% are noise (the 1,633-token prefill gap of
  4% is within noise).

### Optional DFlash-2 probe (3 × 128-token decode only)

| Probe | UD-Q4_K_XL | UD-Q5_K_XL |
|---|---:|---:|
| No drafter (baseline mean) | 53.40 tok/s | 41.02 tok/s |
| + DFlash-2 drafter | **99.31 / 118.79 / 91.32 tok/s** (mean **103.14**, 1.93×) | **69.30 / 75.78 / 94.42 tok/s** (mean **79.83**, 1.95×) |
| Draft accepted / offered | 79/138, 85/125, 72/164 → **236/427 (55.3%)** | 71/166, 74/159, 85/123 → **230/448 (51.3%)** |
| VRAM peak / min free | 20,408 / 3,731 MiB | 23,490 / 649 MiB (with `--no-mmproj-offload`) |

Q4 kept mmproj on GPU; Q5 DFlash required moving the projector to CPU to fit
24 GB, so this is a supplementary probe, not a controlled Q4-vs-Q5 comparison.
Quality/vision were not retested with DFlash.

## Recommended configuration by use case

| Use case | Recommendation | Key measured evidence |
|---|---|---|
| Quick chat / Q&A / summaries | **Q4-32K**, `reasoning_effort=low`; Q4-DFlash for lowest latency | 53.5 tok/s baseline, 97.4 tok/s Q4-DFlash (256-token ×3); low effort 6/6 in 14.7 s vs xhigh 146.2 s |
| Coding agent / tool calling | **Q4-32K** or **Q4-DFlash** (3.8 GiB free); Q5 only for short tasks if extra quality wanted | Tool calls 2/2 on Q4/Q5 low and Q4 xhigh; `is_prime` 6/6 and `merge_intervals` 8/8; DFlash Q4 subset all pass at ~1.3 s/test |
| Long context (>32K) | **Q4 with `-Context 262144`**; Q5 text-only 128K with `--no-mmproj-offload` | Q4: 180,415 tok prefill 2,576 tok/s, needle ✓, decode 53.56, vision 4/4 5.1 s. Q5 128K GPU mmproj collapses to 250 tok/s; CPU mmproj: 90,368 tok at 2,821 tok/s (33.4 s) |
| Vision / screenshot QA | **Q4-32K** / **Q4-DFlash** / **Q5-32K**, GPU mmproj | Synthetic PNG 4/4: Q4 5.13 s, Q5 3.01 s, Q4-DFlash 1.31 s, Q4-262K 5.10 s; CPU mmproj image prefill 19.6 s |
| Video / screen recording | **Q4-32K**, generous `max_tokens` (Q5 needs ≥1024) | 3 s MP4 code `73915`: Q4 7.55 s ✓; Q5 512-cap failed (reasoning cap), 1024-cap 20.89 s ✓ |
| Hard reasoning / math | **Q4**, start `low`/`medium`; raise to `high`/`xhigh` only when needed | All four efforts 6/6 on six-problem: Q4 low 14.7 s (773 tok), medium 32.9 s, high 44.6 s, xhigh 146.2 s |
| Max interactive speed | **Q4-DFlash** | 97.42 tok/s mean (256-token ×3; 1.82× Q4 baseline), 3.79 GiB VRAM free, all validated checks pass |
| VRAM headroom / tight desktop | **Q4-32K** (6.1 GiB free) > Q4-DFlash (3.8 GiB) > Q5-32K (0.9 GiB) | Only one server at a time; single slot |

The previous local DeepSeek Coder server also used `:18097`; stop one server
before starting the other. Qwen4/Swift on `:18099` remains the separate fast
long-context daily stack (see its audit).

### Server presets (see [PRESETS-2026-12.md](PRESETS-2026-12.md))

```powershell
.\scripts\start_muse_glimmer.ps1 -ListPresets          # list all six
.\scripts\start_muse_glimmer.ps1 -Preset chat-fast     # dry run
.\scripts\start_muse_glimmer.ps1 -Preset chat-fast -Run
.\scripts\stop_muse_glimmer.ps1 -Label <preset-label>
```

| Preset | Label | Config | Use case | OpenCode option |
|---|---|---|---|---|
| `chat-fast` | `muse-chat-q4-32k` | Q4 32K, no DFlash, GPU mmproj | Quick chat/Q&A; ~53.5 tok/s, 6.2 GiB free | `strata-muse/muse-q4kxl-32k` |
| `coding-fast` | `muse-coding-q4-32k-dflash` | Q4 32K + DFlash-2, GPU mmproj | Coding/agent/tool/vision-fast; ~97.4 tok/s, 3.8 GiB free | `strata-muse/muse-q4kxl-32k` |
| `quality-q5` | `muse-quality-q5-32k` | Q5 32K, GPU mmproj | Short quality-leaning task; ~41.0 tok/s, 0.9 GiB free | `strata-muse/muse-q5kxl-32k` |
| `long-context-q4` | `muse-long-q4-262k` | Q4 262K, GPU mmproj | Long code/logs; 67k real QA 25.6 s | `strata-muse/muse-q4kxl-262k` |
| `long-context-q5` | `muse-long-q5-131k-cpummproj` | Q5 131K, **CPU** mmproj | Long text with Q5; 67k real QA 32.0 s; CPU vision slow | `strata-muse/muse-q5kxl-131k` |
| `q5-dflash-experimental` | `muse-q5-32k-dflash-cpummproj` | Q5 32K + DFlash, CPU mmproj | Experimental; ~82.4 tok/s, 0.54 GiB free | `strata-muse/muse-q5kxl-32k` |

Client settings per use case (reasoning effort, token budgets, sampling,
OpenCode variants) are tabulated in [PRESETS-2026-12.md](PRESETS-2026-12.md).

### Real-prompt validation and OpenCode (2026-12-19)

| Config | Real coding task (executed) | Screenshot QA | Long codebase QA (67,429 tokens) |
|---|---|---|---|
| Q4 32K low | pass, 12.72 s | 4/4, 3.96 s | — |
| Q4 32K high | pass, 52.37 s | 4/4, 11.36 s | — |
| Q4 32K + DFlash low | **pass, 6.27 s** | **4/4, 2.10 s** | — |
| Q5 32K low | pass, 19.30 s | 4/4, 4.99 s | — |
| Q4 262K low | — | — | **5/5, 25.59 s, 3,180 tok/s prefill** |
| Q5 131K CPUproj low | — | — | **5/5, 31.99 s, 2,941 tok/s prefill** |

- **OpenCode options added:** provider `strata-muse` in
  `C:\Users\MSI\.config\opencode\opencode.jsonc` (11,209 bytes) with four
  model options: `muse-q4kxl-32k` (32K), `muse-q4kxl-262k` (262K),
  `muse-q5kxl-32k` (32K), `muse-q5kxl-131k` (131K); modelIDs match the Q4/Q5
  server aliases. All use 16K output limit, tools + image input,
  `reasoningField: reasoning_content`, default `reasoning_effort: low`, and
  variants `#low/#medium/#high/#xhigh` (no `off`).
  Clean pre-Muse backup:
  `C:\Users\MSI\.config\opencode\opencode.jsonc.bak-before-muse-20261219-clean`
  (7,766 bytes); pre-presets backup:
  `opencode.jsonc.bak-before-muse-presets-20261219-223602` (8,848 bytes).
  `opencode debug config`, `models` (all four options), `reload`, and smoke
  runs (`strata-muse/muse-q4kxl-32k` and `#low`) all exited 0 with expected
  text. The default model `opencode-go/deepseek-v4.1-flash` is unchanged.
- Details: [REAL-PROMPTS-2026-12.md](REAL-PROMPTS-2026-12.md) and
  [PRESETS-2026-12.md](PRESETS-2026-12.md).

### Basalt-RTX40 test (2026-12-19, see [BASALT-2026-12-19.md](BASALT-2026-12-19.md))

- **Basalt-RTX40** (Ada fork, source commit `143e1d220`, upstream Basalt
  0.10.0 + PR #65, self-built with CUDA 12.9 because no fork release with Muse
  existed yet) ran the **Muse Glimmer 1.5 30B NVFP4** pack
  (`Muse-Glimmer-1.5-30B-NVFP4.basalt`, 17.98 GiB, SHA-256
  `81e22de2…385e`, byte-identical to upstream `jesdga/Muse-Glimmer-1.5-Basalt`)
  on the RTX 4090 at 32,768 and 262,144 context with `--kv int8 --vision
  dynamic --spec 16`.
- **Throughput:** decode 128-token ×3 mean **152.23 tok/s** (149.9 / 145.2 /
  161.6) vs 53.40 llama.cpp Q4 baseline and 103.14 Q4-DFlash (cross-engine /
  different quant, not controlled A/B); engine fixtures with DFlash 2:
  conv 146.0, struct 547.1 (98.75% acceptance), prose 108.0 tok/s; without
  drafter 49–50 tok/s; 16K prefill 3,057 tok/s.
- **Passed:** identity, strict JSON, code 6/6 + 8/8, vision 4/4 (2.01 s),
  video `73915` (2.18 s, after adding shared FFmpeg 9 DLLs), real coding
  2.88 s, real screenshot 4/4 2.16 s, 67,429-token codebase QA 5/5 in 28.12 s
  at 262K context, six-problem reasoning 6/6 at `xhigh` and targeted
  `low`/`medium`/`high`.
- **Gaps:** tool calling returned only 1/2 requested parallel calls
  (`get_weather`; `read_file` missing) in the suite and 4/4 targeted probes;
  one nonce-prefixed `low` reasoning sample scored 4/6 while targeted reruns
  scored 6/6 twice. VRAM after 32K load 18,923 MiB used / 5,216 MiB free;
  weights 16.33 GiB (incl. 1.74 GiB drafter), load 4.3 s.
- **Reference:** upstream `jesdga95/basalt` v0.10.0 includes Muse Glimmer 1.5
  but targets Blackwell (`sm_120`/`sm_121`) only; the 4090 needs the Ada fork.
  Raw JSON/CSV/logs are under `results/muse-glimmer-2026-12/basalt-*`.
- **CUDA 13 rebuild + 64K–260K context sweep (2026-12-19,**
  [BASALT-CUDA13-2026-12-19.md](BASALT-CUDA13-2026-12-19.md)**):** rebuilt same
  source `143e1d220` with CUDA **13.0.88** (`sm_89`, cuBLAS **13.0.2** from
  `D:\cuda13\toolkit\bin\x64`). Engine fixtures within noise of 12.9 (spec16
  conv/struct/prose **145.60 / 546.66 / 108.02 tok/s**; 16K prefill
  **3,054.46 tok/s**). At configured **262,144** context, actual needle prompts
  passed at **65,542 / 131,048 / 196,611 / 259,995 tokens**: prefill
  **2,614.7 / 2,197.9 / 1,883.4 / 1,657.0 tok/s**, decode **176.5 / 162.3 /
  145.8 / 121.2 tok/s**, walls **25.58 / 60.21 / 105.05 / 157.66 s**, peak
  VRAM **21,265 MiB used / 2,874 MiB free** at 259,995 tokens; real 67,429-token
  QA 5/5 in 27.04 s. Suite: vision 4/4 1.97 s, video `73915` 1.74 s, reasoning
  low/xhigh 6/6, code 6/6 + 8/8; tool calling still 1/2. Context standard
  (32K/64K/128K/256K tiers, 262,144 default where fits) is documented in all
  three audit repos' `AGENTS.md`.

## Quick start

```powershell
cd D:\Github\muse-glimmer-1.5-30b-rtx4090-audit

# Start Q4 (currently running from this audit on :18097, PID 57160)
.\scripts\start_muse_glimmer.ps1 -Quant Q4_K_XL -Context 32768 -Run
.\scripts\stop_muse_glimmer.ps1 -Label muse-glimmer-q4_k_xl-ctx32768

# Start Q5
.\scripts\start_muse_glimmer.ps1 -Quant Q5_K_XL -Context 32768 -Run
.\scripts\stop_muse_glimmer.ps1 -Label muse-glimmer-q5_k_xl-ctx32768

# Optional DFlash-2
.\scripts\start_muse_glimmer.ps1 -Quant Q4_K_XL -Context 32768 -Dflash -Run
.\scripts\start_muse_glimmer.ps1 -Quant Q5_K_XL -Context 32768 -Dflash -NoMmapProjOffload `
  -Label muse-glimmer-q5_k_xl-ctx32768-dflash-cpummproj -Run

# Benchmark client example (use a Python with psutil/Pillow; the Strata
# terminal Python has them; see AGENTS.md)
$py = 'D:\Strata0213\terminal\current\python\python.exe'
& $py .\scripts\bench_muse_glimmer.py --url http://127.0.0.1:18097 `
  --model muse-glimmer-1.5-30b-ud-q4_k_xl `
  --engine-label "llama.cpp-b13510-Muse-Glimmer-1.5-30B-UD-Q4_K_XL-ctx32768-kv-q8_0-mmproj-Q4_K_M" `
  --config .\logs\muse-glimmer-q4_k_xl-ctx32768-launch.json `
  --server-log .\logs\muse-glimmer-q4_k_xl-ctx32768-stderr.log `
  --llama-server C:\Users\MSI\muse-glimmer-bench\llama-b13510\bin\llama-server.exe `
  --llama-pid 57160 --out .\results\muse-glimmer-2026-12\muse-q4_k_xl-<timestamp>.json
```

`start_muse_glimmer.ps1` is a dry run unless `-Run` is passed; it refuses a
busy port, waits for `/health`, `/v1/models` and VRAM ≥ 15,000 MiB, and
writes `logs/<label>-launch.json`, stdout/stderr logs and a PID file.
`stop_muse_glimmer.ps1` verifies the PID belongs to the b13510 llama-server
before stopping it and waits for port clear + idle VRAM.

## Repository layout

- `README.md` — this summary and quick start.
- `MUSE-GLIMMER-15-30B-2026-12.md` — full report: setup, method, per-cell
  tables, memory/engine-log evidence, DFlash probe, limitations, reproduction.
- `USE-CASES-2026-12.md` — per-use-case playbook and follow-up testing
  (effort sweep, tool calling, code2, video, long context, DFlash validation).
- `REAL-PROMPTS-2026-12.md` — real coding/screenshot/long-codebase prompts
  and OpenCode options.
- `PRESETS-2026-12.md` — six launch presets (`-Preset`), client settings by
  use case, and OpenCode option mapping.
- `BASALT-2026-12-19.md` — Basalt-RTX40 Muse Glimmer 1.5 NVFP4 test:
  upstream reference check, engine bench, server suite, real prompts,
  long context, caveats and artifacts (CUDA 12.9 build).
- `BASALT-CUDA13-2026-12-19.md` — CUDA 13.0.88 rebuild, suite/real prompts,
  and 64K–260K actual-token context sweep under the repository context
  standard.
- `AGENTS.md` — workspace guide, protocol and machine state for future runs.
- `scripts/real_prompt_tests.py` — real-prompt client (`short`: coding +
  screenshot; `long`: codebase constant retrieval).
- `scripts/muse_context_sweep.py` — calibrated long-context needle sweep
  (64K–260K actual prompt tokens; JSON/CSV/samples).
- `scripts/bench_muse_glimmer.py` — benchmark client (smoke, identity, decode,
  prefill+needle, six-problem reasoning arms, thinking probe, strict JSON,
  code, code2, vision, tool and video tests, GPU/RAM sampler).
- `scripts/make_vision_asset.py`, `assets/vision-test.png` — deterministic
  vision QA image (code 48217 + red circle, blue square, green triangle).
- `scripts/make_video_asset.py`, `assets/video-test.mp4` — deterministic 3 s
  video QA clip (code 73915).
- `assets/screenshot-round2.png` — real Qwen4 visual-QA Round 2 screenshot
  used for the real screenshot test (1,033,767 bytes).
- `scripts/start_muse_glimmer.ps1`, `scripts/stop_muse_glimmer.ps1` — headless
  llama-server helpers with six `-Preset` profiles and `-ListPresets`.
- `results/muse-glimmer-2026-12/` — raw JSON/CSV/samples, launch configs,
  engine/load logs for baseline Q4/Q5, DFlash probes, effort sweep, tool/code2,
  vision, video, long-context, real-prompt (`real-short-*`, `real-long-*`) and
  retained preliminary runs.
- `logs/` (gitignored) — local server stdout/stderr/PID files.

Models and engine binaries live outside the repo at
`D:\llm-models\Muse-Glimmer-1.5-30B-GGUF\` and
`C:\Users\MSI\muse-glimmer-bench\llama-b13510\bin\`.

## Caveats

- Only llama.cpp b13510 was tested on this machine; 32K context was tested in
  the main suite, with follow-ups at 262K on Q4 (180,415-token prefill ✓) and
  131K on Q5 (CPU projector) — **not** the 1,048,576-token trained context.
  Vision was tested with one synthetic PNG only; video with one 3 s synthetic
  MP4 (Q5 required `max_tokens=1024`). The default image token cap is 1,024
  (model supports 4,096 via `--image-max-tokens`).
- **Q5 at 128K with GPU mmproj loads but prefill collapsed to 250 tok/s**
  (90,368 tokens in 363 s) under VRAM pressure; `--no-mmproj-offload` fixed
  text prefill (2,821 tok/s) but CPU vision takes ~19.6 s/image. Do not use
  Q5-128K with GPU projector.
- KV cache is q8_0 K/V for both quants (needed to fit Q5 with GPU mmproj);
  BF16 mmproj and f16 KV were not tested. Q5 is near the VRAM ceiling
  (891 MiB free baseline; 537 MiB free with DFlash + CPU mmproj).
- The quality suite is small (six arithmetic problems, one 17×23 probe, one
  JSON schema, two small code tasks, one single-turn tool call, one synthetic
  image, one 3 s video); both quants passed all baseline checks, so this
  audit does not rank their general quality. Upstream Unsloth KLD/top-1 figures
  were not re-verified. One Q5+DFlash reasoning-low sample scored 5/6 at temp
  1.0; that is not proof of a regression.
- Muse's template has no thinking-off mode; `low` still emits reasoning
  tokens that count toward completion tokens and throughput cells. Leave room
  in `max_tokens` for reasoning, especially with video (`Q5` 512 cap failed,
  1024 passed) and `xhigh` (4096 truncated, 8192 passed).
- Identity replies said "Muse Spark, developed by Meta" on both quants
  (observed raw answer).
- Scaling to 5-bit does not add speed; it costs ~5.55 GiB more VRAM and
  reduces decode speed ~23% on this fully-GPU-resident setup. DFlash-2
  roughly doubles decode for both, with the Q5 CPU-mmproj/VRAM caveat above.
  For Qwen4/Swift's much faster 262K-context daily stack, see the separate
  Qwen4 audit; stop Muse before starting another GPU server.
