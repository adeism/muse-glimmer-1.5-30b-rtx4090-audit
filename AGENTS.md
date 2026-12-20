# AGENTS.md — Muse Glimmer 1.5 30B RTX 4090 audit repo guide

## Purpose

This repository is the local audit of **Muse Glimmer 1.5 30B**
(`meta-models/Muse-Glimmer-1.5-30B`, Unsloth Dynamic v3.1 GGUFs
`unsloth/Muse-Glimmer-1.5-30B-GGUF`) on one **RTX 4090 24 GB** with **128 GB
DDR5** under Windows 11. It compares the **4-bit `UD-Q4_K_XL`** and **5-bit
`UD-Q5_K_XL`** quantizations with llama.cpp, recording measured throughput,
memory, vision, quality checks, raw JSON/CSV, scripts, and caveats. Every
number in the docs was measured on this machine unless marked upstream;
conclusions must stay tied to logs and raw JSON.

This repository is separate from the sibling audits: Qwen4-35B-A3B/Swift
(<https://github.com/adeism/qwen4-35b-a3b-rtx4090-audit>), DeepSeek-V4.1-Flash-1214 (<https://github.com/adeism/deepseek-v4.1-flash-1214-rtx4090-audit>) and Mistral 5 Nano / NemoChonk Nano 95B-A7B (<https://github.com/adeism/mistral-5-nano-nemochonk-95b-rtx4090-audit>).
Do not commit models or old audit artifacts here.

## Language and style

- **All tracked repository content must be in English** (docs, scripts,
  comments, strings, JSON keys/text, CSV headers). Chat replies may be in
  Indonesian if the user writes Indonesian.
- Preserve measured numbers, tables, paths, and caveats exactly; never invent
  or "fix" a measured value. Use English number formatting in prose.
- Report raw measured values; record failures with error text and last
  sampled VRAM/RAM; never fabricate numbers.

## Hardware, model, and software context (as of 2026-12-19)

- **Machine drift:** 4×32 GB Corsair DDR5-5200 modules running at **4000
  MT/s**, display on the **RTX 4090** (1920×1080@60; Intel UHD 770 present
  but idle), desktop idle VRAM **~1.1–1.3 GiB**. The user plans to restore
  5200 MT/s + iGPU later; do not alter BIOS/display/RAM settings yourself,
  and state which machine state a measurement came from.
- **Model docs:** <https://unsloth.ai/docs/models/muse-glimmer>, Hugging Face
  repo `unsloth/Muse-Glimmer-1.5-30B-GGUF` revision
  `2f2d818a542e31d00203291df69713c8fbbf11bf` (last modified
  2026-12-19T09:15:33Z). Meta card: `meta-models/Muse-Glimmer-1.5-30B`
  (Apache 2.0, 30B dense vision model, 52 layers, hidden 6656, vocab 202,048,
  1M+ context, sliding window 2048 on 39 local layers, 13 global layers,
  text + image + video input, text output, DFlash-2 optional drafter).
  Recommended sampling: `temperature=1.0`, `top_p=0.95`, `top_k=64`;
  reasoning_effort `low` / `medium` / `high` / `xhigh` (default `xhigh`).
- **Quant files** (all in `D:\llm-models\Muse-Glimmer-1.5-30B-GGUF\`):
  - `Muse-Glimmer-1.5-30B-UD-Q4_K_XL.gguf` — 15,686,273,120 bytes
    (14.61 GiB / 15.69 GB), SHA-256
    `638bff03d01a73b9a6efb869f8044e629f42664e947d1fc41956cdc192d584fa`
    (converted from Meta's INT4 QAT checkpoint; Unsloth reports 99.90%
    weights matching the trained values).
  - `Muse-Glimmer-1.5-30B-UD-Q5_K_XL.gguf` — 21,777,060,128 bytes
    (20.28 GiB / 21.78 GB), SHA-256
    `875403b2b9fa8764ad62953b323f196814361ef3067f50e645f329f31869cb54`.
  - `mmproj-Muse-Glimmer-1.5-30B-Q4_K_M.gguf` — 1,664,293,824 bytes
    (1.55 GiB), SHA-256
    `117d56155de6e58119cc05d29ec1a7a9870c27430ec519648c3323bd3179a629`
    (exact conversion of Meta's INT4 vision projector per Unsloth docs).
  - `dflash-Muse-Glimmer-1.5-30B-Q4_K_M.gguf` — 1,883,987,232 bytes
    (1.75 GiB), SHA-256
    `06617fd223cfaaa9ced6eb06d926a63e28b91f3ddfe9601de39933203f0e4be9`
    (optional DFlash-2 drafter; INT4 default).
  - Optional BF16 mmproj (3,852,786,720 bytes) was not downloaded; docs use
    Q4_K_M for INT4 models.
- **Engine:** llama.cpp **b13510** (`1.2.0-dev`, build 13510, commit
  `7ba3a0f95`, Clang 22.1.8 Windows x86_64), official Windows CUDA 12.4
  release extracted to `C:\Users\MSI\muse-glimmer-bench\llama-b13510\bin`
  (includes `cudart-llama-bin-win-cuda-12.4-x64.zip` DLLs). b13510 includes
  the December 18–19 Muse Glimmer 1.5 vision/video commits (#35153, #35170,
  #35195). Do not substitute the older b13400/b13029 builds: they have no
  Muse Glimmer support.
- **Basalt-RTX40 (tested 2026-12-19, reports `docs/engines/basalt-rtx40.md`,
  `docs/engines/basalt-cuda13.md`):** upstream `jesdga95/basalt` **v0.10.0**
  adds Muse Glimmer 1.5 but targets Blackwell (`sm_120`/`sm_121`) only. Tests
  used Ada fork source clone `D:\basalt-rtx40\src\basalt-rtx40-main` at commit
  `143e1d22007b6f51ffa5b70cf42ecd37fa016f8a` (merged PR #65 = upstream 0.10.0 +
  follow-up fixes + Ada port; no fork release with Muse existed at test time;
  latest tag v0.3.14). First build used MSVC 19.44.35216 + CUDA **12.9.86**
  (binaries backed up in `D:\basalt-rtx40\bin-cuda12.9`); current `bin/`
  binaries are the **CUDA 13.0.88** rebuild (same source, `release.yml` restored
  to `CUDA_VERSION: "13.0.2"`, portable toolkit at `D:\cuda13\toolkit`:
  nvcc 13.0.88, cudart 13.0.96, cccl 13.0.85, libnvvm 13.0.88, libcublas
  13.0.2.14). `basalt doctor` reports **cuBLAS 13.0.2**
  (`D:\cuda13\toolkit\bin\x64\cublas64_13.dll`); engine log says CUDA driver
  13.4 / runtime 13.0; binaries report `Basalt-RTX40-v0.3.14`. Python server
  venv `D:\basalt-rtx40\venv\Scripts\python.exe` (3.12.9, packages match
  uv.lock). Pack
  `D:\basalt-rtx40\models\muse-glimmer-1.5\Muse-Glimmer-1.5-30B-NVFP4.basalt`
  (19,307,681,408 bytes, SHA-256
  `81e22de281e86879333edc91f5a0b1c9e0bbd98c58f9a6da013921260cab385e`; identical
  to upstream `jesdga/Muse-Glimmer-1.5-Basalt`). Shared FFmpeg 9 DLLs for
  video live in
  `D:\basalt-rtx40\ffmpeg-shared\ffmpeg-master-latest-win64-gpl-shared\bin`
  (must be on PATH or server logs `video off`; static `C:\ffmpeg\bin` has no
  DLLs). CUDA 13 runtime PATH: `D:\cuda13\toolkit\bin`,
  `D:\cuda13\toolkit\bin\x64`, `D:\cuda13\toolkit\nvvm\bin`, FFmpeg bin,
  `bin`.
- **Same GPU, other models (separate repos):** Qwen4/Swift Strata server on
  `127.0.0.1:18099`; DeepSeek ISTA-DAS-Coder patched-free Strata server on
  `:18097` (currently stopped, repo
  `adeism/deepseek-v4.1-flash-1214-rtx4090-audit`); Basalt on `:18098`.
  Only one engine/model on the GPU at a time. Port `18097` belongs to this
  Muse audit while testing. Ports `8080`/`18080` are an unrelated WSL web app.
- **OpenCode (Muse presets added 2026-12-19):** config
  `C:\Users\MSI\.config\opencode\opencode.jsonc` (11,209 bytes; JSONC) has
  provider `strata-muse` (`baseURL http://127.0.0.1:18097/v1`, apiKey
  `local`) with four options, all default `reasoning_effort: low`, variants
  `#low/#medium/#high/#xhigh` (no `off`):
  - `muse-q4kxl-32k` → modelID `muse-glimmer-1.5-30b-ud-q4_k_xl`, ctx 32768
    (presets `chat-fast`, `coding-fast`);
  - `muse-q4kxl-262k` → same Q4 modelID, ctx 262144 (`long-context-q4`);
  - `muse-q5kxl-32k` → modelID `muse-glimmer-1.5-30b-ud-q5_k_xl`, ctx 32768
    (`quality-q5`, `q5-dflash-experimental`);
  - `muse-q5kxl-131k` → same Q5 modelID, ctx 131072 (`long-context-q5`).
  Backups: clean pre-Muse `opencode.jsonc.bak-before-muse-20261219-clean`
  (7,766 bytes); pre-presets `opencode.jsonc.bak-before-muse-presets-20261219-223602`
  (8,848 bytes, only the original Q4 32K option). Only one server on
  `:18097`; launch the matching preset first. Default remote model
  `opencode-go/deepseek-v4.1-flash` unchanged. Validate with
  `opencode debug config`, `opencode models` (lists all four), `opencode
  reload`, and smoke `opencode run --standalone --auto -m strata-muse/muse-q4kxl-32k "Reply with exactly: MUSE_OPENCODE_OK"`
  (also `#low` variant). Do not edit `opencode.jsonc` further unless asked.
  Details: `docs/real-prompts.md`, `docs/presets.md`.

## Repository layout / where to look first

- `README.md` — summary, quant comparison, results table, quick start,
  caveats.
- `docs/full-audit.md` — full report: setup, method, per-cell
  tables for both quants, vision results, engine-log evidence, limitations,
  reproduction.
- `docs/use-cases.md` — per-use-case configuration recommendations and
  follow-up validation (effort sweep, tool calling, code2, video, 262K/131K
  long context, DFlash validation).
- `docs/real-prompts.md` — real coding/screenshot/long-codebase prompts
  and OpenCode options (`strata-muse/muse-q4kxl-32k`, `muse-q4kxl-262k`,
  `muse-q5kxl-32k`, `muse-q5kxl-131k`).
- `docs/presets.md` — six server presets (`-Preset`), portable config setup,
  client settings by use case, OpenCode option mapping and validation.
- `docs/engines/comparison-matrix.md` — cross-engine support/readiness,
  controlled vs engine-native performance, context curve matrix (with
  `TBD (Calibrated Sweep Pending)` rows), 24 GB sweet-spot/VRAM cliff probes,
  fairness and correctness gate rules.
- `docs/engines/strata-bringup.md` — 5-part Strata bring-up playbook
  (`TBD (Pending Bring-Up)`).
- `patches/README.md` — minimal patch naming/generate/apply conventions and
  patch index.
- `LICENSE` — MIT for scripts/patches; CC BY 4.0 for reports/measurement data.
- `docs/engines/basalt-rtx40.md` — Basalt-RTX40 Muse Glimmer 1.5 NVFP4 test
  (CUDA 12.9 build): upstream `jesdga95/basalt` reference check, build
  provenance, `basalt-bench` spec0/spec16, server suite, video FFmpeg setup,
  real prompts, long context and caveats.
- `docs/engines/basalt-cuda13.md` — CUDA 13.0.88 rebuild, same-source parity,
  server suite, real prompts, and 64K–260K actual-token context sweep under
  the context standard.
- `scripts/bench_muse_glimmer.py` — benchmark client: smoke, identity,
  decode, prefill+needle, six-problem reasoning across reasoning_effort arms,
  thinking arithmetic probe, strict JSON, Python code (`code`, `code2`),
  image vision QA (`vision`), single-turn tool calling (`tool`), video code
  QA (`video`); 1 s GPU/RAM sampler; incremental JSON/CSV/samples.
- `scripts/real_prompt_tests.py` — real-prompt client (`short`: executed
  JSONL-log coding task + real screenshot QA; `long`: 280k-char
  serve/server.py constant retrieval).
- `scripts/make_vision_asset.py` — deterministic generator for
  `assets/vision-test.png` (code `48217` + red circle, blue square, green
  triangle).
- `scripts/make_video_asset.py` — deterministic generator for
  `assets/video-test.mp4` (3 s, code `73915`, 30 frames, H.264).
- `scripts/config.example.json` — portable config template for paths/ports;
  copy to `scripts/config.local.json` (gitignored). PowerShell resolution:
  CLI parameter > env (`LLAMA_BIN_DIR`, `MUSE_MODELS_DIR`, `MUSE_PORT`,
  `MUSE_HOST`) > `scripts/config.local.json` > actionable error.
- `scripts/run_cross_engine_eval.py` — stdlib-only OpenAI-compatible
  correctness gate (identity/template, 17×23, strict JSON, `is_prime` 6/6,
  3-run decode); `--engine` picks output dir `results/muse-glimmer-2026-12/<engine>/`.
- `scripts/run_context_sweep.py` — stdlib-only calibrated context sweep
  (`4K–256K`, 90–95% fill target, filled-context decode, warm prefix + 1K
  append, 3-depth multi-needle; JSON + Markdown summaries).
- `scripts/start_muse_glimmer.ps1` — dry-run launcher (add `-Run`); writes
  `logs/<label>-launch.json`, stdout/stderr logs and PID file; waits for
  `/health`, `/v1/models`, VRAM threshold; resolves portable config.
- `scripts/stop_muse_glimmer.ps1` — verifies PID is this llama-server from
  the b13510 bin dir, stops it, waits for port clear and idle VRAM; resolves
  portable config.
- `assets/vision-test.png` — deterministic vision QA image (14,975 bytes,
  sha256 `be599024…ed52911`).
- `assets/video-test.mp4` — deterministic 3 s video QA clip (11,578 bytes,
  sha256 `cc11b68b…db1c2`, code `73915`).
- `assets/screenshot-round2.png` — real Qwen4 visual-QA Round 2 screenshot
  (1,033,767 bytes, sha256 `7ec221a2…3f53e`) for the real screenshot prompt.
- `results/muse-glimmer-2026-12/` — raw per-quant JSON/CSV/samples, launch
  configs and evidence logs. Final: `muse-q4_k_xl-ctx32768-20261219-201557.*`
  and `muse-q5_k_xl-ctx32768-20261219-201203.*` (+ `-engine.txt`, `-load.txt`,
  `-launch.json`); DFlash probes `muse-q*_k_xl-dflash-decode-*` and
  `*-dflash-usecase-*`; follow-ups `*-usecase-retest-*`,
  `*-effort-medium-high-*`, `*-tool-xhigh-*`, `*-video-*` (including
  `muse-q5_k_xl-video-20261219-210722.json` FAIL at 512 cap and
  `muse-q5_k_xl-video-1024-20261219-210844.json` OK),
  `muse-q4_k_xl-ctx262144-*`, `muse-q5_k_xl-ctx131072-*`,
  `muse-q4_k_xl-video-test-20261219-210448.json`; real prompts
  `real-short-q4-low-*`, `real-short-q4-high-*`,
  `real-short-q4-dflash-low-*`, `real-short-q5-low-*`, `real-long-q4-262k-*`,
  `real-long-q5-131k-cpummproj-*` (+ real-long engine logs); Basalt results
  `basalt-muse-nvfp4-bench-{spec0,spec16}-*`, `basalt-muse-nvfp4-suite-*`,
  `basalt-muse-nvfp4-video-*`, `basalt-real-short-low-*`,
  `basalt-real-long-262k-*`, `basalt-retests-{reasoning,tool}-20261219.jsonl`;
  `basalt-cuda13-bench-{spec0,spec16}-*`, `basalt-cuda13-muse-suite-*`,
  `basalt-cuda13-real-short-low-*`, `basalt-cuda13-real-long-262k-*`,
  `basalt-cuda13-context-64k-260k-*` (+ `basalt-cuda13-engine.txt`,
  `basalt-cuda13-muse-server.txt` and bench logs); retained preliminary Q5
  runs `muse-q5_k_xl-ctx32768-20261219-200716.*` and
  `muse-q5_k_xl-xhigh-probe-20261219-201033.*`. Never overwrite old results;
  add timestamped descriptive files.
- `results/muse-glimmer-2026-12/llamacpp/`, `basalt-cuda13/`, `strata/` —
  live 2026-12-20 validation additions (new only; existing raw files
  untouched): cross-engine eval JSONs, calibrated context sweeps (JSON/MD),
  real long QA, Q4-DFlash sweet-spot probes, Q5 cliff probes, copied launch
  configs/server logs, and Strata read-only probe transcript.
- `results/muse-glimmer-2026-12/strata/` - reserved Strata slot (README only;
  no measured results yet; blocked pending bring-up).
- `logs/` (gitignored) — local server stdout/stderr logs, PID files.
- `AGENTS.md` — workspace guide for future sessions.

## Measured results summary (2026-12-19, llama.cpp b13510)

Same config both quants: 32,768 context, q8_0 K/V, flash-attn on, all 53/53
layers + mmproj Q4_K_M on CUDA0, single slot, 16 threads, batch 2048/ubatch
512, port 18097; sampling temp 1.0/top_p 0.95/top_k 64/seed 42,
`reasoning_effort=low` unless noted.

- **Decode (128 tok ×3, no drafter):** Q4 **53.42 / 53.44 / 53.35 tok/s**
  (mean 53.40); Q5 **41.01 / 41.03 / 41.03 tok/s** (mean 41.02). Q4 +30.2%.
- **Prefill + needle (actual prompt tokens 564 / 1,633 / 5,885 / 22,719):**
  Q4 **2,378 / 2,961 / 3,464 / 3,471 tok/s**; Q5 **2,067 / 2,850 / 3,175 /
  3,189 tok/s**; all 4/4 returned `48217`.
- **Quality:** six-problem reasoning `low` both 6/6 (Q4 773 tok / 14.73 s;
  Q5 907 tok / 22.38 s); `xhigh` `max_tokens=8192` both 6/6 (Q4 7,633 tok /
  146.20 s; Q5 5,050 tok / 125.01 s; same exact answer JSON
  `{"A":401,"B":4,"C":269,"D":385,"E":115,"F":89}`); thinking 17×23 `xhigh`
  both `391` (Q4 116 tok / 2.30 s; Q5 151 tok / 3.81 s); strict JSON valid
  both; Python `is_prime` 6/6 both; vision PNG QA 4/4 both (Q4 239 tok /
  5.13 s; Q5 99 tok / 3.01 s). Identity prompt: both said
  `"I am Muse Spark, developed by Meta."` (raw observed).
- **Memory:** Q4 peak VRAM **18,064 MiB / min free 6,075 MiB**, llama WS
  peak 16,056 MiB, RAM peak 49.0 GiB used / 78.7 GiB avail, power 451.6 W /
  74 °C; Q5 peak VRAM **23,248 MiB / min free 891 MiB**, WS peak 21,460 MiB,
  RAM peak 54.6 GiB used / 73.1 GiB avail, power 450.8 W / 75 °C. Desktop
  idle ~1.05 GiB. Load ready Q4 11.73 s, Q5 15.81 s. Load logs:
  `print_info: arch = muse-glimmer`, file sizes 14.60 GiB (Q4, 4.50 BPW) and
  20.27 GiB (Q5, 6.25 BPW), params 27.85 B, n_layer 52, n_embd 6656, n_head
  32, n_head_kv 2, n_swa 2048, n_ctx_train 1,048,576, n_vocab 202,048;
  `CUDA0 model buffer` 14,225.66 MiB (Q4) / 19,393.00 MiB (Q5), `CPU_Mapped
  model buffer` 721.42 / 1,362.69 MiB; non-SWA KV 221.01 MiB (32,768 cells,
  13 layers) + SWA KV 51.83 MiB (2,560 cells, 39 layers); CUDA0 compute
  190.57 MiB; mmproj CUDA0 compute 262.45 MiB; mmproj default image cap 1024
  (model supports 4096 via `--image-max-tokens`); vision prompt = 933 tokens.
- **DFlash-2 probe (3×128 decode only):** Q4 + drafter 99.31 / 118.79 / 91.32
  tok/s (mean 103.14; 1.93×; accepted 79/138, 85/125, 72/164 = 236/427
  55.3%; peak VRAM 20,408 MiB / 3,731 free; ready 14.56 s; drafter on GPU,
  mmproj on GPU). Q5 + drafter with `--no-mmproj-offload`: 69.30 / 75.78 /
  94.42 tok/s (mean 79.83; 1.95×; accepted 71/166, 74/159, 85/123 = 230/448
  51.3%; peak VRAM 23,490 MiB / 649 free; ready 17.96 s; distinct config).
  Both logs note `draft-dflash2 n_max=3`, block_size=16, mask 201818,
  n_extract=5 and a benign memory-fit warning (`dflash requires ctx_other to
  be set`). Vision/quality not retested with DFlash; aggregate acceptance
  only (server does not print per-position).
- Do not treat the 4096-token `xhigh` truncation in the preliminary Q5 run
  (`200716`) as quality: final arms use 8192 and finish with `stop`.
- **Follow-up tests (2026-12-19; full playbook `docs/use-cases.md`):**
  - Decode 256-token ×3: Q4 53.50 mean, Q5 41.00 mean; Q4-DFlash 97.42 mean
    (accepted 451/933 = 48.3%); Q5-DFlash-CPUproj 82.39 mean
    (accepted 467/889 = 52.5%).
  - Six-problem effort sweep (one sample each, exact answer 6/6 every arm):
    Q4 low 773 tok / 14.73 s, medium 1,727 / 32.92 s, high 2,351 / 44.65 s,
    xhigh 7,633 / 146.20 s; Q5 low 907 / 22.38 s, medium 1,458 / 36.29 s,
    high 3,348 / 82.87 s, xhigh 5,050 / 125.01 s. Quality saturated at low on
    this small suite.
  - Tool calling (single-turn `get_weather` + `read_file`): 2/2 on Q4 low
    (3.01 s), Q4 xhigh (5.67 s), Q5 low (3.86 s), Q4-DFlash (1.31 s),
    Q5-DFlash (1.57 s). `merge_intervals` code2 8/8 on all four.
  - Vision QA: 4/4 baseline Q4/Q5, Q4/Q5 DFlash (Q5 CPU 20.24 s), Q4-262K
    5.10 s; Q5-128K-CPUproj 22.36 s (19.63 s image prefill).
  - Video QA (3 s MP4, code `73915`): Q4 32K 7.55 s ✓ (397/360 tokens);
    Q5 32K with 512 cap FAIL (all reasoning, no final answer), with 1024 cap
    20.89 s ✓ (397/821 tokens).
  - Long context: Q4 `-Context 262144` loads ~19.8 GiB VRAM, prefilled
    180,415 tokens at 2,576 tok/s (72.1 s, needle ✓), decode 53.56 tok/s,
    vision 4/4 5.10 s. Q5 `-Context 131072` with GPU mmproj loads (23,526 MiB)
    but prefill collapses to 249.9 tok/s (90,368 tokens in 363 s); with
    `--no-mmproj-offload` the same prompt runs 2,821 tok/s (33.4 s, needle ✓)
    at 21,946 MiB VRAM, CPU vision 19.63 s image prefill.
  - DFlash validation: Q4-DFlash subset all pass (reasoning low 6/6, JSON,
    code 6/6, code2 8/8, tool 2/2, vision 4/4 1.31 s, prefill 3/3), peak
    20,346 MiB / 3,793 free. Q5-DFlash-CPUproj subset passes except one
    reasoning-low sample 5/6 (`D=3025`), CPU vision 20.24 s, peak 23,602 MiB
    / 537 free. Treat Q5 DFlash as experimental.
  - Real prompts (`docs/real-prompts.md`): executed JSONL log-analyzer
    coding task passed on Q4 low (12.72 s, 653 tok), Q4 high (52.37 s, 2,741
    tok), Q4-DFlash (6.27 s, 811 tok), Q5 low (19.30 s, 776 tok); real
    screenshot QA 4/4 on all (Q4 low 3.96 s, high 11.36 s, Q4-DFlash 2.10 s,
    Q5 low 4.99 s); 67,429-token real Strata `serve/server.py` slice QA 5/5:
    Q4 262K 25.59 s / 3,180 tok/s prefill, Q5 131K CPUproj 31.99 s / 2,941
    tok/s. OpenCode options added, debug/models/reload/smoke (default and
    `#low`) all exit 0 with expected text.
  - Presets (`docs/presets.md`): `start_muse_glimmer.ps1 -ListPresets`
    shows six presets (`chat-fast`, `coding-fast`, `quality-q5`,
    `long-context-q4`, `long-context-q5`, `q5-dflash-experimental`); all six
    dry-run cleanly, conflict guard works, and `-Preset coding-fast -Run`
    actually started/stopped (PID 62952, launch JSON preset=coding-fast,
    dflash=true, ctx=32768). OpenCode now lists four `strata-muse/*` options;
    final config 11,209 bytes, backups 7,766 (pre-Muse) and 8,848 (pre-presets).
  - Basalt-RTX40 test (`docs/engines/basalt-rtx40.md`): self-built source
    `143e1d220` (upstream 0.10.0 + PR #65 Ada port, CUDA 12.9; upstream tag
    v0.10.0 is Blackwell-only; pack SHA-256 matches upstream
    `jesdga/Muse-Glimmer-1.5-Basalt`). `basalt-bench` spec16: conv 146.01,
    struct 547.09 (98.75% acceptance, 5,771/5,844), prose 107.98 tok/s;
    spec0 49.87/49.00/49.87; pp16384 3,057.28 engine tok/s. Server suite 32K
    kv int8: decode 149.9/145.2/161.6 (mean 152.23), prefill
    2,071.2/3,095.1/3,222.7 @564/1,633/5,885, thinking 391, JSON valid, code
    6/6, code2 8/8, vision 4/4 (2.01 s), video `73915` (2.18 s with shared
    FFmpeg 9 DLLs), identity exact; reasoning low suite 4/6 (nonce prefix) vs
    targeted low 6/6 ×2, medium 6/6, high 6/6, xhigh suite 6/6; tool 1/2
    (only get_weather; 4/4 targeted probes same). Real coding 2.88 s,
    screenshot 4/4 2.16 s, long 67,429-token 262K context 5/5 28.12 s
    (prefill 2,610.0, decode 191.1 tok/s); VRAM 18,923 MiB used / 5,216 free
    at 32K load, suite peak 19,143 / 4,996, 262K long 19,535 / 4,604.
  - Basalt CUDA 13 + 64K–260K context (`docs/engines/basalt-cuda13.md`):
    rebuilt source `143e1d220` with CUDA 13.0.88 / cuBLAS 13.0.2 (doctor
    clean). Engine spec16 conv/struct/prose 145.60/546.66/108.02 tok/s; spec0
    49.69/48.81/49.74; pp16384 3,054.46 (within noise vs 12.9). Server at
    configured 262,144 context (canonical 256K tier), kv int8: decode
    139.8/148.7/142.9 (mean 143.80), prefill 2,073.5/3,091.0/3,225.5;
    reasoning low 6/6, xhigh 6/6, thinking 391, JSON valid, code 6/6, code2
    8/8, vision 4/4 1.97 s, video 73915 1.74 s, tool still 1/2 (only
    get_weather); real coding 2.9002 s, screenshot 4/4 2.1826 s, 67,429-token
    QA 5/5 27.04 s. Context sweep actual prompts 65,542 / 131,048 / 196,611 /
    259,995: prefill 2,614.7 / 2,197.9 / 1,883.4 / 1,657.0 tok/s; decode
    176.5 / 162.3 / 145.8 / 121.2 tok/s; walls 25.58 / 60.21 / 105.05 /
    157.66 s; all needle ✓, cache_n=0, 512 max tokens; peak 21,265 MiB used /
    2,874 free at 259,995; RAM peak 44.84 GiB.
  - Live validation 2026-12-20 with new harnesses (`results/muse-glimmer-2026-12/llamacpp/`,
    `basalt-cuda13/`, `strata/`): `llama.cpp` Q4 262K calibrated full ladder
    7/7 OK all-3-depth needle pass (actual 2,032/14,530/30,084/60,000/119,548/
    182,264/242,964; prefill 3,274.4→2,322.1 tok/s; filled decode 52.3→34.6;
    warm TTFT 0.41–1.38 s; VRAM peak 20,116/4,023; real 67,429 QA 5/5 27.91 s);
    Q4+DFlash 64K/96K/128K all pass (decode 98.39/98.98/96.34; free VRAM
    3,308/3,088/2,866); Q5 48K/64K/128K q8_0 vs q4_0 all-3 needle pass
    (128K q4_0 2,683.7 tok/s vs q8_0 collapse 262.8 tok/s; q4_0 free 440 MiB);
    `Basalt-RTX40` CUDA 13 live eval all pass (decode 100.8/110.5/107.8) and
    calibrated 7/7 ladder all pass (actual 2,032→242,964; prefill 3,164.6→
    1,716.8; filled decode 183.3/204.5/151.9/220.8/123.3/126.5/114.4; VRAM
    peak 20,835/3,304; warm TTFT tracked prefill, no prefix-cache reuse).
    Strata read-only probe blocked: `strata scan` says Strata does not know
    this model; engine 0.1.83 lacks Muse architecture strings (probe in
    `results/muse-glimmer-2026-12/strata/strata-bringup-probe-20261220.txt`).
    Final restored server: llama.cpp Q4-32K PID **48788** (port 18097,
    17,831 MiB used / 6,308 MiB free); Basalt stopped (port 18098 clear).
- Full report: `docs/full-audit.md`; playbook
  `docs/use-cases.md`; real prompts `docs/real-prompts.md`; presets
  `docs/presets.md`; Basalt tests `docs/engines/basalt-rtx40.md`,
  `docs/engines/basalt-cuda13.md`; cross-engine matrix
  `docs/engines/comparison-matrix.md`; Strata bring-up
  `docs/engines/strata-bringup.md`; README summary in sync.

## Context standard for all testing (updated 2026-12-19)

All new tests in the three audit repos (`qwen4-35b-a3b-rtx4090-audit`,
`deepseek-v4.1-flash-1214-rtx4090-audit`,
`muse-glimmer-1.5-30b-rtx4090-audit`) use one canonical context ladder and
reporting rule:

- **Canonical tiers (tokens):** `32,768` (32K fallback), `65,536` (64K),
  `131,072` (128K), `262,144` (256K); optional extension **`524,288` (512K)**
  only when the model/engine documents 512K+ support and VRAM/RAM fits with
  headroom.
- **Default test context:** use **262,144** wherever the model fits on this
  24 GB RTX 4090 with at least ~1 GiB VRAM free after load and the engine
  supports it. If it does not fit, use the highest canonical tier that fits,
  record the chosen tier and reason (`standard_context_tier`), and never
  silently downgrade context inside a comparison.
- **Long-context sweep:** every new model/engine validation must test the
  available canonical depths at approximately **64K, 128K and 256K actual
  prompt tokens** (512K only for a 524,288 config), using the same
  needle-in-a-haystack / code-QA prompt set and recording actual
  prompt/completion tokens. Configured `--max-context` is a cap, not a tested
  depth: record both.
- **Same context across arms:** all quants, engines, presets or settings in a
  comparison table or A/B must run at the same canonical context tier and the
  same KV/sampling settings. If one arm needs a lower tier to fit, split the
  table, label the difference, and do not call it single-variable.
- **Metadata/artifacts:** every launch config, raw JSON/CSV and report row
  records configured context, canonical tier, actual prompt tokens, KV type
  and max output. Historical results keep their original measured contexts and
  are not rewritten or relabelled.
- **Repo exceptions (measured/current):** Q4 llama.cpp/Q4-DFlash fit
  **262,144** in the long-context preset (`long-context-q4`); Q5 with GPU
  mmproj uses 32,768 and Q5 CPU-mmproj long-context uses 131,072. Legacy
  baseline/preset rows keep their recorded 32,768/131,072/262,144 contexts;
  new validation tests should use the 262,144 default where the config fits,
  and the Basalt/CUDA sweep reports configured context plus actual prompt
  tokens at ~64K/128K/~256K. OpenCode option context limits remain matched to
  their server preset.

## Benchmark protocol (mandatory for new measurements)

1. **One server at a time.** Check free port, stop other GPU servers only
   when allowed, verify idle VRAM (desktop ~1.1–1.3 GiB), record it. Do not
   leave servers running unless the task is to leave one for the user.
2. **Controlled A/B for quants:** same llama.cpp b13510 build, same mmproj,
   same context/KV/sampling/prompts; change only the model quant
   (`UD-Q4_K_XL` vs `UD-Q5_K_XL`). If Q5 needs a different offload/context
   to fit 24 GB VRAM, record the exact difference and do not label the
   comparison as single-variable.
3. **Sampling:** Muse recommended `temperature=1.0`, `top_p=0.95`,
   `top_k=64`, `seed=42`; request `chat_template_kwargs.reasoning_effort`
   explicitly (`low` for fast cells; arms `low` and `xhigh` for the
   six-problem suite; `xhigh` for the thinking probe unless documented
   otherwise). Muse's template has no "off" value (only low/medium/high/xhigh).
4. **Throughput cells:** unique random nonce in prompt, `cache_prompt=false`,
   explicit sampling, completion token cap and finish_reason recorded.
   Decode cells default 128 tokens × 3; prefill cells use the client's
   needle-in-haystack prompt and record actual prompt tokens.
5. **Readiness:** wait for `/health` 200, `/v1/models`, VRAM threshold
   (≥ 15 GiB), 2 s pause. On this PC server load takes tens of seconds; do not
   rely on `/health` alone before weights are ready.
6. **Cross-check logs:** llama.cpp writes logs to stderr; check model load,
   KV cache size, GPU/CPU layer placement (`CUDA0` buffers, CPU layers),
   context, offload, DFlash/draft acceptance (if enabled), and context
   overflow. Save logs under `logs/` and reference exact commands.
7. **VRAM/RAM:** 1 s `nvidia-smi` + psutil sampler; report peak/min and
   whether figures include the desktop; RAM is `total - available`.
8. **Quality:** smoke token, identity, six-problem JSON exact answers
   (`{"A":401,"B":4,"C":269,"D":385,"E":115,"F":89}`), thinking 17×23=`391`,
   strict JSON 3-city array, Python `is_prime` 6 cases, `merge_intervals` 8
   cases, single-turn tool calling (`get_weather` + `read_file`), vision JSON
   with code `48217` and shapes, video code `73915` (leave token budget for
   reasoning; Q5 video needed 1024, 512 failed). Record failures verbatim; do
   not hide bad answers.
9. **Noise rule:** differences below 5% are noise; report ranges/means
   (n=3 decode) and label single-sample cells as indicative. Record FAIL with
   error and last sampled memory if crash/OOM.
10. **Keep artifacts:** raw JSON/CSV/samples in `results/`, never edit
    measured values to fit prose; copy launch JSON and key log evidence.

## Local server start/stop

- First-time config: `Copy-Item .\scripts\config.example.json .\scripts\config.local.json`
  and set `llama_server_bin` / `llama_bin_dir`, `models_dir` (and optional
  `long_corpus_file`). `-ListPresets` works without config; dry-run/start/stop
  need it (or explicit flags/env). See `docs/presets.md`.
- Start Q4 (dry run first; add `-Run`):
  `.\scripts\start_muse_glimmer.ps1 -Quant Q4_K_XL -Context 32768 -Run`
- Start a preset (dry run without `-Run`; `-ListPresets` lists all six;
  conflicting explicit flags throw):
  `.\scripts\start_muse_glimmer.ps1 -Preset coding-fast -Run`
  (`chat-fast`, `coding-fast`, `quality-q5`, `long-context-q4`,
  `long-context-q5`, `q5-dflash-experimental`; field/use-case mapping in
  `docs/presets.md`).
- Start Q5:
  `.\scripts\start_muse_glimmer.ps1 -Quant Q5_K_XL -Context 32768 -Run`
  (add `-GpuLayers N`, `-NoMmapProjOffload`, `-ExtraArgs '...'`, `-Dflash`
  when needed; record the exact launch JSON written under `logs/`).
- Stop:
  `.\scripts\stop_muse_glimmer.ps1 -Label muse-glimmer-q4_k_xl-ctx32768`
  (replace quant/context in the label to match the running server).
- Server logs: `logs/<label>-stdout.log` (server stdout) and
  `logs/<label>-stderr.log` (llama.cpp errors/logs); PID file
  `logs/<label>.pid`; launch config `logs/<label>-launch.json`.
- **Currently running (after live validation 2026-12-20):** Q4_K_XL baseline
  on port 18097, PID **48788**, alias
  `muse-glimmer-1.5-30b-ud-q4_k_xl`, 32K context, no DFlash, q8_0 KV, mmproj
  GPU; 17,831 MiB VRAM used / 6,308 MiB free. OpenCode
  `strata-muse/muse-q4kxl-32k` points at this server. The Basalt CUDA 13 live
  test server on 18098 is stopped (port clear); DeepSeek ISTA-DAS-Coder and
  Swift `:18099` are stopped. Stop Muse (Q4) with
  `.\scripts\stop_muse_glimmer.ps1 -Label muse-glimmer-q4_k_xl-ctx32768`
  before starting any other GPU server (DeepSeek `:18097`, Swift `:18099`,
  Basalt `:18098`). Do not restart them unless asked. `scripts/config.local.json`
  exists locally (gitignored) with the machine's llama/Basalt paths.
- **Basalt test launcher (manual, not a repo script; CUDA 13 build):** set
  PATH to `D:\cuda13\toolkit\bin`, `D:\cuda13\toolkit\bin\x64`,
  `D:\cuda13\toolkit\nvvm\bin`, FFmpeg shared bin,
  `D:\basalt-rtx40\src\basalt-rtx40-main\bin`, then
  `basalt.exe serve PACK --python D:\basalt-rtx40\venv\Scripts\python.exe --port 18098 --host 127.0.0.1 --max-context 262144 --kv int8 --vision dynamic --max-running 1 --spec 16`.
  Use the context standard (262,144 default; sweep 64K/128K/256K).
  Stop all `basalt.exe`/Python processes matching port 18098 afterwards
  (`basalt serve` spawns Python + engine children); wait for idle VRAM
  (~1.2 GiB desktop in the latest runs). Exact logs/commands in
  `docs/engines/basalt-cuda13.md`; old CUDA 12.9 binaries are in
  `D:\basalt-rtx40\bin-cuda12.9`.

## Benchmark client usage

Cross-engine correctness gate and calibrated context sweep (stdlib Python,
any OpenAI-compatible server; save in engine subdirectory):

```powershell
python scripts\run_cross_engine_eval.py --engine llamacpp --base-url http://127.0.0.1:18097 --model muse-glimmer-1.5-30b-ud-q4_k_xl
python scripts\run_context_sweep.py --engine llamacpp --dry-run
python scripts\run_context_sweep.py --engine llamacpp --base-url http://127.0.0.1:18097 --model muse-glimmer-1.5-30b-ud-q4_k_xl --full-ladder
```

llama.cpp full benchmark client:

```powershell
$py = 'python'   # or D:\Strata0213\terminal\current\python\python.exe (psutil/Pillow)
& $py scripts\bench_muse_glimmer.py `
  --url http://127.0.0.1:18097 --model muse-glimmer-1.5-30b-ud-q4_k_xl `
  --engine-label "llama.cpp-b13510-Muse-Glimmer-1.5-30B-UD-Q4_K_XL-32K" `
  --config logs\<label>-launch.json --server-log logs\<label>-stderr.log `
  --llama-server C:\Users\MSI\muse-glimmer-bench\llama-b13510\bin\llama-server.exe `
  --llama-pid <server pid> --tests smoke,identity,decode,prefill,reasoning,thinking,json,code,code2,vision,tool,video `
  --decode-reps 3 --decode-max-tokens 128 --prefill-targets 512 2048 8192 `
  --reasoning-arms low,xhigh --reasoning-max-tokens 8192 `
  --out results\muse-glimmer-2026-12\muse-q4_k_xl-<timestamp>.json
```

## Pre-commit checks

1. Parse every `results/**/*.json` (UTF-8 BOM via `utf-8-sig`) and validate
   CSV files.
2. Parse modified PowerShell files with PowerShell's parser.
3. `python -m py_compile` modified Python scripts.
4. Scan tracked `.md`, `.ps1`, `.py`, `.json`, `.csv`, `.txt` files for
   residual Indonesian words; all tracked content must be English.
5. `git diff --check` (and `--cached --check`); ensure models, `logs/`, and
   gitignored artifacts are not staged.
6. Confirm `git status` shows only intended changes; commit on `main` and
   push to `origin main`; verify the pushed hash with `git ls-remote`.
7. Commit messages in English, concise and descriptive. Do not force-push.

## Git

- Branch `main`; remote `origin`
  (`https://github.com/adeism/muse-glimmer-1.5-30b-rtx4090-audit.git`).
- **Always use GitHub account `adeism` for this repo.** A repo-local
  credential helper (`.git/gh-adeism-credential.ps1`, wired through
  repo-local `credential.https://github.com.helper`) requests a token with
  `gh auth token --user adeism`; do not rely on the globally active `gh`
  account.
- Do not restart/stop unrelated user processes or modify VRAM/system/BIOS
  settings outside the requested task.
