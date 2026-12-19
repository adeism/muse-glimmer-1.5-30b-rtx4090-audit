# Strata Muse Glimmer 1.5 30B Bring-Up Playbook — RTX 4090 (`sm_89`)

**Status:** `TBD (Pending Bring-Up)` — **read-only blocker confirmed
2026-12-20**. No Strata Muse Glimmer 1.5 server run exists yet; this playbook
stays ready-to-fill, and pending fields remain `TBD (Pending Bring-Up)` until
an engine/converter fix is built and tested. **Do not invent numbers or patch
details.**

For context on the shared benchmark protocol see [comparison-matrix.md](comparison-matrix.md)
and the context standard in [AGENTS.md](../../AGENTS.md). Patch conventions
are in [patches/README.md](../../patches/README.md).

## 1. Upstream Blocker

**Status:** Blocked on read-only probe (2026-12-20); no engine server start
was attempted because the model catalog/loader rejects the model first.

Probe command (paths elided as `<STRATA_HOME>` / `<MODEL_DIR>`; full exact
transcript saved in
`results/muse-glimmer-2026-12/strata/strata-bringup-probe-20261220.txt`):

```text
Command: <STRATA_HOME>\python\python.exe <STRATA_HOME>\strata.py --version
strata 0.2.33 (build 0.1.83; python 3.12.15 at <STRATA_HOME>\python\python.exe)

Command: <STRATA_HOME>\python\python.exe <STRATA_HOME>\strata.py scan "<MODEL_DIR>" --verify none
  other    model       1.9 GB  dflash-Muse-Glimmer-1.5-30B-Q4_K_M.gguf
  other    mmproj      1.7 GB  mmproj-Muse-Glimmer-1.5-30B-Q4_K_M.gguf  (A picture reader file, not a model.)
  other    model      15.7 GB  Muse-Glimmer-1.5-30B-UD-Q4_K_XL.gguf
  other    model      21.8 GB  Muse-Glimmer-1.5-30B-UD-Q5_K_XL.gguf
Strata does not know this model, or its files are a different build than any Strata publishes. Check the file's source.
Your files are not changed.
```

Additional read-only evidence:

- **Missing architecture/runtime support:** `strata.exe` engine binaries
  (0.1.83 and 0.1.74, plus `strata-q4-lite.exe` and `strata-dsv41.exe`) contain
  no case-insensitive `muse-glimmer` / `muse_glimmer` / `museglimmer` /
  `muse glimmer` strings. The source checkout
  `D:\Strata0213\src\strata` (HEAD `d2f096475817d4666c364c820b0ca830f751cfc5`)
  has no Muse Glimmer references.
- **Converter only:** the install ships
  `third_party\strata-gguf-py\converter\conversion\muse_glimmer.py`
  registering `MuseGlimmerForConditionalGeneration` / `MuseGlimmerAssistantModel`
  for GGUF conversion, but no engine runtime architecture path is present.
- **Blocker category:** model catalog/loader + engine architecture support
  (not CUDA `sm_89`, vision projector, tokenizer/template, or DFlash-2; those
  stages were never reached).
- **Next required fix:** upstream Strata engine support (or a minimal patch)
  for `muse-glimmer` plus a Strata pack/profile for this model; no patch file
  exists yet.

## 2. Pinned Base Commit and Toolchain

| Field | Value |
|---|---|
| Strata repository URL | `TBD (Pending Bring-Up)` — local source checkout observed at `D:\Strata0213\src\strata`; remote URL not recorded |
| Pinned base commit hash | Terminal/engine build probed: `strata 0.2.33` (build `0.1.83`, terminal COMMIT `4f07a6b1821ddb9f367ed113d68341d7761b1ceb`); local source checkout `d2f096475817d4666c364c820b0ca830f751cfc5` |
| Target GPU architecture | `sm_89` (RTX 4090 24 GB, driver observed locally: 616.92) |
| Compiler / build system | `TBD (Pending Bring-Up)` — prebuilt terminal/engine binaries used for probe; no build attempted |
| Rust version (if applicable) | `TBD (Pending Bring-Up)` |
| CUDA version / cuBLAS | `TBD (Pending Bring-Up)` |
| Python / runtime venv | Strata terminal private runtime: Python 3.12.15 at `<STRATA_HOME>\python\python.exe` |
| Windows prerequisites | `TBD (Pending Bring-Up)` (record Windows 11 build, MSVC/toolchain, driver; add FFmpeg DLLs if video is enabled) |
| Linux prerequisites | `TBD (Pending Bring-Up)` (record distro, compiler/CUDA, Python/venv) |

Context standard to follow for this repo: canonical tiers `32,768` (fallback),
`65,536`, `131,072`, `262,144`; optional `524,288` extension only if the
engine supports it. Default test context is `262,144` where it fits with at
least ~1 GiB VRAM free; otherwise record the highest tier that fits and the
reason. Long-context validation must reach approximately 64K, 128K and 256K
actual prompt tokens.

## 3. Minimal Patch and Build Commands

**Patch file:** `TBD (Pending Bring-Up)` — expected convention
`../../patches/strata-<short-fix>-<base-commit-short>.patch`
(see [patches/README.md](../../patches/README.md)). Keep the patch minimal
and auditable; separate unrelated cleanup.

**Build command for RTX 4090 (`sm_89`):**

```text
TBD (Pending Bring-Up) - exact configure/build command, including explicit sm_89 target
```

Record after building:

- Patch apply check result (`git apply --check`) and base commit.
- Exact compiler/toolchain versions and full configure/build flags.
- Build artifacts/binaries, resulting `--version`/doctor output, and runtime
  library paths (CUDA DLL/SO folders, Python venv, FFmpeg shared libraries if
  required for video).
- Validation that one server at a time binds to the intended port (`18099`
  is the usual Strata port in the sibling audits; confirm before use) and
  that the GPU is not shared with another model server.

## 4. Model Preparation and Conversion

**Status:** `TBD (Pending Bring-Up)`.

| Item | Value |
|---|---|
| Input source(s) | `TBD (Pending Bring-Up)` — record whether Strata loads the Unsloth GGUFs directly (`UD-Q4_K_XL`, `UD-Q5_K_XL`, mmproj, optional DFlash-2) or requires conversion |
| Conversion/preparation command | `TBD (Pending Bring-Up)` (or note: "Uses GGUF directly" if confirmed) |
| Runtime for preparation | `TBD (Pending Bring-Up)` |
| Peak RAM during preparation | `TBD (Pending Bring-Up)` |
| Prepared artifact disk size | `TBD (Pending Bring-Up)` |
| SHA-256 checksums | `TBD (Pending Bring-Up)` |

Available model inputs already verified in this repository (for reference
only; whether Strata can consume them is `TBD (Pending Bring-Up)`):

- `Muse-Glimmer-1.5-30B-UD-Q4_K_XL.gguf` — 15,686,273,120 bytes (14.61 GiB),
  SHA-256 `638bff03d01a73b9a6efb869f8044e629f42664e947d1fc41956cdc192d584fa`.
- `Muse-Glimmer-1.5-30B-UD-Q5_K_XL.gguf` — 21,777,060,128 bytes (20.28 GiB),
  SHA-256 `875403b2b9fa8764ad62953b323f196814361ef3067f50e645f329f31869cb54`.
- `mmproj-Muse-Glimmer-1.5-30B-Q4_K_M.gguf` — 1,664,293,824 bytes (1.55 GiB),
  SHA-256 `117d56155de6e58119cc05d29ec1a7a9870c27430ec519648c3323bd3179a629`.
- `dflash-Muse-Glimmer-1.5-30B-Q4_K_M.gguf` — 1,883,987,232 bytes (1.75 GiB),
  SHA-256 `06617fd223cfaaa9ced6eb06d926a63e28b91f3ddfe9601de39933203f0e4be9`.
- `Muse-Glimmer-1.5-30B-NVFP4.basalt` — 19,307,681,408 bytes (17.98 GiB),
  SHA-256 `81e22de281e86879333edc91f5a0b1c9e0bbd98c58f9a6da013921260cab385e`
  (Basalt pack; not expected to be a Strata format unless confirmed).

## 5. Mandatory Correctness Gate Checklist

Do not treat Strata as a valid comparison entry until every box is checked
with raw evidence logged (or the failure is recorded verbatim as `FAIL`).
Run `scripts/run_cross_engine_eval.py --engine strata` for the correctness
gate and `scripts/run_context_sweep.py --engine strata` for the calibrated
context sweep, and save all outputs under
`results/muse-glimmer-2026-12/strata/`.

- [ ] **Chat template & identity check** — no special-token leakage; observed
      reply text recorded verbatim (llama.cpp and Basalt both observed
      `"I am Muse Spark, developed by Meta."`; record Strata's actual reply).
- [ ] **Reasoning probe** — `17×23 = 391` (record completion/reasoning tokens
      and effort used; Muse template accepts `low`/`medium`/`high`/`xhigh`,
      no `off`).
- [ ] **Strict JSON + code execution** — valid 3-city strict JSON array with
      exact keys (`city`, `country`, `population_millions`, `timezone`) and
      Python `is_prime` **6/6** (cases 1, 2, 17, 21, 97, 100); also record
      `merge_intervals` 8/8 and six-problem reasoning
      `{"A":401,"B":4,"C":269,"D":385,"E":115,"F":89}` at `low` and `xhigh`.
- [ ] **Calibrated 3-depth multi-needle at max claimed context** — run
      `scripts/run_context_sweep.py --engine strata` (calibrated 90–95% fill
      within reserve rules, needle facts embedded at 10% / 50% / 90% depth,
      actual prompt tokens, `cache_prompt:false` cold read, and
      `finish_reason=stop` recorded); all three depths must pass. Also record
      the canonical tier tested (32K fallback / 64K / 128K / 256K) and why.
- [ ] **Measured throughput & VRAM logged to
      `results/muse-glimmer-2026-12/strata/`** — decode (3 × 128-token
      repetitions, nonce + explicit sampling), cold prefill + TTFT,
      filled-context decode (while the calibrated haystack is live in KV
      cache), warm prefix + ~1K append TTFT, VRAM peak/free, RAM peak, launch
      config, engine/server logs. Additional vision 4/4 synthetic PNG and
      real screenshot QA 4/4 are expected for parity with llama.cpp/Basalt
      before claiming full support.

### Bring-up notes

- Only one GPU server at a time; stop llama.cpp/Basalt servers on ports
  `18097`/`18098` before testing Strata (confirm actual ports in use).
- Record the machine state honestly (display on RTX 4090 vs iGPU, RAM speed,
  driver version, desktop idle VRAM) as in [AGENTS.md](../../AGENTS.md).
- If Strata's context fit differs on 24 GB, record the highest canonical tier
  that fits and do not compare it as same-context against 262,144-tier runs.
- Update this file and [comparison-matrix.md](comparison-matrix.md) only with
  measured, log-backed values once the bring-up attempt is complete.
