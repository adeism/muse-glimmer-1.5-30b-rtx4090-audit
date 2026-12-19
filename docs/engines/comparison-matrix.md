# Cross-Engine Comparison Matrix — Muse Glimmer 1.5 30B on RTX 4090 (24 GB)

This reference compares the engines measured in this repository (`llama.cpp`
b13510, `Basalt-RTX40` CUDA 12.9 build, `Basalt-RTX40` CUDA 13 rebuild)
against `Strata`, which has **no Muse Glimmer 1.5 measurements in this
repository** and is marked `TBD (Pending Bring-Up)` / `TBD (Pending Run)`
where appropriate. Every numeric value below is copied from the measured
reports in this repo (sources named inline); upstream claims are not treated
as local measurements.

Sources:

- [Full llama.cpp audit](../full-audit.md) — baseline Q4/Q5 and DFlash-2 probe
- [Use-case playbook and follow-ups](../use-cases.md)
- [Real-prompt validation](../real-prompts.md)
- [Basalt-RTX40 CUDA 12.9 test](basalt-rtx40.md)
- [Basalt-RTX40 CUDA 13 rebuild and 64K–260K sweep](basalt-cuda13.md)
- [Strata bring-up playbook](strata-bringup.md)
- Raw evidence: `results/muse-glimmer-2026-12/`

---

## 1. Support and Readiness Matrix

| Dimension | `llama.cpp` (b13510) | `Basalt-RTX40` (CUDA 12.9 + CUDA 13 rebuild) | `Strata` |
|---|---|---|---|
| **Upstream support for Muse Glimmer 1.5 30B** | Official llama.cpp **b13510** (`1.2.0-dev`, build 13510, commit `7ba3a0f95`, Clang 22.1.8, Windows x86_64 CUDA 12.4 release) includes Muse Glimmer 1.5 support (Dec 18–19 commits #35153 vision, #35170 video frame sampling, #35195 BF16 accumulation). Older builds tested (b13400/b13029/b12445/b10715/b10712) do not know the `muse-glimmer` architecture. | Upstream `jesdga95/basalt` **v0.10.0** contains Muse Glimmer 1.5 support but targets Blackwell only (`sm_120`/`sm_121`). Ada support comes from `FahadAlAlawi/Basalt-RTX40` PR #65 merged at `143e1d22007b6f51ffa5b70cf42ecd37fa016f8a` (upstream 0.10.0 + follow-up fixes + Ada port). No official fork release with Muse existed at test time (latest fork release/tag v0.3.14, upstream 0.9.0); binaries report `Basalt-RTX40-v0.3.14`. | `TBD (Pending Bring-Up)` — no Strata Muse Glimmer 1.5 bring-up is recorded; see [strata-bringup.md](strata-bringup.md). |
| **Model format** | Unsloth Dynamic v3.1 GGUF: `UD-Q4_K_XL` 15,686,273,120 bytes (14.61 GiB), `UD-Q5_K_XL` 21,777,060,128 bytes (20.28 GiB), `mmproj-...Q4_K_M.gguf` 1,664,293,824 bytes (1.55 GiB), optional `dflash-...Q4_K_M.gguf` 1,883,987,232 bytes (1.75 GiB). Full audit set total 41,011,614,304 bytes (38.20 GiB). | `Muse-Glimmer-1.5-30B-NVFP4.basalt`, 19,307,681,408 bytes (17.98 GiB), SHA-256 `81e22de281e86879333edc91f5a0b1c9e0bbd98c58f9a6da013921260cab385e`, byte-identical to upstream `jesdga/Muse-Glimmer-1.5-Basalt`. Loads 16.33 GiB GPU weights including 1.74 GiB DFlash 2 drafter (`--spec 16`), or 14.59 GiB with `--spec 0`. | `TBD (Pending Bring-Up)`. |
| **Vision (`mmproj`) & video support** | Yes. Q4_K_M mmproj on GPU for Q4/Q5 baseline and Q4-DFlash; CPU projector via `--no-mmproj-offload` for Q5 long-context and Q5-DFlash. Synthetic PNG 4/4: Q4 5.13 s, Q5 3.01 s, Q4-DFlash 1.31 s, Q4-262K 5.10 s, Q5-DFlash CPU 20.24 s. Real screenshot 4/4: Q4 low 3.96 s, Q4-DFlash 2.10 s, Q5 low 4.99 s. Video 3 s MP4 (`73915`): Q4 7.55 s; Q5 512 cap failed, 1024 cap 20.89 s. | Yes, `--vision dynamic`. Synthetic PNG 4/4: 2.01 s (CUDA 12.9), 1.97 s (CUDA 13). Real screenshot 4/4: 2.16 s (12.9) / 2.1826 s (13). Video `73915`: 2.18 s (12.9) / 1.74 s (13), requires external shared FFmpeg 9 DLLs on PATH (`video on, FFmpeg 9 (libavformat 63.22.100)`); without them the server logs `video off`. | `TBD (Pending Bring-Up)`. |
| **Speculative decoding (DFlash-2) support** | Optional DFlash-2 GGUF drafter (`-md ...dflash...Q4_K_M.gguf --spec-type draft-dflash2`). Q4 128-token ×3 decode mean 103.14 tok/s (+93%; accepted 236/427 = 55.3%), 256-token ×3 mean 97.42 tok/s (accepted 451/933 = 48.3%); Q5-DFlash-CPUproj 256-token ×3 mean 82.39 tok/s (accepted 467/889 = 52.5%), experimental. | Native DFlash 2 (`--spec 16`). `basalt-bench` spec16 conv/struct/prose: 146.01 / 547.09 / 107.98 tok/s (CUDA 12.9) and 145.60 / 546.66 / 108.02 tok/s (CUDA 13); struct acceptance 98.75% / 98.73%. spec0: 49.87 / 49.00 / 49.87 (12.9) and 49.69 / 48.81 / 49.74 (13). Server 128-token ×3 decode mean 152.23 tok/s (12.9), 143.80 tok/s (13; SD 4.52). | `TBD (Pending Bring-Up)`. |
| **Max tested context** | Suite baseline 32,768 configured (prefill/needle actual prompts 564 / 1,633 / 5,885 / 22,719 tokens; 22,719 is ~69% fill). Follow-ups: Q4 configured 262,144 with actual 180,415-token prefill at 2,576 tok/s (needle ✓, 72.1 s) and 67,429-token real codebase QA 5/5 in 25.59 s / 3,180 tok/s prefill; Q5 configured 131,072 with CPU mmproj, 90,368-token prefill at 2,821 tok/s (needle ✓) and 67,429-token QA 5/5 in 31.99 s / 2,941 tok/s prefill. Q5 131K with GPU mmproj collapsed to 249.9 tok/s prefill. Trained 1,048,576 **not tested**. | Initial 32,768 and 262,144 runs; 67,429-token real QA 5/5 in 28.12 s (12.9) / 27.04 s (13) at 262,144 configured. CUDA 13 sweep at 262,144 configured passed actual prompts **65,542 / 131,048 / 196,611 / 259,995 tokens** (single needle `48217`, `cache_n=0`, `stop`). Engine reports 615,103-position KV pool ceiling; 512K (524,288) and 1M **not tested**. | `TBD (Pending Bring-Up)`. |
| **Setup effort** | **Pre-built binary.** Official `llama-b13510-bin-win-cuda-12.4-x64.zip` (407,798,680 bytes, sha256 `a058d41c…e6d53`) + `cudart-llama-bin-win-cuda-12.4-x64.zip` (391,443,627 bytes, sha256 `8c79a9b2…ae1d6`); no compile/patch. Repo scripts provide start/stop helpers. | **Compile/patch required.** Source `143e1d220…`; MSVC 19.44.35216, Ninja, Release `sm_89`. First built with CUDA 12.9.86 (local `release.yml` `CUDA_VERSION` edited 13.0.2→12.9 only; bench JSON `143e1d2200-dirty`), then rebuilt unchanged with portable CUDA 13.0.88 toolkit at `D:\cuda13\toolkit` (nvcc 13.0.88, cuBLAS 13.0.2, 315/315 targets; `basalt doctor` `no problems found`). Python server venv `D:\basalt-rtx40\venv\Scripts\python.exe` (3.12.9, packages match `uv.lock`). Shared FFmpeg 9 DLLs needed for video. No official Ada release with Muse existed. | `TBD (Pending Bring-Up)` — see [strata-bringup.md](strata-bringup.md). |

---

## 2. Controlled vs Engine-Native Performance Matrix

### 2.1 Controlled (Apples-to-Apples at 32K)

The only single-variable controlled comparison in this repository is
**`UD-Q4_K_XL` vs `UD-Q5_K_XL` on llama.cpp b13510** at configured
**32,768** context: same build, same q8_0 K/V, flash-attn on, all 53/53 layers
+ Q4_K_M mmproj on GPU, same sampling (`temperature=1.0`, `top_p=0.95`,
`top_k=64`, `seed=42`), same prompts; only quant changed. Source:
[full audit](../full-audit.md).

| Controlled metric (32K) | `UD-Q4_K_XL` | `UD-Q5_K_XL` | Delta |
|---|---:|---:|---|
| Decode 128 tok × 3 (short ~194–196-token prompt, not filled-context) | 53.42 / 53.44 / 53.35 (mean **53.40**) | 41.01 / 41.03 / 41.03 (mean **41.02**) | Q4 1.30× (+30.2%) |
| Prefill @ actual 564 / 1,633 / 5,885 / 22,719 tokens (tok/s) | 2,377.7 / 2,960.5 / 3,464.0 / 3,470.8 | 2,066.7 / 2,850.0 / 3,174.9 / 3,189.2 | Q4 1.04–1.15× |
| Needle retrieval (4 depths, `48217`) | 4/4 ✓ | 4/4 ✓ | Equal |
| Quality parity: six-problem `low`/`xhigh`; thinking `391`; strict JSON; `is_prime` 6/6; vision 4/4 | All pass (low 773 tok/14.73 s; xhigh 7,633 tok/146.20 s; vision 5.13 s) | All pass (low 907 tok/22.38 s; xhigh 5,050 tok/125.01 s; vision 3.01 s) | Equal on this smoke suite |
| Peak VRAM / min free | 18,064 / 6,075 MiB | 23,248 / 891 MiB | Q4 5.3 GiB less |
| Load ready | 11.73 s | 15.81 s | Q4 faster start |

**Non-identical variables to keep in mind below this table:**

- The Q4 vs Q5 rows are controlled on the variables above; the **DFlash-2
  probe is not controlled**: Q4 kept mmproj on GPU (mean 103.14 tok/s
  128-token ×3 / 97.42 tok/s 256-token ×3; peak 20,408 / 3,731 MiB,
  subset 20,346 / 3,793 MiB), while Q5 needed `--no-mmproj-offload` CPU
  projector (79.83 / 82.39 tok/s; peak 23,490 / 649 MiB, subset 23,602 /
  537 MiB). Q5-DFlash is experimental (one reasoning-low sample 5/6).
- **Cross-engine (not controlled, different weights/containers):** KV cache
  differs (`q8_0` on llama.cpp vs `--kv int8` on Basalt); mmproj placement
  differs (GPU Q4_K_M vs Basalt `--vision dynamic`, CPU on Q5 DFlash/long);
  runtime differs (llama.cpp official **CUDA 12.4** b13510 vs self-built
  Basalt **CUDA 12.9.86** then **CUDA 13.0.88**, cuBLAS 12.9.1 vs 13.0.2);
  configured context differs (Basalt CUDA 12.9 suite at 32,768 vs CUDA 13
  suite at configured 262,144; see context column in §3).
- **Short-prompt vs filled-context decode:** all baseline 128-token decode
  cells (53.40 / 41.02 / 103.14 / 152.23 / 143.80 tok/s) were measured on
  short prompts, not on a full haystack. Filled-context decode exists only
  where explicitly reported at a long prompt in §3.

### 2.2 Engine-Native Advantage (cross-engine, indicative, not a controlled A/B)

| Engine | Native strengths (measured evidence in this repo) | Limitations observed |
|---|---|---|
| **`llama.cpp` b13510** | Zero-build official Windows CUDA 12.4 release. Full **2/2** parallel tool calling on Q4 and Q5 (also Q4 `xhigh`, Q4-DFlash). Full choice of `UD-Q4_K_XL` (53.40 tok/s short-prompt decode, 18,064 / 6,075 MiB peak/free) or `UD-Q5_K_XL` (41.02 tok/s, 23,248 / 891 MiB); optional DFlash-2: Q4 103.14 tok/s 128-token ×3 / 97.42 tok/s 256-token ×3, subset all pass (coding 6.27 s, screenshot 2.10 s, tool 2/2, vision 4/4 1.31 s, peak 20,346 / 3,793 MiB). Real 67,429-token codebase QA 5/5 in 25.59 s at Q4 262K configured (prefill 3,180 tok/s, **filled-context decode 46.29 tok/s**); Q5 131K CPUproj 5/5 in 31.99 s (prefill 2,941 tok/s, filled-context decode 36.64 tok/s). Video 7.55 s Q4 / 20.89 s Q5 (1024 cap). | Q5 131K with GPU mmproj loaded but prefill collapsed to 249.9 tok/s (90,368 tokens in 363.2 s); Q5 DFlash requires CPU mmproj and leaves 537 MiB free; spec16 structured decode (546.66–547.09 tok/s) and Basalt decode (143.80–152.23 tok/s) are far above llama.cpp Q4/DFlash; 1M trained context untested. |
| **`Basalt-RTX40`** | Native Meta NVFP4 pack + native DFlash 2: **152.23 tok/s** (CUDA 12.9) / **143.80 tok/s** (CUDA 13) 128-token short-prompt decode mean; structured engine fixture **547.09 / 546.66 tok/s** (98.75% / 98.73% acceptance), conv 146.01 / 145.60, prose 107.98 / 108.02, spec0 ~49–50 tok/s; 16K prefill `pp16384` 3,057.28 / 3,054.46 tok/s; CUDA 13 calibrated-at-target sweep (single needle, ~100% of each target, configured 262,144) at actual **65,542 / 131,048 / 196,611 / 259,995 tokens**: prefill **2,614.7 / 2,197.9 / 1,883.4 / 1,657.0 tok/s**, **filled-context decode 176.5 / 162.3 / 145.8 / 121.2 tok/s**, walls 25.58 / 60.21 / 105.05 / 157.66 s, peak VRAM **21,265 / 2,874 MiB**; real coding 2.88 / 2.9002 s, screenshot 4/4 2.16 / 2.1826 s, 67,429-token QA 5/5 28.12 / 27.04 s (filled decode 191.1 / 209.8 tok/s); video 2.18 / 1.74 s with shared FFmpeg 9 DLLs. | Self-built Ada port (no official fork release with Muse; upstream 0.10.0 Blackwell-only). Tool calling **1/2** (only `get_weather`) in suite and 4/4 targeted probes; one nonce-prefixed `low` reasoning sample 4/6 (CUDA 12.9; targeted `low` 6/6 twice, `medium`/`high` 6/6, CUDA 13 low 6/6). On the 67,429-token real prompt prefill is lower than llama.cpp Q4 (2,610.0 / 2,596.2 vs 3,180.0 tok/s), so long-QA wall is slightly slower (28.12 / 27.04 s vs 25.59 s) despite faster decode. 512K/1M untested. |
| **`Strata`** | `TBD (Pending Run)` — no Muse Glimmer 1.5 engine measurements in this repo (bring-up pending). Strata `serve/server.py` appears only as the source corpus for the 67,429-token real long-context prompt ([real prompts](../real-prompts.md)), not as a benchmarked engine. | `TBD (Pending Run)` — follow [strata-bringup.md](strata-bringup.md) and log outputs to `results/muse-glimmer-2026-12/strata/`. |

### 2.3 Build Tax vs Gain

| Engine | Build tax | Measured gain | One-line verdict |
|---|---|---|---|
| **`llama.cpp` b13510** | **Zero** — download official Windows CUDA 12.4 release zips; no compile/patch. | 53.40 tok/s Q4 baseline; 103.14/97.42 tok/s Q4-DFlash; 2/2 tool calling; 262K-tested Q4 long context; full vision/video. | **Best default, only zero-build path**; use Q4-32K or Q4-DFlash unless structured decode speed is the priority. |
| **`Basalt-RTX40`** | **High** — compile Ada fork `143e1d220` with MSVC 19.44.35216 + Ninja + CUDA 13.0.88 (`sm_89`, cuBLAS 13.0.2, 315/315 targets), Python venv, shared FFmpeg 9 DLLs for video; no official release with Muse at test time. | Decode **~2.7–2.85×** llama.cpp Q4 baseline (152.23 / 143.80 vs 53.40 tok/s) and **~1.4–1.5×** Q4-DFlash; structured fixture 546.66–547.09 tok/s; 262,144-configured sweep to 259,995 actual tokens filled-context decode 121.2–176.5 tok/s; real coding 2.88–2.90 s. Not uniformly faster: 67k long QA wall 28.12/27.04 s vs 25.59 s; tool calling 1/2 vs 2/2. | **Worth the build tax only for maximum decode/structured-output throughput or NVFP4 64K–260K context work**; keep llama.cpp for multi-tool/agent flows. |
| **`Strata`** | `TBD (Pending Bring-Up)` — playbook and patch convention ready; no build attempted or measured here. | `TBD (Pending Run)` — do not estimate or compare until the correctness gate passes. | **Pending bring-up; no verdict yet.** |

---

## 3. Cross-Engine Context Curve Comparison (4K -> 256K)

**Standardized pending rows** use `scripts/run_context_sweep.py`
(`--fill-ratio 0.92`, reserve 2048, calibrated target 90–95% of tier, 3-depth
multi-needle at 10% / 50% / 90%, filled-context decode, warm prefix + ~1K
append). **Existing historical rows below are not that standardized sweep**
and are labelled with their actual prompt tokens and legacy fill ratios so
allocated context is never confused with actual prompt tokens.

**Important reading notes for historical rows:**

- **Legacy ~69% fill (not 90–95% calibrated):** `22,719 / 32,768 = 69.3%`,
  `90,368 / 131,072 = 68.9%`, `180,415 / 262,144 = 68.8%`. Other historical
  rows have lower fill (`67,429 / 262,144 = 25.7%`; Basalt CUDA 13 sweep
  targeted ~100% of each test prompt size, not 90–95% fill of tier).
- **Short-prompt decode vs filled-context decode:** baseline 128-token decode
  cells (llama.cpp 53.40 / 41.02; Basalt 152.23 / 143.80) were run on short
  prompts, not filled context. The "Filled-Context Decode" column lists only
  decode measured after a long prompt when the source reports it; "N/A (not
  reported)" means the source did not report that probe.
- **Multi-needle:** historical long-context checks are **single-needle**
  (`48217`) or real-code QA, not the standardized 3-depth multi-needle
  scoring; those cells are `TBD (Calibrated Sweep Pending)` until
  `run_context_sweep.py` runs.

| Context Tier | Target Fill (90–95%) | Engine / Config | Actual Prompt Tokens | Cold Prefill (tok/s & TTFT) | Filled-Context Decode (tok/s) | Warm Prefix + 1K Append (TTFT) | VRAM Peak / Free | Effective Context (3-Depth 10%/50%/90% & Multi-Needle) |
|---|---|---|---|---|---|---|---|---|
| **16K** | legacy fixture, not 90–95% fill | `Basalt-RTX40` engine `basalt-bench pp16384` (CUDA 12.9 / CUDA 13) | 16,546 prompt tokens | 3,057.28 engine / 3,034.47 wall tok/s (12.9); 3,054.46 tok/s (13) | N/A (prefill fixture only; not measured) | N/A (not measured) | N/A (not reported per fixture) | TBD (Calibrated Sweep Pending); single-needle not run in engine fixture |
| **32K** | legacy ~69% fill | `llama.cpp` b13510 `UD-Q4_K_XL` (full-audit prefill cell 4) | 22,719 (~69.3% of 32,768) | 3,470.8 tok/s, 6.722 s | 50.05 tok/s (post-prefill cell; 51-token completion; not a 256-token filled probe) | N/A (not measured) | 18,064 / 6,075 MiB (suite peak/free) | single needle `48217` ✓ (22,719); 3-depth multi-needle TBD (Calibrated Sweep Pending) |
| **32K** | legacy ~69% fill | `llama.cpp` b13510 `UD-Q5_K_XL` (full-audit prefill cell 4) | 22,719 (~69.3% of 32,768) | 3,189.2 tok/s, 7.299 s | 38.99 tok/s (post-prefill cell; 38-token completion; not a 256-token filled probe) | N/A (not measured) | 23,248 / 891 MiB (suite peak/free) | single needle `48217` ✓ (22,719); 3-depth multi-needle TBD (Calibrated Sweep Pending) |
| **32K** | legacy small-prompt suite (~18% fill at 5,885) | `Basalt-RTX40` CUDA 12.9 + DFlash 2 (`basalt-rtx40.md`) | 564 / 1,633 / 5,885 actual prompts | 2,071.2 / 3,095.1 / 3,222.7 tok/s; TTFT 348.5 / 611.2 / 1,930.5 ms | N/A (not reported per prefill cell; suite 128-tok decode 152.23 was short-prompt) | N/A (not measured) | 19,143 / 4,996 MiB suite peak (32K load 18,923 / 5,216) | single needle `48217` 3/3 at these sizes; 3-depth multi-needle TBD (Calibrated Sweep Pending) |
| **64K** | existing sweep target 65,536 (~100% of tier, not 90–95% fill) | `Basalt-RTX40` CUDA 13 + DFlash 2 (`basalt-cuda13.md`) | 65,542 (configured cap 262,144) | 2,614.7 tok/s, prompt read 25.07 s | 176.5 tok/s (81 completion tokens incl. 70 reasoning; after 65,542-token prompt) | N/A (not measured) | 19,947 / 4,192 MiB | single needle `48217` ✓; 3-depth multi-needle TBD (Calibrated Sweep Pending) |
| **128K** | legacy ~69% fill | `llama.cpp` b13510 `UD-Q5_K_XL` CPUproj (`--no-mmproj-offload`, full-audit long context) | 90,368 (~68.9% of 131,072) | 2,821 tok/s, 33.4 s | N/A (not reported; separate real-QA row below) | N/A (not measured) | 21,946–21,966 / 2,173–2,193 MiB | single needle ✓ (90,368); CPU vision 4/4 22.36 s (19.63 s image prefill); 3-depth multi-needle TBD (Calibrated Sweep Pending) |
| **128K** | legacy real QA (67,429 tokens = 51.4% of 131,072) | `llama.cpp` b13510 `UD-Q5_K_XL` CPUproj (real-prompts long QA) | 67,429 | 2,941 tok/s; wall 31.99 s | 36.64 tok/s (after 67,429-token prompt; 325 completion tokens) | N/A (not measured) | 21,951 → 21,971 MiB used / ~2,168 MiB free (after request) | real codebase QA 5/5; 3-depth multi-needle TBD (Calibrated Sweep Pending) |
| **128K** | existing sweep target 131,072 (~100% of tier, not 90–95% fill) | `Basalt-RTX40` CUDA 13 + DFlash 2 (`basalt-cuda13.md`) | 131,048 (configured cap 262,144) | 2,197.9 tok/s, prompt read 59.63 s | 162.3 tok/s (79 completion tokens incl. 68 reasoning) | N/A (not measured) | 20,385 / 3,754 MiB | single needle `48217` ✓; 3-depth multi-needle TBD (Calibrated Sweep Pending) |
| **192K** | existing sweep target 196,608 (~100% of tier, not 90–95% fill) | `Basalt-RTX40` CUDA 13 + DFlash 2 (`basalt-cuda13.md`) | 196,611 (configured cap 262,144) | 1,883.4 tok/s, prompt read 104.39 s | 145.8 tok/s (79 completion tokens incl. 68 reasoning) | N/A (not measured) | 20,839 / 3,300 MiB | single needle `48217` ✓; 3-depth multi-needle TBD (Calibrated Sweep Pending) |
| **256K/262K** | legacy ~69% fill | `llama.cpp` b13510 `UD-Q4_K_XL` (`full-audit.md` long context) | 180,415 (~68.8% of 262,144) | 2,576 tok/s, 72.1 s | 53.56 tok/s (reported for this config; source does not label it a separate long filled probe) | N/A (not measured) | 19,830 / 4,309 MiB | single needle ✓ (180,415); vision 4/4 5.10 s; 3-depth multi-needle TBD (Calibrated Sweep Pending) |
| **256K/262K** | legacy real QA (67,429 tokens = 25.7% of 262,144) | `llama.cpp` b13510 `UD-Q4_K_XL` (real-prompts long QA) | 67,429 | 3,180 tok/s; wall 25.59 s | 46.29 tok/s (after 67,429-token prompt; 196 completion tokens) | N/A (not measured) | 19,775 → 19,793 MiB used / ~4,346 MiB free (after request) | real codebase QA 5/5; 3-depth multi-needle TBD (Calibrated Sweep Pending) |
| **256K/262K** | legacy real QA (67,429 tokens = 25.7% of 262,144) | `Basalt-RTX40` CUDA 12.9 + DFlash 2 (`basalt-rtx40.md`) | 67,429 | 2,610.0 tok/s; wall 28.12 s | 191.1 tok/s (after 67,429-token prompt; 196 completion tokens) | N/A (not measured) | 19,535 / 4,604 MiB (GPU after request) | real codebase QA 5/5; 3-depth multi-needle TBD (Calibrated Sweep Pending) |
| **256K/262K** | legacy real QA (67,429 tokens = 25.7% of 262,144) | `Basalt-RTX40` CUDA 13 + DFlash 2 (`basalt-cuda13.md`) | 67,429 | 2,596.2 tok/s; wall 27.04 s | 209.8 tok/s (after 67,429-token prompt; 196 completion tokens) | N/A (not measured) | 19,941 / 4,198 MiB (GPU after request) | real codebase QA 5/5; 3-depth multi-needle TBD (Calibrated Sweep Pending) |
| **256K/262K** | existing sweep target 260,000 (~99.2% of tier, not 90–95% fill) | `Basalt-RTX40` CUDA 13 + DFlash 2 (`basalt-cuda13.md`) | 259,995 (configured cap 262,144) | 1,657.0 tok/s, prompt read 156.91 s | 121.2 tok/s (77 completion tokens incl. 66 reasoning) | N/A (not measured) | 21,265 / 2,874 MiB | single needle `48217` ✓; 3-depth multi-needle TBD (Calibrated Sweep Pending) |

### Pending calibrated sweep rows (standardized `run_context_sweep.py`)

The following rows are placeholders for the standardized 90–95% fill sweep
(3-depth multi-needle at 10%/50%/90%, filled-context decode, warm prefix + ~1K
append). Note at default `--fill-ratio 0.92 --reserve-tokens 2048
--max-tokens 1024`, 4K and 16K tiers are clamped below the 90–95% band so
`prompt_tokens + max_tokens <= tier`; 32K–256K tiers land at 92%.

| Context Tier | Target Fill (90–95%) | Engine / Config | Actual Prompt Tokens | Cold Prefill (tok/s & TTFT) | Filled-Context Decode (tok/s) | Warm Prefix + 1K Append (TTFT) | VRAM Peak / Free | Effective Context (3-Depth 10%/50%/90% & Multi-Needle) |
|---|---|---|---|---|---|---|---|---|
| 4K | TBD (Calibrated Sweep Pending) | `llama.cpp` b13510 (`UD-Q4_K_XL` / `UD-Q5_K_XL`) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) |
| 4K | TBD (Calibrated Sweep Pending) | `Basalt-RTX40` (CUDA 13 + DFlash 2) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) |
| 4K | TBD (Calibrated Sweep Pending) | `Strata` (pending bring-up) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) |
| 16K | TBD (Calibrated Sweep Pending) | `llama.cpp` b13510 | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) |
| 16K | TBD (Calibrated Sweep Pending) | `Basalt-RTX40` (CUDA 13 + DFlash 2) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) |
| 16K | TBD (Calibrated Sweep Pending) | `Strata` (pending bring-up) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) |
| 32K | TBD (Calibrated Sweep Pending) | `llama.cpp` b13510 | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) |
| 32K | TBD (Calibrated Sweep Pending) | `Basalt-RTX40` (CUDA 13 + DFlash 2) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) |
| 32K | TBD (Calibrated Sweep Pending) | `Strata` (pending bring-up) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) |
| 64K | TBD (Calibrated Sweep Pending) | `llama.cpp` b13510 | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) |
| 64K | TBD (Calibrated Sweep Pending) | `Basalt-RTX40` (CUDA 13 + DFlash 2) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) |
| 64K | TBD (Calibrated Sweep Pending) | `Strata` (pending bring-up) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) |
| 128K | TBD (Calibrated Sweep Pending) | `llama.cpp` b13510 | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) |
| 128K | TBD (Calibrated Sweep Pending) | `Basalt-RTX40` (CUDA 13 + DFlash 2) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) |
| 128K | TBD (Calibrated Sweep Pending) | `Strata` (pending bring-up) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) |
| 192K | TBD (Calibrated Sweep Pending) | `llama.cpp` b13510 | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) |
| 192K | TBD (Calibrated Sweep Pending) | `Basalt-RTX40` (CUDA 13 + DFlash 2) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) |
| 192K | TBD (Calibrated Sweep Pending) | `Strata` (pending bring-up) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) |
| 256K/262K | TBD (Calibrated Sweep Pending) | `llama.cpp` b13510 | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) |
| 256K/262K | TBD (Calibrated Sweep Pending) | `Basalt-RTX40` (CUDA 13 + DFlash 2) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) |
| 256K/262K | TBD (Calibrated Sweep Pending) | `Strata` (pending bring-up) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) | TBD (Calibrated Sweep Pending) |

**Exact CLI commands to fill the pending rows** (full 7-point ladder,
`4K/16K/32K/64K/128K/192K/256K`; start the matching server first, one at a
time, and confirm ports in [strata-bringup.md](strata-bringup.md)):

```powershell
# llama.cpp (Q4 default; use the Q5 alias/model if testing Q5 instead)
python scripts/run_context_sweep.py --engine llamacpp `
  --base-url http://127.0.0.1:18097 --model muse-glimmer-1.5-30b-ud-q4_k_xl `
  --full-ladder --out-dir results/muse-glimmer-2026-12/llamacpp/context-sweep

# Basalt-RTX40 CUDA 13 (port 18098)
python scripts/run_context_sweep.py --engine basalt-cuda13 `
  --base-url http://127.0.0.1:18098 --model "Muse Glimmer 1.5 30B NVFP4" `
  --full-ladder --out-dir results/muse-glimmer-2026-12/basalt-cuda13/context-sweep

# Strata (port 18099 is the expected Strata port; confirm during bring-up)
python scripts/run_context_sweep.py --engine strata `
  --base-url http://127.0.0.1:18099 --model muse-glimmer `
  --full-ladder --out-dir results/muse-glimmer-2026-12/strata/context-sweep
```

---

## 4. RTX 4090 24 GB Sweet-Spot & VRAM Cliff Probe Matrix

These two questions are open for a 24 GB RTX 4090 **with display attached**
(desktop idle VRAM observed ~0.9–1.3 GiB across runs). Existing measured
reference cells are cited; unmeasured cells are `TBD (Pending Run)`.

### 4.1 Daily Coding Agent Sweet Spot (`coding-long`)

Question: how far can `UD-Q4_K_XL + DFlash-2 + GPU mmproj` go across 64K, 96K
and 128K context while staying safe in 24 GB VRAM?

| Config / context | Existing measured reference | Open probe cells | Status |
|---|---|---|---|
| `Q4-32K + DFlash-2` (GPU mmproj) | 128-token ×3 decode mean **103.14 tok/s** (probe peak 20,408 / 3,731 MiB); 256-token ×3 subset mean **97.42 tok/s** (peak 20,346 / 3,793 MiB, accepted 451/933 = 48.3%); real coding **6.27 s**, screenshot 4/4 **2.10 s**, tool 2/2, code 6/6, code2 8/8, reasoning low 6/6, vision 4/4 1.31 s. Q4-DFlash was not tested above 32K. | — | Measured at 32K |
| `Q4 + DFlash-2 + GPU mmproj` @ **64K** | `TBD (Pending Run)` | context fit, decode/prefill, filled-context VRAM peak/free, 3-depth needle | `TBD (Pending Run)` |
| `Q4 + DFlash-2 + GPU mmproj` @ **96K** | `TBD (Pending Run)` | context fit, decode/prefill, filled-context VRAM peak/free, 3-depth needle | `TBD (Pending Run)` |
| `Q4 + DFlash-2 + GPU mmproj` @ **128K** | `TBD (Pending Run)` | max safe context under 24 GB with display attached; VRAM cliff point | `TBD (Pending Run)` |
| `Q4` without DFlash @ 262,144 configured (reference only) | 180,415-token prefill at 2,576 tok/s (72.1 s, needle ✓), peak 19,830 / 4,309 MiB; 67,429-token real QA 5/5 25.59 s (decode 46.29 tok/s). | DFlash was not combined with this long-context config. | Measured without DFlash |

### 4.2 Q5 GPU-Only Cliff and KV Quantization Trade-Off

Question: `UD-Q5_K_XL` at 48K / 64K / 128K, comparing `--cache-type-k/v q8_0`
vs `q4_0` for VRAM headroom, prefill stability, and 3-depth needle accuracy.

| Context / config | KV type | mmproj | Existing measured reference | Prefill stability | VRAM headroom | 3-depth needle | Status |
|---|---|---|---|---|---|---|---|
| Q5 32K baseline | `q8_0` | GPU | Decode mean 41.02 tok/s; 22.38 s six-problem low 6/6; vision 4/4 3.01 s | 2,066.7 / 2,850.0 / 3,174.9 / 3,189.2 tok/s @ 564 / 1,633 / 5,885 / 22,719 tokens | 23,248 / 891 MiB peak/free | single needle ✓; multi-needle TBD (Pending Run) | Measured baseline |
| Q5 **48K** | `q8_0` | GPU | `TBD (Pending Run)` | `TBD (Pending Run)` | `TBD (Pending Run)` | `TBD (Pending Run)` | `TBD (Pending Run)` |
| Q5 **48K** | `q4_0` | GPU | `TBD (Pending Run)` | `TBD (Pending Run)` | `TBD (Pending Run)` | `TBD (Pending Run)` | `TBD (Pending Run)` |
| Q5 **64K** | `q8_0` | GPU | `TBD (Pending Run)` | `TBD (Pending Run)` | `TBD (Pending Run)` | `TBD (Pending Run)` | `TBD (Pending Run)` |
| Q5 **64K** | `q4_0` | GPU | `TBD (Pending Run)` | `TBD (Pending Run)` | `TBD (Pending Run)` | `TBD (Pending Run)` | `TBD (Pending Run)` |
| Q5 **128K** | `q8_0` | GPU | Loaded 23,526 MiB; 90,368-token prefill **collapsed to 249.9 tok/s (363.2 s)**; avoid. | **Prefill collapse** | Near ceiling (23,526 MiB loaded) | not run in collapsed state | Measured cliff (q8_0 GPU) |
| Q5 **128K** | `q8_0` | **CPU** (`--no-mmproj-offload`) | 90,368 tokens prefilled 2,821 tok/s (33.4 s, needle ✓); real 67,429-token QA 5/5 31.99 s / 2,941 tok/s prefill / decode 36.64 tok/s; CPU vision 4/4 22.36 s (19.63 s image prefill) | Stable with CPU mmproj | 21,946–21,966 / 2,173–2,193 MiB | single needle ✓; multi-needle TBD (Pending Run) | Measured workaround (not GPU-only) |
| Q5 **128K** | `q4_0` | GPU | `TBD (Pending Run)` | `TBD (Pending Run)` | `TBD (Pending Run)` | `TBD (Pending Run)` | `TBD (Pending Run)` |

**Validation note:** `q4_0` KV cache was never tested for Muse Q5 in this
repository; any q4_0 row requires the same correctness gate (including the
3-depth needle via `run_context_sweep.py`) before it can be recommended.

---

## 5. Fair Comparison & Correctness Gate Rules

A custom engine build (Ada Basalt port, future Strata port, or a new KV/context
config) counts as a valid comparison entry only after all of these rules pass.

### 5.1 Environment, provenance, and context rules

1. **One server at a time** on the GPU; stop other servers first, verify the
   target port is free, record idle VRAM (desktop ~0.9–1.3 GiB) and whether
   the display is on the RTX 4090.
2. **Pin provenance:** engine repo + commit hash, build flags/toolchain
   (compiler, CUDA/toolkit and cuBLAS versions), official vs self-built,
   model pack/GGUF sizes and SHA-256, Python/venv versions, exact launch
   command/launch JSON; record local-only edits (e.g. `release.yml`
   `CUDA_VERSION`).
3. **Never blur allocated context with actual prompt tokens:** record
   configured context cap, canonical tier (32K fallback / 64K / 128K / 256K,
   optional 512K), calibrated target, **actual prompt tokens**, KV type, and
   max output. For the standardized sweep use
   `scripts/run_context_sweep.py`: 90–95% fill target, reserve 2048 tokens so
   `prompt_tokens + max_tokens <= tier`, 3-depth multi-needle (10%/50%/90%),
   filled-context decode, warm prefix + ~1K append.
4. **Same context across arms:** comparisons must use the same canonical
   tier, KV type and sampling; label any difference (e.g. 32K vs 262K
   configured, q8_0 vs q4_0, GPU vs CPU mmproj) and do not call it a
   single-variable A/B.
5. **Readiness evidence:** wait for `/health` 200, `/v1/models`, loaded
   evidence (drafter lines / engine load log) and the VRAM threshold; keep
   server and engine logs alongside raw JSON/CSV/Markdown.

### 5.2 Measurement rules

6. **Cold throughput cells:** unique nonce, `cache_prompt:false`, explicit
   sampling (`temperature=1.0`, `top_p=0.95`, `top_k=64`, `seed=42` unless a
   cell specifies otherwise), fixed `max_tokens`, recorded `finish_reason`.
   Decode default 3 repetitions (128 tokens; 256-token follow-ups where
   documented). Leave reasoning headroom (`max_tokens >= 1024` default;
   `>= 8192` for `xhigh` six-problem; Q5 video needed 1024, 512 failed).
7. **Distinguish short-prompt vs filled-context decode:** baseline decode
   cells on short prompts cannot be reported as filled-context decode; use
   `run_context_sweep.py` filled-context decode (256 target tokens generated
   while the calibrated haystack is live in KV cache) and report both
   server-reported and client-measured tok/s.
8. **VRAM/RAM:** sample `nvidia-smi` and RAM around load, each cell and
   idle; report peak used / min free and whether desktop is included. Record
   FAIL rows verbatim with error text and last sampled memory.
9. **Noise rule:** differences below **5%** are noise; single samples are
   indicative; n=3 decode repetitions minimum for timing claims. Raw files
   go under `results/muse-glimmer-2026-12/` (new engine runs in the engine
   subdirectory); never modify existing result files or measured values.

### 5.3 Mandatory correctness gate checklist

- [ ] **Chat template / identity sanity:** no special-token or template
      leakage in `message.content`; source template handles
      `reasoning_content`; record observed reply verbatim (llama.cpp and
      Basalt both observed `"I am Muse Spark, developed by Meta."`; that is
      expected observed behavior, not a quality verdict).
- [ ] **Arithmetic reasoning probe:** `17 × 23 = 391`.
- [ ] **Strict JSON:** valid 3-object JSON array with exact keys `city`,
      `country`, `population_millions`, `timezone` for Tokyo, Lima, Cairo,
      validated client-side.
- [ ] **Code execution:** Python `is_prime` **6/6** (cases 1, 2, 17, 21, 97,
      100) and `merge_intervals` **8/8**.
- [ ] **Six-problem reasoning suite:** exact JSON
      `{"A":401,"B":4,"C":269,"D":385,"E":115,"F":89}` at `low` and `xhigh`
      (and optional `medium`/`high` sweep), reporting pass count and tokens.
- [ ] **Calibrated 3-depth multi-needle:** run
      `scripts/run_context_sweep.py` (or equivalent) at the configured
      context cap; all three depths (10% / 50% / 90%) must pass before the
      engine counts as validated at that context; record actual prompt tokens
      and calibration method (`/tokenize` or usage fallback).
- [ ] **Vision:** synthetic PNG QA 4/4 (`code 48217`, red circle, blue
      square, green triangle) and real screenshot QA 4/4; optional video 3 s
      MP4 code `73915` (shared FFmpeg 9 DLLs needed on Basalt).
- [ ] **Tool calling:** single-turn two-tool request (`get_weather` for Tokyo
      celsius + `read_file` for README.md); log actual calls/arguments and
      gaps (llama.cpp 2/2 vs Basalt 1/2).
- [ ] **Throughput/VRAM artifacts:** save structured JSON + Markdown under
      `results/muse-glimmer-2026-12/<engine>/` (or `.../context-sweep/`) and
      link them from the report; never overwrite existing files.

A custom engine with a failing gate may be reported as `FAIL` /
`experimental`, but must not be presented as a valid comparison entry.
