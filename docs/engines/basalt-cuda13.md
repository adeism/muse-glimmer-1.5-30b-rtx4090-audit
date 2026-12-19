# Basalt-RTX40 Muse Glimmer 1.5 30B — CUDA 13 build and 64K–260K context test (2026-12-19)

Follow-up to [basalt-rtx40.md](basalt-rtx40.md): rebuilt Basalt-RTX40 from
the same source commit with **CUDA 13** and ran the server suite plus the new
repository context standard (262,144 configured context; 64K–260K actual
prompt sweep). Every measured number below is from this machine on
2026-12-19; upstream claims are marked.

## Bring-Up Summary Box

- **Upstream Blocker:** No official Ada release with Muse Glimmer existed at test time; this is a self-built CUDA 13 rebuild of the same source `143e1d220` from `FahadAlAlawi/Basalt-RTX40` (the first test's local CUDA 12.9 build deviated from the fork's `release.yml` `CUDA_VERSION: "13.0.2"` toolchain).
- **Pinned Base Commit & Toolchain:** `143e1d22007b6f51ffa5b70cf42ecd37fa016f8a`; MSVC 19.44.35216, Ninja, Release, `sm_89`; portable CUDA 13 toolkit under `D:\cuda13\toolkit` (`cuda_nvcc 13.0.88`, `cuda_cudart 13.0.96`, `cuda_cccl 13.0.85`, `cuda_crt 13.0.88`, `cuda_nvtx 13.0.85`, `libnvvm 13.0.88`, `libcublas 13.0.2.14`). `nvcc.exe --version` reports `release 13.0, V13.0.88`; `basalt doctor` reports cuBLAS 13.0.2 (`D:\cuda13\toolkit\bin\x64\cublas64_13.dll`) and `no problems found`; engine log records `CUDA driver 13.4 / runtime 13.0`.
- **Key Build Flags / Windows Prerequisites:** Configured in a fresh `build-cuda13-local` with `-DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=OFF -DBASALT_MODELS=museglimmer -DBASALT_PYTHON_ENV=OFF -DBASALT_CUDA_RUNPATH=OFF -DCMAKE_CUDA_ARCHITECTURES=89 -DCMAKE_CUDA_COMPILER=.../nvcc.exe` (315/315 targets built). Runtime PATH: `D:\cuda13\toolkit\bin`, `bin\x64`, `nvvm\bin`, shared FFmpeg 9 bin, `bin`; Python server venv `D:\basalt-rtx40\venv\Scripts\python.exe` (Python 3.12.9, packages match `uv.lock`); shared FFmpeg 9 DLLs are required for video (`FFmpeg 9 (libavformat 63.22.100)`).
- **Conversion / Packing Step:** None in this rebuild; pack unchanged: `Muse-Glimmer-1.5-30B-NVFP4.basalt`, 19,307,681,408 bytes, SHA-256 `81e22de281e86879333edc91f5a0b1c9e0bbd98c58f9a6da013921260cab385e`.
- **Correctness Gate:** Passed with one known gap — needle retrieval at all four swept depths (actual prompts 65,542 / 131,048 / 196,611 / 259,995 tokens, `cache_n=0`, `stop`, 512 max_tokens), smoke/identity (`I am Muse Spark, developed by Meta.`), thinking `391`, strict JSON, `is_prime` 6/6, `merge_intervals` 8/8, six-problem reasoning `low` 6/6 and `xhigh` 6/6, vision 4/4 (1.97 s), video `73915` (1.74 s), real coding pass (2.9002 s), screenshot 4/4 (2.1826 s), 67,429-token long QA 5/5 (27.04 s). **Tool calling: 1/2** (only `get_weather`; unchanged gap).

## Summary

- **CUDA 13 build succeeded:** source `143e1d220` (upstream 0.10.0 + Ada PR
  #65), MSVC 19.44.35216, CUDA toolkit **13.0.88** (`nvcc 13.0.88`),
  `sm_89`, Release. `basalt doctor` reports **cuBLAS 13.0.2**
  (`D:\cuda13\toolkit\bin\x64\cublas64_13.dll`), no problems found; engine
  log says `CUDA driver 13.4 / runtime 13.0`; bench JSON records
  `cuda_toolkit: 13.0.88`. Old CUDA 12.9 binaries are kept in
  `D:\basalt-rtx40\bin-cuda12.9`.
- **CUDA 13 performance matches the CUDA 12.9 build within noise** on engine
  fixtures: spec16 conv/struct/prose **145.60 / 546.66 / 108.02 tok/s**
  (12.9: 146.01 / 547.09 / 107.98) and 16K prefill **3,054.46 tok/s** (12.9:
  3,057.28); spec0 **49.69 / 48.81 / 49.74** (12.9: 49.87 / 49.00 / 49.87).
  Server-suite 128-token decode mean **143.80 tok/s** (12.9: 152.23, one
  small-sample run, ~5.5% lower); real coding 2.9002 s vs 2.8834 s,
  screenshot 4/4 2.1826 s vs 2.1609 s, long 67,429-token QA 27.04 s vs
  28.12 s — all within measurement spread or unchanged.
- **Context sweep passed at every depth from 64K to 260K actual tokens** on
  the 262,144 configured context (`--kv int8 --spec 16 --vision dynamic`):

| Target prompt | Actual prompt tokens | Prefill tok/s | Decode tok/s | Completion (reasoning) | Wall | Needle `48217` | Peak GPU used / min free |
|---:|---:|---:|---:|---:|---:|---|---|
| 65,536 | 65,542 | 2,614.7 | 176.5 | 81 (70) | 25.58 s | ✓ | 19,947 / 4,192 MiB |
| 131,072 | 131,048 | 2,197.9 | 162.3 | 79 (68) | 60.21 s | ✓ | 20,385 / 3,754 MiB |
| 196,608 | 196,611 | 1,883.4 | 145.8 | 79 (68) | 105.05 s | ✓ | 20,839 / 3,300 MiB |
| 260,000 | 259,995 | 1,657.0 | 121.2 | 77 (66) | 157.66 s | ✓ | 21,265 / 2,874 MiB |

- **All 4 depths finished `stop` with `cache_n=0` (cold reads), 512
  max_tokens, `reasoning_effort=low`.** VRAM stayed below the 24 GB card at
  259,995 tokens: **21,265 MiB used / 2,874 MiB free** peak sampled; system
  RAM peak 44.84 GiB across the sweep. Prefill slowed from 2,614.7 to
  1,657.0 tok/s and decode from 176.5 to 121.2 tok/s as depth grew (~37% and
  ~31% by 260K).
- **Quality results:** smoke, identity (`I am Muse Spark, developed by
  Meta.`), thinking `391`, strict JSON, `is_prime` 6/6, `merge_intervals`
  8/8, vision 4/4 (1.97 s), video `73915` (1.74 s, FFmpeg 9), six-problem
  reasoning low **6/6** in this run and `xhigh` **6/6**, real coding pass,
  screenshot 4/4, 67,429-token codebase QA 5/5, and all four context needles.
  **Tool calling remains 1/2** (only `get_weather`; same known gap as the
  CUDA 12.9 test).

## Build provenance and CUDA 13 setup

- Source: `D:\basalt-rtx40\src\basalt-rtx40-main` at
  `143e1d22007b6f51ffa5b70cf42ecd37fa016f8a` (the local CUDA 12.9
  `release.yml` edit was reverted; `.github/workflows/release.yml` says
  `CUDA_VERSION: "13.0.2"` as in the fork).
- Portable CUDA 13 toolkit assembled from NVIDIA redistributable archives
  under `D:\cuda13\toolkit` (`cuda_nvcc 13.0.88`, `cuda_cudart 13.0.96`,
  `cuda_cccl 13.0.85`, `cuda_crt 13.0.88`, `cuda_nvtx 13.0.85`,
  `libnvvm 13.0.88`, `libcublas 13.0.2.14`). `nvcc.exe --version` reports
  `release 13.0, V13.0.88`.
- Configured with Ninja in a fresh `build-cuda13-local`, flags:
  `-DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=OFF -DBASALT_MODELS=museglimmer
  -DBASALT_PYTHON_ENV=OFF -DBASALT_CUDA_RUNPATH=OFF
  -DCMAKE_CUDA_ARCHITECTURES=89 -DCMAKE_CUDA_COMPILER=.../nvcc.exe`.
  315/315 targets built; binaries in `bin/` (`basalt.exe`,
  `basalt-bench.exe`, `basalt-device.exe`, `basalt-vision.exe`).
- Runtime PATH: `D:\cuda13\toolkit\bin`, `bin\x64` (cuBLAS 13),
  `nvvm\bin`, shared FFmpeg 9 bin, and `basalt.exe`'s bin.
  `basalt doctor --python D:\basalt-rtx40\venv\Scripts\python.exe
  --port 18098` printed `cuBLAS 13.0.2
  (D:\cuda13\toolkit\bin\x64\cublas64_13.dll)`, Python 3.12.9 with
  uv.lock packages, port free, `no problems found`.
- Pack unchanged: `Muse-Glimmer-1.5-30B-NVFP4.basalt`, 19,307,681,408 bytes,
  SHA-256 `81e22de281e86879333edc91f5a0b1c9e0bbd98c58f9a6da013921260cab385e`.

## Server configuration and context standard

Following the new context standard added to all three audit repos' `AGENTS.md`
(2026-12-19): configured **262,144** (canonical 256K tier) where the model fits;
`--kv int8 --vision dynamic --max-running 1 --spec 16 --host 127.0.0.1 --port
18098`; sampling for QA `temperature=0.0`, `top_p=0.95`, `top_k=64`,
`seed=42`, `max_tokens=512`, `reasoning_effort=low`; decode suite uses the
repository client defaults (`temperature=1.0`, 128 tokens × 3, 564/1,633/5,885
prefill prompts). Server loaded `16.3 GiB` weights in **4.4 s** (placed 4.2 s),
`nvidia-smi` after load **19,259 MiB used / 4,880 MiB free**; engine log:
`KV pool: 4.05 GiB ... 615103 positions`, `4967 MiB of VRAM free with
everything loaded`, `weights: 16.33 GiB ... context 262144 x 1 sessions, int8
KV`, video on with `FFmpeg 9 (libavformat 63.22.100)`.

The long-context sweep used `scripts/muse_context_sweep.py`: deterministic
needle documents (`make_prompt`) calibrated through `/apply-template` +
`/tokenize` to the requested actual prompt size, a unique nonce prefix per
request (cold `cache_n=0`), and a 1 s GPU/RAM sampler. All runs had
`configured_context=262144`, `kv_type=int8`, `max_output_tokens=512`, and are
recorded in `basalt-cuda13-context-64k-260k-20261219-233631.json/.csv`.

## Engine benchmark (`basalt-bench`, CUDA 13)

Command as in the first report, with `--max-context 262144`:

| Test | CUDA 12.9 build (32K config) | CUDA 13.0 build (262K config) |
|---|---:|---:|
| `tg conv` (`--spec 16`) | 146.01 tok/s | **145.60 tok/s** |
| `tg struct` (`--spec 16`) | 547.09 tok/s (98.75% accept) | **546.66 tok/s** (98.73% accept) |
| `tg prose` (`--spec 16`) | 107.98 tok/s | **108.02 tok/s** |
| `pp16384` engine prefill | 3,057.28 tok/s | **3,054.46 tok/s** |
| `tg conv / struct / prose` (`--spec 0`) | 49.87 / 49.00 / 49.87 | **49.69 / 48.81 / 49.74** |
| `pp16384` engine prefill (`--spec 0`) | 3,062.37 tok/s | **3,061.81 tok/s** |

Engine load: 16.3 GiB in 5 s (spec16 ready 6 s), 14.6 GiB in 4 s (spec0 ready
5 s). All spec16-vs-spec0 deltas are below the 5% noise rule.

## Server suite and real prompts (CUDA 13, 262,144 configured context)

Raw: `basalt-cuda13-muse-suite-20261219-233452.*`,
`basalt-cuda13-real-short-low-20261219-233535.*`,
`basalt-cuda13-real-long-262k-20261219-233546.*`, plus engine/server logs.

| Test | CUDA 13 result | Key figures |
|---|---|---|
| Smoke / identity | OK | `MUSE_GLIMMER_OK` 0.64 s; `I am Muse Spark, developed by Meta.` 0.60 s |
| Decode 128 tok × 3 | OK | **139.8 / 148.7 / 142.9 tok/s, mean 143.80** (SD 4.52); 128 completion tokens each |
| Prefill + needle (564 / 1,633 / 5,885) | OK | **2,073.5 / 3,091.0 / 3,225.5 tok/s**; needle 3/3 |
| Six-problem reasoning `low` / `xhigh` | **6/6 / 6/6** | low 929 completion tokens, 3.95 s; xhigh 3,126 tokens, 12.70 s |
| Thinking 17×23 `xhigh` | OK | `391`, 260 tokens, 1.71 s |
| Strict JSON / code / code2 | OK | valid array; `is_prime` 6/6; `merge_intervals` 8/8 |
| Vision synthetic PNG | OK | **4/4**, 1.97 s (229 completion tokens) |
| Video 3 s MP4 (`73915`) | OK | **`73915`**, 1.74 s, 120 completion tokens, FFmpeg 9 |
| Tool calling (two tools) | **FAIL** | **1/2**, only `get_weather`; unchanged gap |
| Real coding (`low`) | pass | **2.9002 s**, 400 prompt / 662 completion tokens |
| Real screenshot QA (`low`) | **4/4** | **2.1826 s**, 1,856 prompt / 175 completion tokens |
| Real long codebase QA (67,429 tokens) | **5/5** | **27.04 s**, prefill 2,596.2 tok/s, decode 209.8 tok/s |

Memory during suite: sampled peak **19,483 MiB used / 4,656 MiB free**; system
RAM peak 46.0 GiB used (total-minus-available). After the 67,429-token real
long request: 19,941 MiB used / 4,198 MiB free. The single 128-token decode
mean is 5.5% below the one CUDA 12.9 suite (152.23) — a three-sample
cross-run delta just over the 5% noise threshold; engine fixtures and all
other cells are within noise, so this is recorded as observed, not a proven
CUDA 13 regression.

## Context sweep details (actual tokens, 262,144 cap)

Raw: `basalt-cuda13-context-64k-260k-20261219-233631.json/.csv/-samples.csv`
and `basalt-cuda13-engine.txt` (server lines show `pp=259995/0c 156.9s
1657t/s ... end=stop`). Each row used `max_tokens=512`, effort `low`, and
returned only the 5-digit needle code `48217` (`stop`).

- 65,542 tokens: prompt read 25,066.9 ms; prefill 2,614.7 tok/s; decode 176.5
  tok/s; completion 81 tokens (70 reasoning); wall 25.58 s; GPU peak 19,947 MiB
  / min free 4,192 MiB; RAM peak 44.41 GiB.
- 131,048 tokens: prompt read 59,625.3 ms; prefill 2,197.9 tok/s; decode 162.3
  tok/s; completion 79 (68); wall 60.21 s; GPU peak 20,385 / 3,754 MiB; RAM
  44.84 GiB.
- 196,611 tokens: prompt read 104,391.3 ms; prefill 1,883.4 tok/s; decode
  145.8 tok/s; completion 79 (68); wall 105.05 s; GPU peak 20,839 / 3,300 MiB;
  RAM 42.37 GiB.
- 259,995 tokens: prompt read 156,905.1 ms; prefill 1,657.0 tok/s; decode
  121.2 tok/s; completion 77 (66); wall 157.66 s; GPU peak 21,265 / 2,874 MiB;
  RAM 41.93 GiB.
- A 4,193-token preflight with the same client also passed (2,532.0 tok/s
  prefill, 250.0 tok/s decode, needle ✓) before the four sweep rows.

Interpretation: the 262,144 token cap was sufficient for a 259,995-token
prompt plus 77 completion tokens (260,072 total); all four actual depths are
approximately the canonical 64K / 128K / 192K / 256K tiers (the last within
2,149 tokens of 262,144). Prefill throughput declines with depth (2,614.7 →
1,657.0 tok/s) as attention over the 13 global layers grows; decode declines
from 176.5 to 121.2 tok/s over the same span. No OOM, cache reuse, or
needle failure occurred. 512K (`524,288`) was not tested in this pass.

## Limitations

- Build uses portable redistributable components for CUDA 13.0.88 (cuBLAS
  13.0.2) extracted outside the official installer; the fork still has no
  official Ada release with Muse Glimmer. Source code is unchanged from
  `143e1d220`.
- Context sweep prompts are synthetic deterministic filler with one needle
  and `reasoning_effort=low`; they verify long-context capacity/retrieval and
  throughput, not long-document reasoning quality. Each depth was run once;
  the 259,995-token point is just below the 262,144 cap, not a full 262,144
  prompt. 512K/1M contexts were not tested; the engine reports a 615,103
  position KV pool ceiling at this memory plan.
- CUDA 13 vs CUDA 12.9 comparisons are separate runs/days with different
  configured context caps (32K legacy vs 262K current) and a small decode
  sample; only the engine fixture deltas are cleanly under noise.
- The tool-calling gap (1/2 parallel calls, only `get_weather`) persists;
  vision/video remain single synthetic assets; no concurrency was tested.
- Machine state: display on the RTX 4090, 4×32 GB DDR5 at 4000 MT/s, desktop
  idle VRAM fluctuated between ~909 and ~1,246 MiB across the two Basalt test
  runs; all figures are total board VRAM from `nvidia-smi`.

## Artifacts

- `results/muse-glimmer-2026-12/basalt-cuda13-bench-{spec16,spec0}-*.json`
  (+ `-engine.txt`, spec16 `-draft.txt`)
- `basalt-cuda13-muse-suite-20261219-233452.json/.csv/-samples.csv`
  (+ `basalt-cuda13-muse-server.txt`, `basalt-cuda13-engine.txt`)
- `basalt-cuda13-real-short-low-20261219-233535.json/.csv`
- `basalt-cuda13-real-long-262k-20261219-233546.json/.csv`
- `basalt-cuda13-context-64k-260k-20261219-233631.json/.csv/-samples.csv`
- `scripts/muse_context_sweep.py` — calibrated long-context needle sweep
  client (`/apply-template` + `/tokenize`, 1 s GPU/RAM sampler, JSON/CSV
  output; first used for this run).
- Local gitignored logs/config: `logs/basalt-cuda13-bench-{spec16,spec0}/`,
  `logs/basalt-cuda13-muse-262k/` (launch JSON with context tier, server log),
  `logs/basalt-cuda13-context-smoke.json`.
- External: portable toolkit `D:\cuda13\toolkit`; old CUDA 12.9 binaries
  `D:\basalt-rtx40\bin-cuda12.9`; shared FFmpeg in
  `D:\basalt-rtx40\ffmpeg-shared\...`; pack path unchanged.
- End state: CUDA 13 Basalt test server stopped (port 18098 clear, desktop
  VRAM ~1,244 MiB); llama.cpp Q4-32K server restored on
  `http://127.0.0.1:18097/v1` (alias `muse-glimmer-1.5-30b-ud-q4_k_xl`, PID
  **57160**, 18,187 MiB used / 5,952 MiB free).
