# Basalt-RTX40 Muse Glimmer 1.5 30B — RTX 4090 test report (2026-12-19)

**CUDA 13 rebuild and 64K–260K context sweep:** see
[basalt-cuda13.md](basalt-cuda13.md) (CUDA 13.0.88
build, 262,144 configured context, all four depths passed). This page records
the first (CUDA 12.9) build and 32K/262K test.

Test of **Basalt-RTX40** (the Ada `sm_89` fork of Basalt) with **Muse Glimmer 1.5
30B NVFP4** on the audit RTX 4090 24 GB. Every measured number below was
produced on this machine on 2026-12-19; upstream claims are marked as such.
Baseline llama.cpp Q4/Q5 numbers are in
[full audit](../full-audit.md).

## Bring-Up Summary Box

- **Upstream Blocker:** Upstream `jesdga95/basalt` v0.10.0 includes Muse Glimmer 1.5 but is Blackwell-only (`sm_120`/`sm_121`). `FahadAlAlawi/Basalt-RTX40` PR #65 merged at `143e1d22007b6f51ffa5b70cf42ecd37fa016f8a` adds the Ada port, but no official fork release with Muse Glimmer existed at test time (latest fork release/tag was v0.3.14, upstream 0.9.0).
- **Pinned Base Commit & Toolchain:** Source `143e1d22007b6f51ffa5b70cf42ecd37fa016f8a`; self-built Release `sm_89` with MSVC 19.44.35216, Ninja and CUDA toolkit 12.9.86 (`nvcc` 12.9; `basalt doctor` reports cuBLAS 12.9.1). Local `.github/workflows/release.yml` `CUDA_VERSION` was edited 13.0.2→12.9 for this build check only (no C++/CUDA source edited; bench JSON records `143e1d2200-dirty`). See [basalt-cuda13.md](basalt-cuda13.md) for the CUDA 13.0.88 rebuild of the same source with the original `CUDA_VERSION: "13.0.2"`.
- **Key Build Flags / Windows Prerequisites:** Release `sm_89` build, Ninja, MSVC 19.44.35216, CUDA 12.9.86; Python server venv `D:\basalt-rtx40\venv\Scripts\python.exe` (Python 3.12.9; packages match `uv.lock`, confirmed by `basalt doctor`); shared FFmpeg 9 DLLs must be on PATH for video (the installed static `C:\ffmpeg\bin\ffmpeg.exe` has no DLLs; without them the server logs `video off`). Exact CUDA 13 CMake configure flags are recorded in [basalt-cuda13.md](basalt-cuda13.md).
- **Conversion / Packing Step:** No conversion was performed here. Pack `Muse-Glimmer-1.5-30B-NVFP4.basalt` (19,307,681,408 bytes, SHA-256 `81e22de281e86879333edc91f5a0b1c9e0bbd98c58f9a6da013921260cab385e`) is byte-identical to upstream `jesdga/Muse-Glimmer-1.5-Basalt` (the fork pack used here has the exact same size and SHA-256).
- **Correctness Gate:** Passed with two observed gaps — identity, strict JSON, `is_prime` 6/6, `merge_intervals` 8/8, vision 4/4 (2.01 s), video `73915` (2.18 s, shared FFmpeg 9 DLLs), real coding pass (2.88 s), screenshot 4/4 (2.16 s), 67,429-token long QA 5/5 (28.12 s at 262,144 configured context), six-problem reasoning `xhigh` 6/6 and targeted `low`/`medium`/`high` 6/6. **Gaps:** tool calling 1/2 (only `get_weather`; 4/4 targeted probes same); one nonce-prefixed `low` six-problem sample 4/6 (targeted `low` 6/6 twice).

## Verdict

- **Muse Glimmer 1.5 30B runs on Basalt-RTX40 on the RTX 4090** at 32,768 and
  262,144 context with `--kv int8` and vision on GPU: **16.33 GiB** of weights
  including the 1.74 GiB DFlash 2 drafter, loaded in **4.1–5.0 s**, leaving
  **~5.2 GiB VRAM free** at 32K (`nvidia-smi` 18,923 MiB used / 5,216 MiB free).
- **Decode with DFlash 2 is ~2.85× llama.cpp Q4 baseline** on the 128-token
  probe: mean **152.23 tok/s** (149.9 / 145.2 / 161.6) vs 53.40 tok/s for
  llama.cpp `UD-Q4_K_XL`, and ~1.48× the 103.14 tok/s Q4-DFlash probe. Engine
  fixtures: conv **146.0**, struct **547.1** (98.75% draft acceptance), prose
  **108.0 tok/s** with `--spec 16`; **~49–50 tok/s** with `--spec 0`.
  This is a cross-engine comparison between different quant formats
  (Meta NVFP4 pack vs GGUF `UD-Q4_K_XL`), not a controlled A/B.
- **Most capabilities passed:** identity, strict JSON, `is_prime` 6/6,
  `merge_intervals` 8/8, synthetic vision 4/4 (2.01 s), synthetic video `73915`
  (2.18 s, after adding shared FFmpeg DLLs), real coding task pass (2.88 s),
  real screenshot QA 4/4 (2.16 s), 67,429-token real codebase QA 5/5 (28.12 s at
  262,144 context), six-problem reasoning at `xhigh` 6/6 and at targeted
  `low`/`medium`/`high` 6/6.
- **Two observed gaps:** the Basalt server returned only **1 of 2 requested
  parallel tool calls** (`get_weather`; `read_file` missing) in the suite and
  in 4/4 targeted probes; and one nonce-prefixed `low` reasoning sample scored
  **4/6** (wrong D and F), while targeted reruns at `low` scored 6/6 twice and
  `medium`/`high` scored 6/6. Details and caveats below.
- **Upstream status:** `jesdga95/basalt` **0.10.0** contains Muse Glimmer 1.5
  support but is Blackwell-only (`sm_120`/`sm_121`). The RTX 4090 test used
  `FahadAlAlawi/Basalt-RTX40` source commit **`143e1d220`** (merged PR #65,
  upstream 0.10.0 + Ada port), self-built because no fork release with Muse
  Glimmer existed at test time. The pack is byte-identical to the upstream
  pack (same SHA-256).

## Reference check: upstream `jesdga95/basalt`

Checked 2026-12-19 against <https://github.com/jesdga95/basalt>:

- Upstream README lists **Muse Glimmer 1.5** among supported models and states
  the engine runs on NVIDIA **Blackwell** (`sm_120`; `sm_121` Arm64). An RTX
  4090 (`sm_89`) is not an upstream target; the Ada fork is required.
- Upstream tag **`v0.10.0`** exists (`a4cfc94f79…` peeled commit); upstream
  `main` was at `0eabb87632…` when checked. Upstream docs:
  [docs/models/museglimmer.md](https://github.com/jesdga95/basalt/blob/main/docs/models/museglimmer.md)
  and
  [docs/precision/museglimmer.md](https://github.com/jesdga95/basalt/blob/main/docs/precision/museglimmer.md),
  plus model-file page `docs/model-file/museglimmer.md`.
- Upstream pack: `jesdga/Muse-Glimmer-1.5-Basalt`
  (`Muse-Glimmer-1.5-30B-NVFP4.basalt`, **19,307,681,408 bytes**, SHA-256
  `81e22de281e86879333edc91f5a0b1c9e0bbd98c58f9a6da013921260cab385e`). The
  fork pack `FahadAlAlawi/Muse-Glimmer-1.5-Basalt-RTX40` used here has the
  **exact same size and SHA-256**.
- Upstream quality claims (not re-run in this audit): mean KLD **0.0493**,
  top-1 **93.09%** vs BF16 over quality suite v2 (417 conversations, 322,164
  assistant tokens, `--kv int8`); decode A16 teacher-forced mean KLD 0.00007
  (top-1 99.6%) on eight chat prompts; prompt path W4A4.
- Upstream speed reference on one **RTX 5090** at 400 W (`--kv int8`): spec 0
  **91 / 89 / 90 tok/s** (conv / struct / prose), DFlash 2 (`--spec 16`)
  **292 / 999 / 199 tok/s**; 16K prompt read **10,268 tok/s**, 128K **5,295
  tok/s**. Our RTX 4090 numbers below are lower (~50–60% of those in
  aggregate) as expected from the different GPU; not an A/B.
- Fork status: `FahadAlAlawi/Basalt-RTX40` PR #65 ("Sync upstream 0.10.0 +
  follow-up fixes (Muse Glimmer 1.5) with Ada port") was merged to `main` at
  `143e1d22007b6f51ffa5b70cf42ecd37fa016f8a` on 2026-12-19 15:51 UTC; the
  latest fork release/tag was still **v0.3.14** (upstream 0.9.0) during this
  test, so no official Ada binary with Muse Glimmer existed. The fork build
  reports `Basalt-RTX40-v0.3.14` because `version-rtx40.txt` was not bumped;
  bench JSON records commit `143e1d2200-dirty` (dirty only because local
  `release.yml` `CUDA_VERSION` was changed from `13.0.2` to `12.9` for the
  build check; no C++/CUDA source was edited).

## Environment and build provenance

- Machine: RTX 4090 24 GB, driver 616.92, display on the 4090, 128 GB DDR5 at
  4000 MT/s, i9-13900K, Windows 11; desktop idle VRAM **909 MiB**. Basalt
  logged CUDA driver 13.4 / runtime 12.9, power limit 450 W.
- Build: source clone `D:\basalt-rtx40\src\basalt-rtx40-main` at
  `143e1d22007b6f51ffa5b70cf42ecd37fa016f8a`; self-built Release `sm_89` with
  MSVC 19.44.35216 and **CUDA toolkit 12.9.86** (`nvcc` 12.9), Ninja.
  `basalt doctor` reported cuBLAS **12.9.1**
  (`C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.9\bin\cublas64_12.dll`).
  This deviates from the fork's release toolchain (CUDA 13.0.2) and is noted
  as a caveat; the binaries are in `D:\basalt-rtx40\src\basalt-rtx40-main\bin`
  (`basalt.exe`, `basalt-bench.exe`, `basalt-device.exe`, `basalt-vision.exe`).
- Pack: `D:\basalt-rtx40\models\muse-glimmer-1.5\Muse-Glimmer-1.5-30B-NVFP4.basalt`,
  19,307,681,408 bytes, SHA-256
  `81e22de281e86879333edc91f5a0b1c9e0bbd98c58f9a6da013921260cab385e` (verified).
- Python server environment: existing `D:\basalt-rtx40\venv\Scripts\python.exe`
  (Python 3.12.9; packages match `uv.lock`, confirmed by `basalt doctor`).
- Runtime PATH used: FFmpeg shared bin (video restart only), CUDA 13 DLL
  folder from Strata q4_lite, torch lib, the `basalt.exe` folder, plus the
  existing system PATH (which holds the CUDA 12.9 toolkit). `basalt doctor`
  reported cuBLAS **12.9.1**
  (`C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.9\bin\cublas64_12.dll`):
  the local CUDA 12.9 build loads the matching 12.9 cuBLAS/runtime, not the
  CUDA 13 runtime used by official releases.
- Server flags (32K run): `basalt serve PACK --python <venv> --port 18098
  --host 127.0.0.1 --max-context 32768 --kv int8 --vision dynamic
  --max-running 1 --spec 16`. The 262K run used the same flags with
  `--max-context 262144`. All tests were on port **18098** with only one
  server active; the llama.cpp Q4 baseline on 18097 was stopped first.

## Basalt engine benchmark (`basalt-bench`)

`basalt-bench --model PACK --fixtures data\bench\museglimmer -t conv,struct,prose
-p 16384 -r 1 --seed 1 --kv int8 --max-context 32768 --max-running 1 --logs <dir>`
was run twice, with `--spec 16` (DFlash 2) and `--spec 0` (plain decode):
raw JSON `basalt-muse-nvfp4-bench-spec16-20261219-225830.json` and
`...-spec0-20261219-225935.json`, engine logs alongside.

| Fixture | `--spec 0` tok/s | `--spec 16` tok/s | Drafts accepted (spec16) | Mean draft len | Tokens/pass |
|---|---:|---:|---:|---:|---:|
| `conv` (conversation) | 49.87 | **146.01** | 876 / 4,256 = 20.58% | 14.83 | 4.06 |
| `struct` (structured) | 49.00 | **547.09** | 5,771 / 5,844 = 98.75% | 14.87 | 15.72 |
| `prose` | 49.87 | **107.98** | 611 / 4,582 = 13.33% | 14.83 | 2.98 |
| `pp16384` prefill (16,546 prompt tokens) | 3,062.37 engine / 3,038.71 wall | 3,057.28 engine / 3,034.47 wall | — | — | — |

- `--spec 16` weights **16.33 GiB** including 1.74 GiB DFlash 2 drafter; engine
  ready in **7 s** (weights 4 s). `--spec 0` weights **14.59 GiB**; engine
  ready in **5 s**. Engine log: **5,001 MiB free** with everything loaded at
  32K (`spec 16`), `KV pool: 4.28 GiB`, 650,318 positions at
  `6.9 KiB/position`.
- Draft acceptance follows the upstream pattern: low in prose/conversation,
  near-total in structured output (98.75% here vs 97% upstream on RTX 5090).

## Server benchmark suite (32K, `--kv int8`, `--spec 16`)

Client: `scripts/bench_muse_glimmer.py` (same client used for the llama.cpp
baseline) against `http://127.0.0.1:18098`, model reported as
`Muse Glimmer 1.5 30B NVFP4`. Sampling: `temperature=1.0`, `top_p=0.95`,
`top_k=64`, `seed=42`, `cache_prompt=false` with nonces for decode/prefill;
`reasoning_effort=low` default. Raw:
`basalt-muse-nvfp4-suite-20261219-230309.json/.csv/-samples.csv`, server and
engine logs copied alongside.

| Test | Result | Key figures |
|---|---|---|
| Smoke | OK | `MUSE_GLIMMER_OK`, 33 tokens, 0.71 s |
| Identity | OK | `"I am Muse Spark, developed by Meta."` (observed reply), 97 tokens, 0.60 s |
| Decode 128 tok × 3 | OK | **149.9 / 145.2 / 161.6 tok/s, mean 152.23**; 128 completion tokens each (64 reasoning tokens), TTFT 214.0 / 233.5 / 230.5 ms |
| Prefill + needle 512/2048/8192 targets | OK | actual prompts 564 / 1,633 / 5,885 tokens: **2,071.2 / 3,095.1 / 3,222.7 tok/s**; needle `48217` retrieved 3/3; TTFT 348.5 / 611.2 / 1,930.5 ms |
| Six-problem reasoning `low` (suite prompt with nonce) | 4/6 | 782 completion tokens (737 reasoning), 3.53 s; answer `D=55, F=55` wrong (A/B/C/E right) |
| Six-problem reasoning `xhigh` (suite prompt with nonce) | **6/6** | 3,138 completion tokens (3,093 reasoning), 13.27 s |
| Thinking probe 17×23 `xhigh` | OK | `391`, 260 completion tokens (250 reasoning), 1.70 s |
| Strict JSON array | OK | valid 3-object array, 224 completion tokens, 1.04 s |
| Code `is_prime` searched/executed | OK | **6/6**, 168 completion tokens, 0.73 s, 296.7 tok/s |
| Code `merge_intervals` searched/executed | OK | **8/8**, 273 completion tokens, 1.23 s, 256.8 tok/s |
| Vision synthetic PNG (`48217` + shapes) | OK | **4/4**, 229 completion tokens, **2.01 s**, TTFT 917.3 ms, 933 prompt tokens |
| Tool calling (two tools, one turn) | **FAIL** | **1/2**: only `get_weather{city:"Tokyo",unit:"celsius"}`; `read_file` absent; `finish_reason=tool_calls`, 91 completion tokens, 0.56 s |
| Video (3 s MP4, code `73915`) | OK | **`73915`**, 120 completion tokens (109 reasoning), **2.18 s**, 512 max tokens, media 703 ms; requires FFmpeg DLLs (see below) |

Memory during the suite: 32K server loaded `16.33 GiB` weights (DFlash 2
included) in **4.3 s**; `nvidia-smi` after load **18,923 MiB used / 5,216 MiB
free**. Suite sampler peak **19,143 MiB used / 4,996 MiB free**; system RAM
peak 42.3 GiB used (total-minus-available; Windows). Server log line:
`4995 MiB of VRAM free with everything loaded`; `KV pool: 4.05 GiB`,
615,103 positions (engine-log figure at this start).

### Reasoning and tool retests

Both retests were separate non-streaming requests at temperature 1.0,
`top_p=0.95`, `top_k=64`, seed 42 on the same server:
raw JSONL `basalt-retests-reasoning-20261219.jsonl`,
`basalt-retests-tool-20261219.jsonl`.

- Reasoning on the bare six-problem prompt (no nonce prefix): `low` **6/6**
  twice (864 completion tokens each, 4.95 s / 4.91 s; 218.3 / 209.6 tok/s),
  `medium` **6/6** (1,564 tokens, 8.55 s), `high` **6/6** (3,118 tokens,
  15.08 s). This labels the 4/6 suite result as prompt/sample-sensitive at
  `low`, not a consistent failure; `xhigh` also passed 6/6 in the suite.
- Tool retest: two prompt variants × `low`/`medium` (4 probes) all returned
  exactly one tool call (`get_weather`, valid arguments) with content saying
  both tools were being called; no `read_file` call was returned. Single tool
  calls work; parallel/multiple calls were not observed in Basalt through
  this Muse template path (llama.cpp b13510 returned 2/2 in the earlier
  audit). The server `/props` claims `supports_parallel_tool_calls: true`.

## Real prompts

Raw: `basalt-real-short-low-20261219-230430.json/.csv`,
`basalt-real-long-262k-20261219-231028.json/.csv`, plus server/engine logs.

| Test | Result | Wall | Details |
|---|---|---:|---|
| Real coding task (JSONL log analyzer, executed) `low` | **pass** | **2.88 s** | 400 prompt tokens, 662 completion tokens (203 reasoning), prefill 1,047.4 tok/s, decode 269.9 tok/s |
| Real screenshot QA (`assets/screenshot-round2.png`) `low` | **4/4** | **2.16 s** | 1,856 prompt tokens incl. image (media 500 ms), 175 completion tokens, decode 228.7 tok/s |
| Long codebase QA 67,429 tokens, 262,144 ctx `low` | **5/5** | **28.12 s** | prefill 2,610.0 tok/s (25,834.5 ms), decode 191.1 tok/s (196 completion tokens, 138 reasoning), TTFT 25.9 s; GPU after request **19,535 MiB used / 4,604 MiB free** |

- 262K config `--max-context 262144 --kv int8 --spec 16` loaded the same
  16.33 GiB in 4.3 s, `4995 MiB free with everything loaded`, elastic KV pool
  4.05 GiB / 615,103 positions; `nvidia-smi` after load 18,923 / 5,216 MiB.
- Compared with llama.cpp Q4 262K on the same 280,000-character
  `D:\Strata0213\src\strata\serve\server.py` prompt: llama.cpp 25.59 s wall
  (3,180.2 tok/s prefill, 46.29 tok/s decode), Basalt 28.12 s wall
  (2,610.0 tok/s prefill, 191.1 tok/s decode). Basalt was faster at decode
  but slower at prefill for this prompt; both got 5/5.

## Video input setup needed on this machine

- Without shared FFmpeg DLLs the server logs `video off, no FFmpeg libraries
  found (tried avformat-63.dll, avformat-62.dll, avformat-61.dll,
  avformat-60.dll)`, `/props` shows `video: False`, and video requests are
  refused. The installed `C:\ffmpeg\bin\ffmpeg.exe` is a static build with no
  DLLs.
- Added a shared FFmpeg build for the test: downloaded
  `ffmpeg-master-latest-win64-gpl-shared.zip` (BtbN, 92,574,232 bytes) to
  `D:\basalt-rtx40\ffmpeg-shared\ffmpeg-master-latest-win64-gpl-shared\bin`
  and put that folder on PATH; server then logged
  `video on, FFmpeg 9 (libavformat 63.22.100)`. With that, video test passed
  (`73915`, 2.18 s). This is an external runtime dependency, not committed to
  the repo; keep the DLL folder on PATH when video is wanted.

## Comparison with llama.cpp baseline (indicative, not controlled A/B)

Quantization differs: Basalt loads Meta's native **NVFP4** release bytes
(17.98 GiB pack, 16.33 GiB GPU weights incl. drafter); llama.cpp loads
Unsloth's GGUF `UD-Q4_K_XL` (14.61 GiB) + mmproj + optional DFlash GGUF.

| Metric | llama.cpp Q4-32K | llama.cpp Q4-DFlash | Basalt NVFP4-32K (DFlash 2) |
|---|---:|---:|---:|
| Decode 128-token ×3 mean | 53.40 tok/s | 103.14 tok/s | **152.23 tok/s** |
| Decode 256-token ×3 mean | 53.50 tok/s | 97.42 tok/s | not re-run in this suite (engine fixtures above) |
| Prefill real 67,429-token prompt | 3,180.2 tok/s (262K ctx) | not tested at 67K | **2,610.0 tok/s** (262K ctx) |
| Long QA 67,429 tokens wall | 25.59 s, 5/5 | — | **28.12 s, 5/5** |
| Real coding task wall | 12.72 s (low) | 6.27 s | **2.88 s** |
| Real screenshot QA | 3.96 s (low) | 2.10 s | **2.16 s** |
| Tools (two tools) | 2/2 | 2/2 (earlier subset) | **1/2** |
| VRAM free after load (32K) | 6,075 MiB | 3,793 MiB | 5,216 MiB (`nvidia-smi`); suite min 4,996 MiB |
| VRAM after 67k long request (262K) | 4,346 MiB free | — | 4,604 MiB free |

The decode and real-prompt gaps are large enough (>5% noise rule) but remain
**cross-engine/cross-quant** comparisons; there was no controlled A/B on the
same weights because the .basalt pack and GGUF are different containers.

## Limitations and caveats

- **Self-built CUDA 12.9 binary, not the official CUDA 13.0.2 release**; only
  `release.yml`'s local `CUDA_VERSION` string was edited to pass configure.
  Results apply to this build (`143e1d2200-dirty` source commit); a future
  official v0.3.15+ Ada build may differ slightly in performance.
- Upstream Basalt 0.10.0 is **Blackwell-only**; the RTX 4090 path is the
  community Ada fork PR #65. No upstream/Ada official Muse Glimmer binary was
  released at test time.
- Quality evidence is small-sample: one pass/fail per prompt, six-problem
  suite at temperature 1.0 is stochastic (`low` 4/6) and targeted retests
  passed 6/6; tool-calling deficit was consistent across 5 requests (suite +
  4 probes) but tested only with two synthetic tools and one turn.
- Video test used one 3 s synthetic clip; no real screen recording, long
  video, or NVDEC path benchmark was run. Video required external shared
  FFmpeg 9 DLLs.
- Basalt 262K configuration was tested with a 67,429-token prompt; contexts
  beyond that (up to the model's 1,048,576-token train limit) were not
  tested. Engine log reported a 615,103-position KV ceiling in this config.
- Single slot `--max-running 1`; no concurrency or long multi-turn agent-loop
  test. Real screenshot/coding and reasoning probes used one request each;
  DFlash acceptance beyond engine fixtures was not measured per draft
  position in the server suite.
- 128-token decode suite uses temp 1.0 / top_p 0.95 / top_k 64 / seed 42;
  Basalt API timing fields are mapped to the same CSV schema as llama.cpp.
  `scripts/bench_muse_glimmer.py` metadata shows `video: False` in `/props`
  for the first server start (before FFmpeg DLLs were added); the later
  restarted server logs `video on` and the video test passed.

## Artifacts

- Raw results in `results/muse-glimmer-2026-12/`:
  - `basalt-muse-nvfp4-bench-spec16-20261219-225830.json`,
    `...-bench-spec0-20261219-225935.json` (+ engine `.txt` logs, spec16
    draft `.txt` log)
  - `basalt-muse-nvfp4-suite-20261219-230309.json/.csv/-samples.csv`
    (+ `...-suite-engine.txt`, `...-suite-server.txt`)
  - `basalt-muse-nvfp4-video-20261219-230543.json/.csv/-samples.csv`
    (+ `...-video-engine.txt`, `...-video-server.txt`)
  - `basalt-real-short-low-20261219-230430.json/.csv`
  - `basalt-real-long-262k-20261219-231028.json/.csv`
    (+ `...-engine.txt`, `...-server.txt`)
  - `basalt-retests-tool-20261219.jsonl`, `basalt-retests-reasoning-20261219.jsonl`
- Local (gitignored) launch/config logs: `logs/basalt-muse-32k/`,
  `logs/basalt-muse-262k/`, `logs/basalt-bench-spec16/`,
  `logs/basalt-bench-spec0/`.
- External artifacts outside the repo: source clone
  `D:\basalt-rtx40\src\basalt-rtx40-main` (commit `143e1d220`, build
  `build-local`), pack
  `D:\basalt-rtx40\models\muse-glimmer-1.5\Muse-Glimmer-1.5-30B-NVFP4.basalt`,
  shared FFmpeg in `D:\basalt-rtx40\ffmpeg-shared\...`; no models or
  environments are committed.
- End state after this CUDA 12.9 test: Basalt test server stopped; port 18098
  clear; original llama.cpp Q4-32K server restored on
  `http://127.0.0.1:18097/v1` (alias `muse-glimmer-1.5-30b-ud-q4_k_xl`, PID
  **37916**, 17,851 MiB VRAM used / 6,288 MiB free); desktop idle before tests
  was 909 MiB. After the subsequent CUDA 13 run the current state is Q4 PID
  **57160** (18,187 MiB used / 5,952 MiB free); see
  [basalt-cuda13.md](basalt-cuda13.md).
