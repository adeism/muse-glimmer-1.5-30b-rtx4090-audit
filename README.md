# Muse Glimmer 1.5 30B on one RTX 4090 + 128 GB RAM — UD-Q4_K_XL vs UD-Q5_K_XL + cross-engine reference

Audit of **Muse Glimmer 1.5 30B** (`unsloth/Muse-Glimmer-1.5-30B-GGUF`,
pinned revision `2f2d818a542e31d00203291df69713c8fbbf11bf`) on an RTX 4090
24 GB, 128 GB DDR5 and an i9-13900K under Windows 11. Every number in this
repository was measured on the reference machine on 2026-12-19 unless marked
upstream; raw JSON/CSV/logs are in [`results/muse-glimmer-2026-12/`](results/muse-glimmer-2026-12/).

## Top Verdict & TL;DR

Both Unsloth quants run fully on the GPU with **llama.cpp b13510** at
**32,768** configured context, q8_0 K/V and the Q4_K_M vision projector:

- **`UD-Q4_K_XL` decodes 53.35–53.44 tok/s** (mean **53.40**, 3 × 128 tokens)
  and **`UD-Q5_K_XL` decodes 41.01–41.03 tok/s** (mean **41.02**): Q4 is
  **30% faster** and leaves **6,075 MiB VRAM free** (peak 18,064 MiB) versus
  **891 MiB free** for Q5 (peak 23,248 MiB) — Q4 uses **5.3 GiB less VRAM**.
- Prefill reaches **2,067–3,471 tok/s** across **actual** prompts of
  564 / 1,633 / 5,885 / 22,719 tokens (22,719 is ~69% fill of 32K; not a
  calibrated 90–95% sweep).
- Both quants pass the smoke correctness battery: six-problem reasoning at
  `low` and `xhigh` 6/6, thinking `17×23 = 391`, strict JSON, `is_prime` 6/6,
  and 4/4 synthetic PNG vision QA. **Model self-identity:** observed raw
  reply `"I am Muse Spark, developed by Meta."` on both quants (expected
  behavior, not a wrong checkpoint).
- Optional **DFlash-2** roughly doubles decode: Q4 **103.14 tok/s**
  (128-token ×3 probe, +93%; **97.42 tok/s** on the 256-token ×3 follow-up)
  with **3,793 MiB VRAM free**; Q5 **79.83 tok/s** (128-token probe) /
  **82.39 tok/s** (256-token follow-up) only with `--no-mmproj-offload` CPU
  projector, leaving **649 MiB free** (537 MiB in the follow-up subset).
- Q4 + DFlash-2 was subsequently **validated end-to-end** (coding task
  **6.27 s**, tool calling **2/2**, synthetic PNG **4/4 in 1.31 s**; see
  [DFlash-2 reconciliation](#dflash-2-initial-probe-vs-follow-up-validation)).

Full report: **[docs/full-audit.md](docs/full-audit.md)**. Use-case playbook:
**[docs/use-cases.md](docs/use-cases.md)**. Real prompts and OpenCode setup:
**[docs/real-prompts.md](docs/real-prompts.md)**. Launch presets:
**[docs/presets.md](docs/presets.md)**.

## Cross-Engine Summary (`llama.cpp` vs `Basalt-RTX40` vs `Strata`)

| Engine / build | Support & setup | Short-prompt decode (tok/s) | Structured / DFlash-2 | Tested context (actual tokens) | VRAM peak/free (MiB) | Tool calls |
|---|---:|---:|---|---|---:|---:|
| **[`llama.cpp` b13510](docs/full-audit.md)** (`UD-Q4_K_XL`) | Official prebuilt Windows CUDA 12.4 release; zero build | **53.40** (128 tok ×3; prompt 194–196 tok, not filled context) | Optional DFlash-2: **103.14** (128 tok ×3) / **97.42** (256 tok ×3) | 32K configured: 22,719 actual (~69% fill), prefill 3,470.8 tok/s; Q4 262K configured: 180,415 actual (~69% fill), prefill 2,576 tok/s; real 67,429-token QA 5/5 in 25.59 s (3,180 tok/s prefill, filled decode 46.29) | 18,064 / 6,075 baseline; 20,346 / 3,793 Q4-DFlash subset | **2/2** |
| **[`llama.cpp` b13510](docs/full-audit.md)** (`UD-Q5_K_XL`) | Same binary; GPU mmproj at 32K, CPU mmproj required for 131K/DFlash | **41.02** (128 tok ×3) | Optional DFlash-2 CPUproj: 79.83 / 82.39 (experimental) | 32K configured: 22,719 actual, prefill 3,189.2 tok/s; Q5 131K CPUproj: 90,368 actual (~69% fill), prefill 2,821 tok/s; real 67,429 QA 5/5 31.99 s (2,941 tok/s prefill, filled decode 36.64); Q5 131K **GPU mmproj prefill collapsed to 249.9 tok/s** | 23,248 / 891 baseline; 23,602 / 537 Q5-DFlash subset | **2/2** |
| **[`Basalt-RTX40` CUDA 12.9](docs/engines/basalt-rtx40.md)** (Ada fork `143e1d220`, NVFP4 + DFlash 2) | Self-built Ada port, CUDA 12.9.86, cuBLAS 12.9.1; no official fork release with Muse at test time | **152.23** (128 tok ×3; suite decode cell, not filled context) | Native `--spec 16`: engine conv/struct/prose **146.01 / 547.09 / 107.98**; `pp16384` prefill **3,057.28**; spec0 49.87 / 49.00 / 49.87 | 32K suite: 564 / 1,633 / 5,885 actual; configured 262K real QA 67,429 actual: 5/5 in 28.12 s (prefill 2,610.0, filled decode 191.1) | 32K load 18,923 / 5,216; suite peak 19,143 / 4,996; after 67k request 19,535 / 4,604 | **1/2** (only `get_weather`) |
| **[`Basalt-RTX40` CUDA 13 rebuild](docs/engines/basalt-cuda13.md)** (same source `143e1d220`, CUDA 13.0.88, cuBLAS 13.0.2, `sm_89`) | Self-built with portable CUDA 13 toolkit; `basalt doctor` no problems; `sm_89` 315/315 targets | **143.80** (128 tok ×3; SD 4.52; suite at configured 262,144, not filled context) | Native `--spec 16`: engine conv/struct/prose **145.60 / 546.66 / 108.02**; `pp16384` **3,054.46**; spec0 49.69 / 48.81 / 49.74 | Configured 262,144 sweep passed actual **65,542 / 131,048 / 196,611 / 259,995** tokens: prefill 2,614.7 / 2,197.9 / 1,883.4 / 1,657.0; **filled-context decode 176.5 / 162.3 / 145.8 / 121.2**; walls 25.58 / 60.21 / 105.05 / 157.66 s; real 67,429 QA 5/5 in 27.04 s (2,596.2 prefill, 209.8 decode) | Suite peak 19,483 / 4,656; sweep peak **21,265 / 2,874** at 259,995 tokens; after 67k 19,941 / 4,198 | **1/2** (only `get_weather`) |
| **[`Strata`](docs/engines/strata-bringup.md)** | `TBD (Pending Bring-Up)` — **blocked on read-only probe:** `strata scan` reports `Strata does not know this model, or its files are a different build than any Strata publishes.` Engine 0.1.83 lacks Muse architecture support; see [strata bring-up playbook](docs/engines/strata-bringup.md) and `results/muse-glimmer-2026-12/strata/strata-bringup-probe-20261220.txt` | `TBD (Pending Run)` | `TBD (Pending Run)` | `TBD (Pending Run)` | `TBD (Pending Run)` | `TBD (Pending Run)` |

**Build Tax vs Gain in one line:** `llama.cpp` has **zero build tax** and is
the default (full 2/2 tool calling, GPU vision/video, 262K-tested Q4);
`Basalt-RTX40` has a **high build tax** (self-compiled Ada fork + CUDA 13
toolkit + FFmpeg 9 DLLs for video) and is worth it only for maximum
decode/structured-output throughput (**152.23 / 143.80 tok/s** short-prompt
decode and **546.66–547.09 tok/s** structured fixture; **~2.85×** Q4
baseline and **~1.48×** Q4-DFlash in the CUDA 12.9 run), not for multi-tool
flows or long-prompt prefill where it is slightly slower than llama.cpp;
`Strata` is **blocked pending bring-up** (model unknown to `strata scan`;
engine 0.1.83 lacks architecture support) with no numbers yet.

### Live validation (2026-12-20, new harnesses)

- **`llama.cpp` Q4 262K calibrated full ladder (`scripts/run_context_sweep.py`):**
  **7/7 tiers OK, 3-depth needle all pass** at actual prompts
  **2,032 / 14,530 / 30,084 / 60,000 / 119,548 / 182,264 / 242,964** tokens
  (4K/16K/32K/64K/128K/192K/256K; fills 49.61% / 88.68% for reserve-clamped
  4K/16K, 91.21–92.70% for 32K+); prefill **3,274.4 / 3,552.1 / 3,452.6 /
  3,242.6 / 2,861.1 / 2,557.5 / 2,322.1 tok/s**; filled-context decode
  **52.3 / 51.0 / 49.3 / 46.6 / 42.0 / 37.9 / 34.6 tok/s**; warm-prefix
  append (+864…+911 tokens) **0.41–1.38 s TTFT**; VRAM peak **20,116 /
  4,023 MiB**. Real 67,429-token long QA **5/5 in 27.91 s**. Raw:
  `results/muse-glimmer-2026-12/llamacpp/context-sweep/context-sweep-20261220-002719.json`
  and `results/muse-glimmer-2026-12/llamacpp/real-long-q4-262k-20261220-002719.json`.
- **`llama.cpp` Q4 + DFlash-2 sweet spot:** 64K / 96K / 128K all load with GPU
  mmproj and pass the 3-depth needle; filled-context decode **98.39 / 98.98 /
  96.34 tok/s**; peak VRAM **20,831 / 21,051 / 21,273 MiB** (free **3,308 /
  3,088 / 2,866 MiB**). 128K is the highest tested DFlash context; see
  `results/muse-glimmer-2026-12/llamacpp/q4-dflash-sweet-spot/`.
- **`llama.cpp` Q5 KV cliff:** at 48K/64K, `q4_0` vs `q8_0` is stable
  (prefill **3,057.1 / 2,966.3** vs **3,055.6 / 2,951.6 tok/s**) and saves
  **180 / 232 MiB** peak VRAM; at 128K, `q8_0` collapses to **262.8 tok/s**
  (TTFT 455.38 s) while `q4_0` stays **2,683.7 tok/s** (TTFT 44.99 s) with
  all-3 needle pass, but leaves only **440 MiB free**. Treat `q4_0` 128K as
  experimental/tight; raw: `results/muse-glimmer-2026-12/llamacpp/q5-cliff/`.
- **`Basalt-RTX40` CUDA 13 live eval + calibrated full ladder:** eval all
  checks passed (short-prompt decode **100.8 / 110.5 / 107.8 tok/s**); sweep
  **7/7 tiers OK, 3-depth needle all pass** at the same actual prompts
  (2,032→242,964 tokens), prefill **3,164.6 / 3,070.3 / 2,931.2 / 2,660.6 /
  2,257.0 / 1,941.4 / 1,716.8 tok/s**, filled-context decode **183.3 / 204.5 /
  151.9 / 220.8 / 123.3 / 126.5 / 114.4 tok/s**, VRAM peak **20,835 / 3,304
  MiB**. Warm-prefix TTFT tracked full prefill (no prefix-cache reuse observed
  on this Basalt config). Raw:
  `results/muse-glimmer-2026-12/basalt-cuda13/context-sweep/`.
- **`Strata`:** still blocked; read-only probe saved at
  `results/muse-glimmer-2026-12/strata/strata-bringup-probe-20261220.txt`.
  Full tables and caveats: [docs/engines/comparison-matrix.md](docs/engines/comparison-matrix.md).

Deep dives: **[docs/engines/comparison-matrix.md](docs/engines/comparison-matrix.md)**
(controlled vs engine-native tables, context curve matrix, VRAM cliff
tracker, fairness rules) · **[docs/engines/basalt-rtx40.md](docs/engines/basalt-rtx40.md)**
· **[docs/engines/basalt-cuda13.md](docs/engines/basalt-cuda13.md)** (bring-up
summary box) · **[docs/engines/strata-bringup.md](docs/engines/strata-bringup.md)**
· **[patches/README.md](patches/README.md)** (minimal patch conventions).

## DFlash-2: initial probe vs follow-up validation

The first DFlash-2 run in [docs/full-audit.md](docs/full-audit.md) was only a
**3 × 128-token decode probe**, and it explicitly warned *"Quality/vision
were not retested with DFlash"*. That disclaimer applied to that initial
probe only. The follow-up suite in [docs/use-cases.md](docs/use-cases.md)
then validated **Q4-DFlash** end-to-end: smoke, prefill 3/3, reasoning `low`
6/6, thinking `391`, strict JSON, code `is_prime` 6/6, `merge_intervals` 8/8,
**tool calling 2/2**, synthetic PNG **4/4 in 1.31 s**, real coding **6.27 s**
and real screenshot **4/4 in 2.10 s**; 256-token ×3 decode mean **97.42
tok/s** (accepted 451/933 = 48.3%).

**Q5-DFlash-CPUproj remains experimental:** one reasoning-low sample scored
5/6 (`D=3025`), CPU vision took 20.24 s, and VRAM free fell to 537 MiB; its
256-token decode mean is 82.39 tok/s. Verify before relying on Q5 DFlash.

## Context fill and decode methodology note

Never confuse **allocated context** with **actual prompt tokens**, or
**short-prompt decode** with **filled-context decode**:

- Historical long-context runs in this repo tested **~69% actual fill**:
  `22,719 / 32,768` (69.3%), `90,368 / 131,072` (68.9%), and
  `180,415 / 262,144` (68.8%); the real 67,429-token codebase QA rows are
  lower fill still. They are not calibrated 90–95% fill sweeps.
- Baseline decode cells (Q4 53.40, Q5 41.02, Basalt 152.23 / 143.80 tok/s)
  were measured on **short prompts**, not filled context. Filled-context
  decode is reported only where explicitly measured after a long prompt
  (e.g. Q4 262K real QA 46.29 tok/s at 67,429 tokens; Q5 131K CPUproj 36.64
  tok/s at 67,429 tokens; Basalt CUDA 12.9 191.1 tok/s at 67,429 tokens;
  Basalt CUDA 13 209.8 tok/s at 67,429 tokens and sweep values 176.5 / 162.3
  / 145.8 / 121.2 tok/s at 65,542 / 131,048 / 196,611 / 259,995 tokens).
- For calibrated **90–95% fill**, **filled-context decode**, **warm prefix +
  ~1K append**, and **3-depth multi-needle** (10% / 50% / 90%), use
  **[scripts/run_context_sweep.py](scripts/run_context_sweep.py)**. Live
  2026-12-20 sweeps filled the `llama.cpp` Q4 and `Basalt-RTX40` CUDA 13 rows
  in [docs/engines/comparison-matrix.md §3](docs/engines/comparison-matrix.md#3-cross-engine-context-curve-comparison-4k---256k);
  `Strata` rows remain `TBD (Calibrated Sweep Pending)` because Strata is
  blocked on model/architecture support. The exact fill-in commands are in
  that section.

## 30-Second Copy-Paste Quickstart

### 1. Download the model files (minimum ~17.9 GiB)

Hugging Face: <https://huggingface.co/unsloth/Muse-Glimmer-1.5-30B-GGUF>,
pinned revision **`2f2d818a542e31d00203291df69713c8fbbf11bf`**.

| Component | Size | Needed for |
|---|---:|---|
| `Muse-Glimmer-1.5-30B-UD-Q4_K_XL.gguf` | 14.61 GiB (15,686,273,120 bytes) | Required (Q4 weights) |
| `mmproj-Muse-Glimmer-1.5-30B-Q4_K_M.gguf` | 1.55 GiB (1,664,293,824 bytes) | Required (vision/video projector) |
| `dflash-Muse-Glimmer-1.5-30B-Q4_K_M.gguf` | 1.75 GiB (1,883,987,232 bytes) | Optional DFlash-2 drafter |
| `Muse-Glimmer-1.5-30B-UD-Q5_K_XL.gguf` | 20.28 GiB (21,777,060,128 bytes) | Optional quality-leaning Q5 (full audit set total 38.20 GiB) |

- **Minimum Daily Fast set** (Q4 + mmproj + DFlash-2): **~17.9 GiB**.
- **Q4 without DFlash**: **~16.2 GiB**.
- **Full audit set** (adds Q5): **38.20 GiB** / 41,011,614,304 bytes.

### 2. Launch `llama-server` (b13510 or newer with Muse support)

Replace `<MODEL_DIR>` with the folder holding the GGUFs (and ensure
`llama-server` is on `PATH` or use its full path).

**Daily Fast — Q4 + DFlash-2, 32K context**

Windows PowerShell:

```powershell
$MODEL_DIR = "<MODEL_DIR>"
llama-server --model "$MODEL_DIR\Muse-Glimmer-1.5-30B-UD-Q4_K_XL.gguf" `
  --mmproj "$MODEL_DIR\mmproj-Muse-Glimmer-1.5-30B-Q4_K_M.gguf" `
  -md "$MODEL_DIR\dflash-Muse-Glimmer-1.5-30B-Q4_K_M.gguf" `
  --spec-type draft-dflash2 `
  --alias muse-glimmer-1.5-30b-ud-q4_k_xl --host 127.0.0.1 --port 18097 `
  --ctx-size 32768 --n-gpu-layers 99 --threads 16 --batch-size 2048 --ubatch-size 512 `
  --flash-attn on --cache-type-k q8_0 --cache-type-v q8_0 --jinja `
  --temp 1.0 --top-p 0.95 --top-k 64 --seed 42 --parallel 1
```

Linux bash:

```bash
MODEL_DIR="<MODEL_DIR>"
llama-server --model "$MODEL_DIR/Muse-Glimmer-1.5-30B-UD-Q4_K_XL.gguf" \
  --mmproj "$MODEL_DIR/mmproj-Muse-Glimmer-1.5-30B-Q4_K_M.gguf" \
  -md "$MODEL_DIR/dflash-Muse-Glimmer-1.5-30B-Q4_K_M.gguf" \
  --spec-type draft-dflash2 \
  --alias muse-glimmer-1.5-30b-ud-q4_k_xl --host 127.0.0.1 --port 18097 \
  --ctx-size 32768 --n-gpu-layers 99 --threads 16 --batch-size 2048 --ubatch-size 512 \
  --flash-attn on --cache-type-k q8_0 --cache-type-v q8_0 --jinja \
  --temp 1.0 --top-p 0.95 --top-k 64 --seed 42 --parallel 1
```

**Long Context — Q4, 262K context (no DFlash; not tested at 262K)**

Windows PowerShell:

```powershell
$MODEL_DIR = "<MODEL_DIR>"
llama-server --model "$MODEL_DIR\Muse-Glimmer-1.5-30B-UD-Q4_K_XL.gguf" `
  --mmproj "$MODEL_DIR\mmproj-Muse-Glimmer-1.5-30B-Q4_K_M.gguf" `
  --alias muse-glimmer-1.5-30b-ud-q4_k_xl --host 127.0.0.1 --port 18097 `
  --ctx-size 262144 --n-gpu-layers 99 --threads 16 --batch-size 2048 --ubatch-size 512 `
  --flash-attn on --cache-type-k q8_0 --cache-type-v q8_0 --jinja `
  --temp 1.0 --top-p 0.95 --top-k 64 --seed 42 --parallel 1
```

Linux bash:

```bash
MODEL_DIR="<MODEL_DIR>"
llama-server --model "$MODEL_DIR/Muse-Glimmer-1.5-30B-UD-Q4_K_XL.gguf" \
  --mmproj "$MODEL_DIR/mmproj-Muse-Glimmer-1.5-30B-Q4_K_M.gguf" \
  --alias muse-glimmer-1.5-30b-ud-q4_k_xl --host 127.0.0.1 --port 18097 \
  --ctx-size 262144 --n-gpu-layers 99 --threads 16 --batch-size 2048 --ubatch-size 512 \
  --flash-attn on --cache-type-k q8_0 --cache-type-v q8_0 --jinja \
  --temp 1.0 --top-p 0.95 --top-k 64 --seed 42 --parallel 1
```

### 3. Generic OpenAI-compatible client settings (OpenCode, Cline, Open WebUI)

| Setting | Value |
|---|---|
| Base URL | `http://127.0.0.1:18097/v1` |
| API key | `local` (any non-empty string; server is local) |
| Model / alias | `muse-glimmer-1.5-30b-ud-q4_k_xl` |
| Sampling | `temperature=1.0`, `top_p=0.95`, `top_k=64`, `min_p=0.0`, `seed=42` (Muse recommended; deterministic cells used `temperature=0.0`) |
| Reasoning effort | `low` for fast/agent work, `medium`/`high`/`xhigh` when needed; pass `chat_template_kwargs: {"reasoning_effort": "low"}`. **There is no `off` value.** |
| Output budget | `max_tokens >= 1024` (use `>= 8192` for `xhigh` six-problem; video Q5 needed 1024) |
| Context limit | 32,768 for Daily Fast / 262,144 for Long Context server |

`top_k` and `chat_template_kwargs` are supported by llama.cpp; clients that
do not expose them still work with the OpenAI defaults but may be more verbose
or use a different reasoning effort default (`xhigh` is the model's upstream
default).

### 4. Repo helper scripts

Copy [`scripts/config.example.json`](scripts/config.example.json) to
`scripts/config.local.json` (gitignored) and set your local paths once. The
Windows launchers resolve **CLI parameter > env (`LLAMA_BIN_DIR`,
`MUSE_MODELS_DIR`, `MUSE_PORT`, `MUSE_HOST`) > `scripts/config.local.json` >
actionable error**:

```powershell
Copy-Item .\scripts\config.example.json .\scripts\config.local.json
.\scripts\start_muse_glimmer.ps1 -ListPresets
.\scripts\start_muse_glimmer.ps1 -Preset coding-fast -Run
.\scripts\stop_muse_glimmer.ps1 -Label muse-coding-q4-32k-dflash
```

Presets, client settings per use case and personal OpenCode option names live
in [docs/presets.md](docs/presets.md) and
[docs/real-prompts.md](docs/real-prompts.md). Only one server runs on
`:18097` at a time; stop the active server before switching presets.

## Key Gotchas

> [!WARNING]
> **Reasoning token cap:** Muse's chat template has **no "off" mode** — only
> `low`, `medium`, `high`, `xhigh`. Even `reasoning_effort=low` emits
> reasoning tokens that count toward `completion_tokens`. Use
> `max_tokens >= 1024`; Q5 video hit its 512 cap while reasoning (no final
> answer) and passed with 1024; `xhigh` six-problem truncated at 4096 and
> passed with 8192. Leave headroom in every client.

> [!WARNING]
> **Q5 24 GB VRAM cliff:** with the display attached to the RTX 4090
> (~1.05 GiB desktop idle VRAM), Q5 baseline leaves only **891 MiB free**.
> Q5 at **128K context with GPU mmproj** loads (23,526 MiB) but **prefill
> collapses to 249.9 tok/s** (90,368 tokens in 363.2 s). Use
> `--no-mmproj-offload` for Q5 long-context (2,821 tok/s prefill, but CPU
> vision takes ~19.6 s/image) or Q5 + DFlash (649 MiB free probe / 537 MiB
> subset; CPU vision 20.24 s), or stay on Q4. Q4-DFlash is also not tested
> above 32K. New 2026-12-20 data: `q4_0` KV at 128K avoids the q8_0 prefill
> collapse (2,683.7 vs 262.8 tok/s, 3-depth needle pass) but leaves only
> **440 MiB free**; treat it as experimental/tight and prefer Q4 or Q5
> CPU-mmproj for production.

> [!TIP]
> **Model self-identity:** both quants reply
> `"I am Muse Spark, developed by Meta."` to identity prompts. This is the
> observed behavior of the checkpoint (not "Muse Glimmer 1.5" and not a wrong
> download); record it, do not "fix" it.

## Reproducibility & Exact Test Machine State

<details>
<summary>Reproducibility & Exact Test Machine State</summary>

- **GPU:** RTX 4090 24 GB (24,563 MiB reported by llama.cpp), driver 616.92;
  **display on the RTX 4090** (1920×1080@60; Intel UHD 770 present but idle);
  desktop idle VRAM ~1.05 GiB (1,048–1,084 MiB in baseline tests; 909–1,246
  MiB across Basalt runs).
- **CPU/RAM/OS:** i9-13900K 24C/32T; 4×32 GB Corsair DDR5-5200 running at
  **4000 MT/s** (not the 5200 MT/s audit baseline); 127.7 GiB visible RAM;
  Windows 11.
- **llama.cpp:** b13510 (`1.2.0-dev`, build 13510, commit `7ba3a0f95`, Clang
  22.1.8, official Windows x86_64 CUDA 12.4 release) extracted to
  `C:\Users\MSI\muse-glimmer-bench\llama-b13510\bin`; models in
  `D:\llm-models\Muse-Glimmer-1.5-30B-GGUF\`.
- **Model hashes:** `UD-Q4_K_XL` sha256
  `638bff03d01a73b9a6efb869f8044e629f42664e947d1fc41956cdc192d584fa`;
  `UD-Q5_K_XL` sha256
  `875403b2b9fa8764ad62953b323f196814361ef3067f50e645f329f31869cb54`;
  `mmproj-Q4_K_M` sha256
  `117d56155de6e58119cc05d29ec1a7a9870c27430ec519648c3323bd3179a629`;
  `dflash-Q4_K_M` sha256
  `06617fd223cfaaa9ced6eb06d926a63e28b91f3ddfe9601de39933203f0e4be9`.
- **Basalt-RTX40:** Ada fork source clone
  `D:\basalt-rtx40\src\basalt-rtx40-main` at commit
  `143e1d22007b6f51ffa5b70cf42ecd37fa016f8a`; CUDA 12.9 binaries backed up in
  `D:\basalt-rtx40\bin-cuda12.9`; current `bin/` rebuilt with portable CUDA
  13 toolkit at `D:\cuda13\toolkit` (nvcc 13.0.88, cuBLAS 13.0.2); Python
  venv `D:\basalt-rtx40\venv\Scripts\python.exe`; pack
  `D:\basalt-rtx40\models\muse-glimmer-1.5\Muse-Glimmer-1.5-30B-NVFP4.basalt`
  (19,307,681,408 bytes, SHA-256
  `81e22de281e86879333edc91f5a0b1c9e0bbd98c58f9a6da013921260cab385e`);
  shared FFmpeg 9 DLLs in
  `D:\basalt-rtx40\ffmpeg-shared\ffmpeg-master-latest-win64-gpl-shared\bin`
  (required for video).
- **Strata:** no Muse Glimmer 1.5 bring-up was attempted in this repository;
  see [docs/engines/strata-bringup.md](docs/engines/strata-bringup.md).
- Exact per-cell tables, engine load logs and caveats:
  [docs/full-audit.md](docs/full-audit.md),
  [docs/engines/basalt-rtx40.md](docs/engines/basalt-rtx40.md),
  [docs/engines/basalt-cuda13.md](docs/engines/basalt-cuda13.md). Raw files:
  `results/muse-glimmer-2026-12/`.

</details>

## Related audit repositories

All four audits run on the same RTX 4090 24 GB + 128 GB machine and share the
context standard; use them together for routing:

| Repository | Focus / when to use |
|---|---|
| [`qwen4-35b-a3b-rtx4090-audit`](https://github.com/adeism/qwen4-35b-a3b-rtx4090-audit) | Daily 262K-context coding/agent speed: Swift `UkisAI-GSQ-RCO-IQ3_S` + MTP on Strata 0.1.83 (262,144 default context; 242.9 tok/s at 128K in that audit, ~19.1-19.7 GiB VRAM). Pick it when pure long-context daily speed and tool-agent throughput come first. |
| [`deepseek-v4.1-flash-1214-rtx4090-audit`](https://github.com/adeism/deepseek-v4.1-flash-1214-rtx4090-audit) | Large memory-bound model feasibility: `UD-IQ3_XXS` 394.7 GB / official ISTA-DAS-Coder 178.51 GiB; Strata-only context <=32K; patched Strata 5.97 tok/s mean or official Coder 20.93 tok/s mean (20.93 per that audit). Use for feasibility/quality experiments, not as a daily driver. |
| [`mistral-5-nano-nemochonk-95b-rtx4090-audit`](https://github.com/adeism/mistral-5-nano-nemochonk-95b-rtx4090-audit) | Mistral 5 Nano / NemoChonk Nano 95B-A7B Preview 8-bit `UD-Q8_K_XL` (MXFP4 experts + BF16 rest) on llama.cpp b13559: 25.43 tok/s warm short-prompt decode, 6/6 six-problem at low/high/max, 4/4 synthetic vision, 2/2 tool calling; 4K/32K calibrated sweep, long tiers TBD. Pick it for 95B-A7B multimodal MoE evaluation on 24 GB VRAM, not as a daily 262K long-context speed driver. |

Choose **Muse Glimmer 1.5 30B** (this repo) when you need image/video input,
its Muse-specific behavior, the Q4/Q5 llama.cpp baseline (53.40 / 41.02 tok/s),
or the NVFP4/Basalt throughput path (143.80-152.23 tok/s short-prompt decode,
546.66-547.09 tok/s structured fixture). Ports are shared: only one of these
servers can own the GPU at a time (`:18097` Muse, `:18096` Mistral 5 Nano,
`:18099` Qwen4 Swift, `:18098` Basalt).

## Repository Map

| Path | Contents |
|---|---|
| [`docs/`](docs/) | Baseline audit, use cases, real prompts, presets: [docs/full-audit.md](docs/full-audit.md), [docs/use-cases.md](docs/use-cases.md), [docs/real-prompts.md](docs/real-prompts.md), [docs/presets.md](docs/presets.md) |
| [`docs/engines/`](docs/engines/) | [comparison-matrix.md](docs/engines/comparison-matrix.md), [basalt-rtx40.md](docs/engines/basalt-rtx40.md), [basalt-cuda13.md](docs/engines/basalt-cuda13.md), [strata-bringup.md](docs/engines/strata-bringup.md) |
| [`patches/`](patches/) | [Patch conventions and index](patches/README.md) for custom engine builds |
| [`scripts/`](scripts/) | [start_muse_glimmer.ps1](scripts/start_muse_glimmer.ps1), [stop_muse_glimmer.ps1](scripts/stop_muse_glimmer.ps1), [bench_muse_glimmer.py](scripts/bench_muse_glimmer.py), [real_prompt_tests.py](scripts/real_prompt_tests.py), [muse_context_sweep.py](scripts/muse_context_sweep.py), [run_cross_engine_eval.py](scripts/run_cross_engine_eval.py), [run_context_sweep.py](scripts/run_context_sweep.py), [config.example.json](scripts/config.example.json), asset generators |
| [`results/`](results/) | Raw JSON/CSV/samples/logs, existing files untouched: [`results/muse-glimmer-2026-12/`](results/muse-glimmer-2026-12/); pending Strata slot [`results/muse-glimmer-2026-12/strata/`](results/muse-glimmer-2026-12/strata/) |
| [`assets/`](assets/) | Deterministic [vision-test.png](assets/vision-test.png), [video-test.mp4](assets/video-test.mp4), and real [screenshot-round2.png](assets/screenshot-round2.png) |
| [`AGENTS.md`](AGENTS.md) | Workspace guide, benchmark protocol, context standard, machine state |
| [`LICENSE`](LICENSE) | MIT for scripts and patches; CC BY 4.0 for reports and measurement data |

## License

Scripts and patches are licensed under the **MIT License** (Copyright 2026
Ade Ismail). Benchmark reports, documentation, and measurement data are
licensed under **CC BY 4.0**. See [LICENSE](LICENSE).
