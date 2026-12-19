# Muse Glimmer 1.5 30B on one RTX 4090 + 128 GB RAM — UD-Q4_K_XL vs UD-Q5_K_XL audit (2026-12-19)

**Result:** Both Unsloth Dynamic v3.1 quantizations of **Muse Glimmer 1.5 30B**
run fully on the GPU of this machine with llama.cpp b13510, 32K context,
q8_0 KV cache and the Q4_K_M vision projector. **`UD-Q4_K_XL` (14.60 GiB
file) decoded 53.35–53.44 tok/s** (mean **53.40**, 3 × 128 tokens) and
**`UD-Q5_K_XL` (20.27 GiB file) decoded 41.01–41.03 tok/s** (mean **41.02**,
3 × 128 tokens) — Q4 is **30.2% faster** (1.30×) and uses **5.3 GiB less
VRAM** (18.1 GiB vs 23.2 GiB total board VRAM including the ~1.1 GiB desktop).
Both passed every check in this quick suite: 4 needle-in-a-haystack prefills
up to **22,719 tokens** (2,067–3,471 tok/s), six-problem reasoning at both
`reasoning_effort` `low` and `xhigh` (6/6 each), arithmetic thinking probe
(`391`), strict JSON, synthetic Python `is_prime` (6/6), and the 4-field
image QA (4/4). Both answered the identity prompt with `"I am Muse Spark,
developed by Meta."` (raw observed reply; not Muse Glimmer).

**Optional DFlash-2 drafter:** Q4 + DFlash-2 (`Q4_K_M` 1.75 GiB) decoded
**91.32–118.79 tok/s** (mean **103.14**, +93% vs Q4 without a drafter; draft
accepted 236/427 = **55.3%**), using 20.4 GiB VRAM. Q5 + DFlash-2 decoded
**69.30–94.42 tok/s** (mean **79.83**, +95% vs Q5 without a drafter; accepted
230/448 = **51.3%**), but only with the vision projector moved to CPU
(`--no-mmproj-offload`), leaving **649 MiB VRAM free** at peak; vision was not
re-tested in that tight DFlash configuration.

Primary comparison below is **no-drafter, same configuration for both quants**.
Full raw JSON/CSV/samples and logs are in `results/muse-glimmer-2026-12/`.

**Use-case playbook and follow-up tests:** [USE-CASES-2026-12.md](USE-CASES-2026-12.md)
adds per-use-case recommendations and the validation runs below (effort sweep,
tool calling, second code task, video, 262K/131K context, DFlash quality and
extended decode). Real-prompt tests and the OpenCode options are in
[REAL-PROMPTS-2026-12.md](REAL-PROMPTS-2026-12.md); launch presets and client
settings are in [PRESETS-2026-12.md](PRESETS-2026-12.md). Cross-engine
Basalt-RTX40 test (Muse Glimmer 1.5 NVFP4, RTX 4090, upstream reference check):
[BASALT-2026-12-19.md](BASALT-2026-12-19.md); CUDA 13 rebuild and 64K–260K
context sweep: [BASALT-CUDA13-2026-12-19.md](BASALT-CUDA13-2026-12-19.md).

## Machine and software state

- RTX 4090 24 GB (24,563 MiB reported by llama.cpp), driver **616.92**;
  **display on the RTX 4090** (1920×1080@60), desktop idle VRAM **1,048–1,084
  MiB**; Intel UHD 770 present but idle.
- 4×32 GB DDR5-5200 running at **4000 MT/s** (not the 5200 MT/s audit
  baseline); i9-13900K 24C/32T; 127.7 GiB visible RAM; Windows 11.
- Engine: **llama.cpp b13510** (`1.2.0-dev`, build 13510, commit `7ba3a0f95`,
  Clang 22.1.8 Windows x86_64) from the official Windows CUDA 12.4 release,
  extracted to `C:\Users\MSI\muse-glimmer-bench\llama-b13510\bin`:
  - `llama-b13510-bin-win-cuda-12.4-x64.zip` (407,798,680 bytes, sha256
    `a058d41cc757c9ca1ef4b6c2e52a15492f4e74b671a9d4bd53652cb7232e6d53`);
  - `cudart-llama-bin-win-cuda-12.4-x64.zip` (391,443,627 bytes, sha256
    `8c79a9b226de4b3cacfd1f83d24f962d0773be79f1e7b75c6af4ded7e32ae1d6`);
  - `bin\llama-server.exe` (10,240-byte loader; sha256 `a369779f…bfd42`).
  b13510 includes the December 18–19 Muse Glimmer 1.5 commits (#35153 vision
  and video support, #35170 video frame sampling, #35195 BF16 accumulation).
  Older local builds (b13400/b13029/b12445/b10715/b10712) do not know the
  `muse-glimmer` architecture.
- Isolation: the DeepSeek ISTA-DAS-Coder server on `:18097` was stopped to
  free the GPU; the Qwen4/Swift server on `:18099` was already stopped. No
  existing model was deleted or modified for this audit. D: was **192.3 GiB
  free** before the Muse downloads and **154.1 GiB free** after them.

## Model and quantization files

- Hugging Face repo: `unsloth/Muse-Glimmer-1.5-30B-GGUF`, revision
  `2f2d818a542e31d00203291df69713c8fbbf11bf` (last modified
  2026-12-19T09:15:33Z). Base model: `meta-models/Muse-Glimmer-1.5-30B`
  (Apache 2.0, 30B dense vision model, 52 layers, n_embd 6656, n_head 32,
  n_head_kv 2, n_ff 19968, n_swa 2048, n_vocab 202,048, n_ctx_train 1,048,576;
  text/image/video input, text output).
- Files downloaded to `D:\llm-models\Muse-Glimmer-1.5-30B-GGUF\` and
  SHA-256 verified (`download_all_ok=True`):

| File | Bytes | GiB | SHA-256 |
|---|---:|---:|---|
| `Muse-Glimmer-1.5-30B-UD-Q4_K_XL.gguf` | 15,686,273,120 | 14.61 | `638bff03d01a73b9a6efb869f8044e629f42664e947d1fc41956cdc192d584fa` |
| `Muse-Glimmer-1.5-30B-UD-Q5_K_XL.gguf` | 21,777,060,128 | 20.28 | `875403b2b9fa8764ad62953b323f196814361ef3067f50e645f329f31869cb54` |
| `mmproj-Muse-Glimmer-1.5-30B-Q4_K_M.gguf` | 1,664,293,824 | 1.55 | `117d56155de6e58119cc05d29ec1a7a9870c27430ec519648c3323bd3179a629` |
| `dflash-Muse-Glimmer-1.5-30B-Q4_K_M.gguf` | 1,883,987,232 | 1.75 | `06617fd223cfaaa9ced6eb06d926a63e28b91f3ddfe9601de39933203f0e4be9` |
| **Total** | **41,011,614,304** | **38.20** | |

- Quant facts (llama.cpp `print_info` from `-lv 4` logs):
  - `UD-Q4_K_XL`: `Q4_K - Small`, file size **14.60 GiB (4.50 BPW)**; converted
    from Meta's INT4 QAT checkpoint. Unsloth documents 99.90% of its weights
    matching the trained INT4 values and a llama.cpp mean KLD of 0.01330
    (upstream figures; not re-verified here).
  - `UD-Q5_K_XL`: `Q5_K - Medium`, file size **20.27 GiB (6.25 BPW)**.
    Unsloth documents avg top-1 97.49%, avg KLD 0.0105 (upstream; not
    re-verified here).
  - Both: `print_info: model params = 27.85 B`, `n_expert = 0` (dense),
    `n_ctx_train = 1,048,576`, BPE vocab 202,048, `n_merges = 439,802`.
- Vision projector: `mmproj-Muse-Glimmer-1.5-30B-Q4_K_M.gguf` (1.55 GiB) —
  the docs describe this Q4_K_M projector as an exact conversion of Meta's
  INT4 vision weights. The larger BF16 projector (3.85 GB) was not downloaded.
- Upstream hardware guidance (Unsloth docs): `UD-Q4_K_XL` 15.69 GB, 17 GB+
  RAM/VRAM; `UD-Q5_K_XL` 21.78 GB, 24 GB+ RAM/VRAM; recommended sampling
  `temperature=1.0`, `top_p=0.95`, `top_k=64`; default `reasoning_effort`
  `xhigh` (allowed: `low`, `medium`, `high`, `xhigh`; the chat template has no
  "off" value).

## Server configuration and method

- Launch (same flags for both quants, recorded in
  `results/.../muse-q{4,5}_k_xl-ctx32768-launch.json`, produced by
  `scripts/start_muse_glimmer.ps1 -Quant <quant> -Context 32768 -Run`):
  `--model <quant.gguf> --mmproj mmproj-...-Q4_K_M.gguf --alias muse-glimmer-1.5-30b-ud-<q> --host 127.0.0.1 --port 18097 --ctx-size 32768 --n-gpu-layers 99 --threads 16 --batch-size 2048 --ubatch-size 512 --flash-attn on --cache-type-k q8_0 --cache-type-v q8_0 --jinja --temp 1.0 --top-p 0.95 --top-k 64 --seed 42 --parallel 1`.
  `--dspark` is not a Muse flag; DFlash-2 is a separate optional probe below.
- One server at a time on port 18097; each server was stopped and restarted
  for the other quant, with idle VRAM checked (~945–1,048 MiB between runs).
- Benchmark client: `scripts/bench_muse_glimmer.py` (derived from the
  DeepSeek audit client): explicit sampling in every request
  (`temperature=1.0`, `top_p=0.95`, `top_k=64`, `min_p=0.0`, `seed=42` for
  throughput/quality cells; deterministic `temperature=0.0` for smoke,
  prefill needle, and vision), `cache_prompt=false` with unique nonces for
  cold throughput cells, `chat_template_kwargs.reasoning_effort` set per
  test, SSE streaming, server `timings` plus client wall clock, and a 1 s
  `nvidia-smi`/psutil sampler.
- Reasoning effort: Muse's template requires one of `low`/`medium`/`high`/
  `xhigh`; there is no thinking-off switch. `low` is used for
  smoke/identity/decode/prefill/json/code/vision and for the six-problem
  `low` arm (the model still emits some `reasoning_content` tokens; the API
  counts them in `completion_tokens`). The six-problem suite also runs an
  `xhigh` arm; the 17×23 thinking probe uses `xhigh`. Each six-problem arm
  gets `max_tokens=8192` (a preliminary 4096-token cap truncated the `xhigh`
  arm before its final JSON; that run is retained as
  `muse-q5_k_xl-ctx32768-20261219-200716.json` and the extra probe
  `muse-q5_k_xl-xhigh-probe-20261219-201033.json`; the final runs below use
  8192 and both arms finish with `finish_reason=stop`).
- Tests: smoke, identity, decode (3 reps × 128 tokens with unique nonce),
  prefill + needle (requested target sizes 512 / 2048 / 8192 / 32768 tokens;
  actual prompt counts 564 / 1,633 / 5,885 / 22,719), six-problem reasoning
  (`reasoning_effort` low and xhigh; expected
  `{"A":401,"B":4,"C":269,"D":385,"E":115,"F":89}`), arithmetic probe
  (17×23, xhigh), strict 3-city JSON schema, Python `is_prime` (6 test
  cases), and a deterministic image QA (`assets/vision-test.png`, 14,975
  bytes, sha256 `be599024…ed52911`; asks for `code=48217`, red circle, blue
  square, green triangle as a JSON object).
- Vision: client sends the PNG as an OpenAI `image_url` data URI; the server
  warnings note the default image token cap is 1024 (the model supports up to
  4096 with `--image-max-tokens`). The vision request used 933 prompt tokens
  (below the cap) and produced the expected JSON on both quants.
- Raw final files (created 2026-12-19):
  - Q4: `muse-q4_k_xl-ctx32768-20261219-201557.{json,csv}` + `-samples.csv`
    (20:15:57–20:19:19);
  - Q5: `muse-q5_k_xl-ctx32768-20261219-201203.{json,csv}` + `-samples.csv`
    (20:12:03–20:15:18).

## Measured results — UD-Q4_K_XL vs UD-Q5_K_XL

### Headline comparison

| Metric | UD-Q4_K_XL | UD-Q5_K_XL | Q4 vs Q5 |
|---|---:|---:|---:|
| Decode 128 tok × 3 (tok/s) | **53.42, 53.44, 53.35** (mean **53.40**) | **41.01, 41.03, 41.03** (mean **41.02**) | Q4 **1.30×** (+30.2%) |
| Prefill @564 prompt tokens | **2,377.7 tok/s** (TTFT 309 ms) | **2,066.7 tok/s** (TTFT 366 ms) | 1.15× |
| Prefill @1,633 | **2,960.5 tok/s** (629 ms) | **2,850.0 tok/s** (677 ms) | 1.04× |
| Prefill @5,885 | **3,464.0 tok/s** (1,811 ms) | **3,174.9 tok/s** (2,008 ms) | 1.09× |
| Prefill @22,719 | **3,470.8 tok/s** (6,722 ms) | **3,189.2 tok/s** (7,299 ms) | 1.09× |
| Needle retrieval (4 cells) | 4/4 ✓ (`48217`) | 4/4 ✓ (`48217`) | equal |
| Six-problem, effort low | **6/6** (773 tok, 14.73 s) | **6/6** (907 tok, 22.38 s) | equal quality |
| Six-problem, effort xhigh | **6/6** (7,633 tok, 146.20 s) | **6/6** (5,050 tok, 125.01 s) | equal quality |
| Thinking probe 17×23, xhigh | `391` ✓ (116 tok, 2.30 s) | `391` ✓ (151 tok, 3.81 s) | equal |
| Strict JSON | valid ✓ (231 tok, 4.45 s) | valid ✓ (205 tok, 5.14 s) | equal |
| Code `is_prime` | 6/6 ✓ (199 tok, 3.84 s) | 6/6 ✓ (247 tok, 6.15 s) | equal |
| Vision image QA | 4/4 ✓ (239 tok, 5.13 s) | 4/4 ✓ (99 tok, 3.01 s) | equal fields |
| Load ready (log time) | **11.73 s** | **15.81 s** | Q4 faster start |
| VRAM peak / min free | **18,064 / 6,075 MiB** | **23,248 / 891 MiB** | Q4 5.3 GiB less |
| Peak RAM used / min avail | 49.0 GiB / 78.7 GiB | 54.6 GiB / 73.1 GiB | Q4 5.6 GiB less |
| llama-server working set peak | 16,056 MiB | 21,460 MiB | Q4 5.4 GiB less |
| GPU power / temp peak | 451.6 W / 74 °C | 450.8 W / 75 °C | similar |

- Decode averaged over three same-session 128-token runs; the three values
  are within 0.2% of each other for each quant, far tighter than the 5% noise
  rule, unlike the IQ3_XXS DeepSeek runs. The Q4-vs-Q5 decode gap (30%) is
  clear; prefill gaps are 4–15% (the 4% @1,633 cell is within the 5% noise
  rule).
- Q4/Q5 file sizes differ by 1.39× (20.27 vs 14.60 GiB of weights), while Q4
  decodes 1.30× faster; both weights and KV fit fully in VRAM, so there is
  no RAM/CPU expert streaming on either quant.
- Both final runs started from fresh processes after the other quant was
  stopped; the server logs contain no `truncated = 1` context events in the
  measured cells. Cold-prompt tests used `cache_prompt=false`; prompt token
  counts for the four prefill cells are identical between quants
  (564/1,633/5,885/22,719). Decode cell prompt counts were 194–196 tokens
  (nonce text differs).

### Per-cell detail

**UD-Q4_K_XL** (`muse-q4_k_xl-ctx32768-20261219-201557.json`):

| Cell | Prompt / comp tokens | TTFT / prefill | Decode | Wall | Result |
|---|---|---:|---:|---:|---|
| Smoke | 162 / 34 | 463 ms / 409 tok/s | 53.09 tok/s | 1.02 s | `MUSE_GLIMMER_OK` ✓ |
| Identity | 167 / 101 | 183 ms / 1,467 tok/s | 53.38 tok/s | 1.99 s | "I am Muse Spark, developed by Meta." |
| Decode ×3 | 196,194,194 / 128 each | 190/189/195 ms | 53.42 / 53.44 / 53.35 | 2.51 / 2.50 / 2.51 s | finish length |
| Prefill 1 | 564 / 72 | 309 ms / 2,378 tok/s | 53.09 tok/s | 1.58 s | `48217` ✓ |
| Prefill 2 | 1,633 / 57 | 629 ms / 2,961 tok/s | 52.71 tok/s | 1.63 s | `48217` ✓ |
| Prefill 3 | 5,885 / 54 | 1,811 ms / 3,464 tok/s | 51.56 tok/s | 2.78 s | `48217` ✓ |
| Prefill 4 | 22,719 / 51 | 6,722 ms / 3,471 tok/s | 50.05 tok/s | 7.66 s | `48217` ✓ |
| Reasoning low | 381 / 773 | 292 ms / 2,329 tok/s | 53.22 tok/s | 14.73 s | 6/6 ✓, 1,326 reasoning chars |
| Reasoning xhigh | 381 / 7,633 | 238 ms / 2,326 tok/s | 52.27 tok/s | 146.20 s | 6/6 ✓, 18,450 reasoning chars |
| Thinking xhigh | 170 / 116 | 200 ms / 1,490 tok/s | 53.32 tok/s | 2.30 s | `391` ✓, 450 reasoning chars |
| JSON | 217 / 231 | 194 ms / 1,738 tok/s | 53.30 tok/s | 4.45 s | valid array ✓ |
| Code | 188 / 199 | 192 ms / 1,579 tok/s | 53.35 tok/s | 3.84 s | 6/6 ✓ |
| Vision | 933 / 239 | 697 ms / 1,553 tok/s | 52.88 tok/s | 5.13 s | 4/4 ✓ |

Q4 vision reply:
`{"code": 48217, "red_shape": "circle", "blue_shape": "square", "green_shape": "triangle"}`.

**UD-Q5_K_XL** (`muse-q5_k_xl-ctx32768-20261219-201203.json`):

| Cell | Prompt / comp tokens | TTFT / prefill | Decode | Wall | Result |
|---|---|---:|---:|---:|---|
| Smoke | 162 / 33 | 471 ms / 472 tok/s | 40.90 tok/s | 1.17 s | `MUSE_GLIMMER_OK` ✓ |
| Identity | 167 / 106 | 215 ms / 1,274 tok/s | 41.08 tok/s | 2.69 s | "I am Muse Spark, developed by Meta." |
| Decode ×3 | 194,193,195 / 128 each | 224/231/248 ms | 41.01 / 41.03 / 41.03 | 3.24 / 3.25 / 3.26 s | finish length |
| Prefill 1 | 564 / 59 | 366 ms / 2,067 tok/s | 40.82 tok/s | 1.71 s | `48217` ✓ |
| Prefill 2 | 1,633 / 52 | 677 ms / 2,850 tok/s | 40.71 tok/s | 1.85 s | `48217` ✓ |
| Prefill 3 | 5,885 / 38 | 2,008 ms / 3,175 tok/s | 39.90 tok/s | 2.86 s | `48217` ✓ |
| Prefill 4 | 22,719 / 38 | 7,299 ms / 3,189 tok/s | 38.99 tok/s | 8.17 s | `48217` ✓ |
| Reasoning low | 381 / 907 | 329 ms / 2,114 tok/s | 40.94 tok/s | 22.38 s | 6/6 ✓, 1,517 reasoning chars |
| Reasoning xhigh | 381 / 5,050 | 277 ms / 2,088 tok/s | 40.45 tok/s | 125.01 s | 6/6 ✓, 10,946 reasoning chars |
| Thinking xhigh | 170 / 151 | 230 ms / 1,305 tok/s | 41.05 tok/s | 3.81 s | `391` ✓, 605 reasoning chars |
| JSON | 217 / 205 | 249 ms / 1,488 tok/s | 41.00 tok/s | 5.14 s | valid array ✓ |
| Code | 188 / 247 | 229 ms / 1,380 tok/s | 41.00 tok/s | 6.15 s | 6/6 ✓ |
| Vision | 933 / 99 | 689 ms / 1,631 tok/s | 40.81 tok/s | 3.01 s | 4/4 ✓ |

Q5 vision reply:
`{"code": "48217", "red_shape": "circle", "blue_shape": "square", "green_shape": "triangle"}`.

Notes on quality cells:

- Both six-problem answers at both effort levels were exactly
  `{"A":401,"B":4,"C":269,"D":385,"E":115,"F":89}` (6/6). The `xhigh` arms
  generated much longer reasoning (7,633 vs 5,050 completion tokens) and
  took 146.2 s vs 125.0 s; these are single samples at temperature 1.0 with
  variable reasoning length, so the wall-time difference between quants is
  not a clean speed comparison (decode rate itself is 52.3 vs 40.5 tok/s).
- Strict JSON produced three objects with the exact required keys/types for
  both quants (`Tokyo`, `Lima`, `Cairo`); population values differed between
  samples (`Q4`: 9.72 / 10.7 / ...; `Q5`: 37.4 / 9.7 / ...) and factual
  correctness of those numbers was not scored. `is_prime` code passed all six
  cases on both.
- Vision timing: image prefill took ~600 ms on Q4 (600.7 ms for 933 tokens)
  and 572.1 ms on Q5 (1,631 tok/s); the wall-time difference (5.13 s vs
  3.01 s) came mostly from completion length (239 vs 99 tokens including
  reasoning), not image encoding. The 933-token prompt includes the image;
  no video or multi-image test was run.
- Identity prompt: both quants replied `"I am Muse Spark, developed by
  Meta."` — the model's self-identification is Muse Spark rather than Muse
  Glimmer 1.5. Recorded as observed; do not treat it as a capability result.

### Memory, load and sampling evidence

Machine-level sampler during the final runs (includes the Windows desktop
and all other processes; VRAM includes the ~1.05 GiB desktop baseline):

| Measure | Q4_K_XL | Q5_K_XL |
|---|---:|---:|
| Desktop idle VRAM before server (script) | 1,048 MiB | 943–1,048 MiB |
| Server ready VRAM (script / logs) | 17,886–17,998 MiB used | 23,054–23,248 MiB used |
| Suite peak VRAM / min free | 18,064 / 6,075 MiB | 23,248 / 891 MiB |
| Idle after suite | 18,064 MiB | 23,248 MiB |
| Peak RAM used / min available | 49.0 / 78.7 GiB | 54.6 / 73.1 GiB |
| llama-server WS peak | 16,056 MiB | 21,460 MiB |
| GPU power peak / temp peak | 451.6 W / 74 °C | 450.8 W / 75 °C |
| Peak CUDA util (sampler) | 100% | 100% |
| Ready time from engine log | 11.73 s | 15.81 s |

Load-log evidence (`-lv 4`; files
`results/.../muse-q4_k_xl-ctx32768-load.txt` and
`muse-q5_k_xl-ctx32768-load.txt`):

```text
Q4: print_info: arch = muse-glimmer
    print_info: file type   = Q4_K - Small
    print_info: file size   = 14.60 GiB (4.50 BPW)
    print_info: model params = 27.85 B; n_layer = 52; n_embd = 6656; n_head = 32; n_head_kv = 2; n_ff = 19968
    print_info: n_ctx_train = 1048576; n_swa = 2048; n_vocab = 202048
    load_tensors: offloaded 53/53 layers to GPU
    load_tensors:   CPU_Mapped model buffer size =   721.42 MiB
    load_tensors:        CUDA0 model buffer size = 14225.66 MiB
    llama_context: n_ctx = 32768; flash_attn = enabled
    llama_kv_cache: CUDA0 KV buffer size = 221.01 MiB (32768 cells, 13 layers, K q8_0 110.50 + V q8_0 110.50 MiB)
    llama_kv_cache: CUDA0 KV buffer size =  51.83 MiB ( 2560 cells, 39 layers, K q8_0 25.90 + V q8_0 25.90 MiB)
    sched_reserve:  CUDA0 compute buffer size = 190.57 MiB; CUDA_Host compute buffer size = 99.53 MiB
    mtmd_context:   CUDA0 compute buffer size = 262.45 MiB; CPU compute buffer size = 50.45 MiB
    srv load_model: loaded multimodal model, '...\mmproj-Muse-Glimmer-1.5-30B-Q4_K_M.gguf'
    srv server_on_li: listening on http://localhost:18097   (log clock 0:11.73)

Q5: print_info: file type   = Q5_K - Medium
    print_info: file size   = 20.27 GiB (6.25 BPW)
    load_tensors: offloaded 53/53 layers to GPU
    load_tensors:   CPU_Mapped model buffer size =  1362.69 MiB
    load_tensors:        CUDA0 model buffer size = 19393.00 MiB
    llama_context: n_ctx = 32768; flash_attn = enabled
    llama_kv_cache: CUDA0 KV buffer size = 221.01 MiB + 51.83 MiB (same 13/39 layer split as Q4)
    sched_reserve:  CUDA0 compute buffer size = 190.57 MiB; CUDA_Host compute buffer size = 99.53 MiB
    mtmd_context:   CUDA0 compute buffer size = 262.45 MiB; CPU compute buffer size = 50.45 MiB
    srv server_on_li: listening on http://localhost:18097   (log clock 0:15.81)
```

- All 53 model layers (52 repeating + output), KV caches, and the Q4_K_M
  vision projector ran on CUDA0; `CPU_Mapped` buffers are mmap-backed file
  mappings, not CPU compute offload. The model's sliding-window layers use a
  separate 2,560-cell SWA KV cache (39 layers), while the 13 full-attention
  layers hold all 32,768 tokens (q8_0 K/V).
- Server warnings: `image max tokens is capped to 1024 by default, the model
  supports up to 4096` (our 933-token vision prompt is below the cap) and
  `chat template supports preserving reasoning, it is enabled by default
  (may use more tokens, disable via --no-reasoning-preserve)`. `--jinja` was
  active; `/props` reports `reasoning_effort_levels = low, medium, high,
  xhigh` and `modalities = vision: true, video: true, audio: false`.
- Sampling: `temperature=1.0`, `top_p=0.95`, `top_k=64`, `min_p=0.0`,
  `seed=42` for throughput/quality cells; deterministic 0.0 for smoke,
  prefill and vision. `cache_prompt=false` cold cells showed fresh prompt
  evaluation on every cell (e.g. prompt_n = 564/1,633/5,885/22,719 for
  prefills; no reused prefix count in response timings). `n_ctx=32768` per
  slot, single slot (`--parallel 1`), 16 CPU threads, batch 2048, ubatch 512.

## Optional DFlash-2 speculative decoding probe

One side experiment per quant: same 32K/q8_0 config plus
`-md dflash-Muse-Glimmer-1.5-30B-Q4_K_M.gguf --spec-type draft-dflash2`
(engine log: `draft-dflash2`, `n_max=3, n_min=0, p_min=0.00`,
`block_size=16, mask_token_id=201818, n_extract=5`). Both servers logged a
startup warning during memory fitting (`dflash requires ctx_other to be set
(this warning is normal during memory fitting)` / `failed to measure the
memory of the extra model, fitting without it`) and then loaded and served
normally. Only the 3 × 128-token decode cell was run; quality cells and
vision were not retested with DFlash enabled.

| DFlash probe | UD-Q4_K_XL no drafter | UD-Q4_K_XL + DFlash-2 | UD-Q5_K_XL no drafter | UD-Q5_K_XL + DFlash-2 |
|---|---:|---:|---:|---:|
| Extra config | — | drafter on GPU, mmproj GPU | — | **mmproj on CPU** (`--no-mmproj-offload`), drafter on GPU |
| Decode 128 tok × 3 (tok/s) | 53.42 / 53.44 / 53.35 | **99.31 / 118.79 / 91.32** | 41.01 / 41.03 / 41.03 | **69.30 / 75.78 / 94.42** |
| Mean / speedup | 53.40 (base) | **103.14 / 1.93×** | 41.02 (base) | **79.83 / 1.95×** |
| Draft accepted / offered (per run) | — | 79/138, 85/125, 72/164 | — | 71/166, 74/159, 85/123 |
| Aggregate acceptance | — | **236/427 = 55.3%** | — | **230/448 = 51.3%** |
| Mean accepted length | — | 2.68 / 3.02 / 2.31 | — | 2.27 / 2.40 / 3.07 |
| Peak VRAM / min free | 18,064 / 6,075 MiB | **20,408 / 3,731 MiB** | 23,248 / 891 MiB | **23,490 / 649 MiB** |
| Peak RAM used / min avail | 49.0 / 78.7 GiB | 47.0 / 80.7 GiB | 54.6 / 73.1 GiB | 55.0 / 72.7 GiB |
| Peak GPU power / temp | 451.6 W / 74 °C | 293.6 W / 59 °C | 450.8 W / 75 °C | 315.9 W / 54 °C |
| Ready time (log) | 11.73 s | 14.56 s | 15.81 s | 17.96 s |

- Raw files: `muse-q4_k_xl-dflash-decode-20261219-202010.{json,csv}` +
  `-samples.csv`, `muse-q5_k_xl-dflash-decode-20261219-202100.{json,csv}` +
  `-samples.csv`, with launch configs and engine logs
  (`muse-q4_k_xl-dflash-*`, `muse-q5_k_xl-dflash-cpummproj-*`).
- **Not a clean single-variable comparison:** Q4 kept mmproj on GPU; Q5
  needed `--no-mmproj-offload` because Q5 + mmproj + DFlash exceeds 24 GB
  VRAM otherwise. Q5 DFlash peaked at 23,490 MiB used / 649 MiB free —
  functional but very tight. Q4 DFlash leaves 3,731 MiB free. The ~2× gain is
  consistent across both, but single-session three-run probes with warm-up
  variation (Q4 first run 99 → 119 → 91; Q5 69 → 76 → 94); per-position
  draft acceptance is not printed by the b13510 server log (aggregate
  accepted/offered from response timings and server log lines above).
- DFlash output correctness was not independently evaluated here; no
  `draft_n=0` failures occurred in the probe.

## Limitations and caveats

- **Small quality battery:** the six-problem suite, one arithmetic probe, a
  3-city strict JSON check, one synthetic `is_prime` function and one
  synthetic vision image are smoke-level checks; they do not establish
  Terminal-Bench/DeepSWE/MMMU quality. Both quants passed all checks, so
  this audit cannot distinguish Q4 vs Q5 general quality; use Unsloth's KLD
  table and independent evaluations for that. The JSON factual values and
  code quality beyond six test cases were not graded.
- **Muse's template has no thinking-off:** `reasoning_effort` accepts only
  low/medium/high/xhigh; even `low` produces `reasoning_content` tokens and
  `completion_tokens` includes them. Throughput cells therefore measure
  mixed reasoning+answer generation, not non-thinking decoding.
- **Single quant sample per cell:** decode has 3 reps (stable to <0.2%);
  prefill targets are one sample each (actual prompt tokens 564/1,633/5,885/
  22,719 from requested 512/2048/8192/32768); long prefill is within the 32K
  context only. The 1,048,576-token trained context and slide-window
  behavior above 32K were **not** tested; Q4 had 6.1 GiB VRAM headroom while
  Q5 had 891 MiB at 32K, so 32K was the common tested context.
- **Quantization details:** KV cache was `q8_0` K/V for both (needed to fit
  Q5 with mmproj on the 24 GB card), batch 2048/ubatch 512, `--flash-attn
  on`, 16 CPU threads, single slot, no concurrency, no KV offload; BF16
  mmproj, f16 KV cache, `--image-max-tokens` increases and GPU/CPU splits
  other than DFlash Q5 were not tested.
- **Vision/video:** only the single synthetic image was sent; the image
  token cap default is 1024 (model supports up to 4096). Video input is
  advertised by llama.cpp (`video: true`) but not tested. DFlash probes were
  not combined with vision.
- **DFlash caveats:** aggregate acceptance only; Q5 DFlash uses CPU mmproj
  to fit; single session with warm-up trend; speculative outputs not
  compared against no-DFlash outputs in this probe.
- **Machine state:** DDR5-4000 (not 5200), display on RTX 4090, idle VRAM
  ~1.05 GiB, Windows 11; no BIOS/RAM/display changes. The DeepSeek Coder
  server on `:18097` was stopped for this audit; Swift `:18099` remained
  stopped. No Swift/Qwen4/DeepSeek files were changed. D:\StrataModels was
  already removed in an earlier task; this task added 38.20 GiB of Muse files
  and removed none.

## Follow-up use-case testing (2026-12-19)

Detailed recommendations are in [USE-CASES-2026-12.md](USE-CASES-2026-12.md);
all raw files are timestamped in `results/muse-glimmer-2026-12/`.

- **Extended decode (256 tokens ×3, no drafter):** Q4 53.54 / 53.42 / 53.54
  tok/s (mean 53.50); Q5 41.04 / 41.00 / 40.97 (mean 41.00), confirming the
  128-token results.
- **Reasoning effort sweep (six-problem, max_tokens 8192, one sample each):**
  all four efforts scored 6/6 with the exact answer JSON on both quants.
  Q4 completion tokens / wall: low 773 / 14.73 s, medium 1,727 / 32.92 s,
  high 2,351 / 44.65 s, xhigh 7,633 / 146.20 s. Q5: low 907 / 22.38 s,
  medium 1,458 / 36.29 s, high 3,348 / 82.87 s, xhigh 5,050 / 125.01 s.
- **Tool calling (single-turn, `get_weather` + `read_file`):** 2/2 correct
  tool calls/arguments at low effort on both quants and Q4 `xhigh`; Q4 low
  3.01 s, Q4 xhigh 5.67 s, Q5 low 3.86 s, Q4-DFlash 1.31 s, Q5-DFlash 1.57 s.
  Multi-turn/tool execution was not tested.
- **Second code task (`merge_intervals`, 8 cases):** 8/8 on Q4, Q5, Q4-DFlash
  and Q5-DFlash.
- **Video QA:** 3 s synthetic MP4 (code `73915`, `assets/video-test.mp4`,
  sha256 `cc11b68b…db1c2`): Q4 32K returned `73915` in 7.55 s (397 prompt /
  360 completion tokens); Q5 with `max_tokens=512` hit the cap while reasoning
  (no final answer), with `max_tokens=1024` returned `73915` in 20.89 s
  (397 / 821 tokens).
- **Long context:** Q4 at 262,144 context prefilled 180,415 tokens at
  **2,576 tok/s** (72.1 s, needle ✓), decode 53.56 tok/s, vision 4/4 in
  5.10 s, peak VRAM 19,830 MiB (4,309 free). Q5 at 131,072 context with GPU
  mmproj loaded (23,526 MiB) but prefill collapsed to **249.9 tok/s**
  (90,368 tokens took 363.2 s); the same Q5 context with
  `--no-mmproj-offload` prefilled 90,368 tokens at **2,821 tok/s** (33.4 s,
  needle ✓), at the cost of CPU vision encoding (4/4 in 22.36 s, 19.63 s
  image prefill).
- **DFlash validation and extended decode:** Q4-DFlash 256-token ×3
  102.45 / 94.96 / 94.84 tok/s (mean 97.42; accepted 451/933 = 48.3%) with
  full subset passing (prefill 3/3, reasoning low 6/6, thinking, JSON,
  code 6/6, code2 8/8, tool 2/2, vision 4/4 in 1.31 s), peak VRAM 20,346 MiB
  (3,793 free). Q5-DFlash-CPUproj 256-token ×3 76.45 / 83.95 / 86.78 tok/s
  (mean 82.39; accepted 467/889 = 52.5%), subset passes except one
  reasoning-low sample scored 5/6 (`D=3025` vs 385) and CPU vision took
  20.24 s; peak VRAM 23,602 MiB (537 free). Q5 DFlash remains experimental.

- **Basalt-RTX40 cross-engine follow-up (`BASALT-2026-12-19.md`):** Ada fork
  source `143e1d220` (upstream 0.10.0 + PR #65; upstream is Blackwell-only),
  self-built CUDA 12.9, Meta NVFP4 pack hash identical to upstream
  `jesdga/Muse-Glimmer-1.5-Basalt`. 32K decode 149.9/145.2/161.6 tok/s (mean
  152.23), engine spec16 conv/struct/prose 146.0/547.1/108.0 tok/s; full quick
  suite passed except parallel tool calls 1/2 (only `get_weather`; targeted
  4/4 same) and one nonce-prefixed low reasoning sample 4/6 (targeted low 6/6
  twice, medium/high 6/6, xhigh suite 6/6); video 2.18 s with shared FFmpeg 9
  DLLs; real coding 2.88 s, screenshot 4/4 2.16 s, 67,429-token QA 5/5 28.12 s
  at 262K (prefill 2,610 tok/s, decode 191.1 tok/s); 32K load 18,923 MiB used /
  5,216 MiB free.
- **Basalt-RTX40 CUDA 13 rebuild + context sweep (`BASALT-CUDA13-2026-12-19.md`):**
  rebuilt source `143e1d220` with CUDA 13.0.88/cuBLAS 13.0.2; engine spec16
  conv/struct/prose 145.60/546.66/108.02 tok/s, pp16384 3,054.46 (within noise
  vs CUDA 12.9); server at 262,144 context kv int8: decode 143.80 mean,
  reasoning low/xhigh 6/6, code 6/6 + 8/8, vision 4/4 1.97 s, video 73915
  1.74 s, tool 1/2, real coding 2.9002 s, screenshot 4/4 2.1826 s, 67,429-token
  QA 5/5 27.04 s. Actual-token sweep 65,542 / 131,048 / 196,611 / 259,995:
  prefill 2,614.7/2,197.9/1,883.4/1,657.0 tok/s, decode
  176.5/162.3/145.8/121.2, walls 25.58/60.21/105.05/157.66 s, all needle ✓;
  peak VRAM 21,265 MiB / 2,874 free; context standard now in all three audit
  AGENTS.md files.

## Run and artifacts

Server state at the end of this audit (2026-12-19):

- **Running:** `UD-Q4_K_XL` on `http://127.0.0.1:18097/v1` (alias
  `muse-glimmer-1.5-30b-ud-q4_k_xl`, PID **57160**, 32,768 context, no
  DFlash, q8_0 KV, mmproj Q4_K_M on GPU; 18,187 MiB VRAM used, 5,952 MiB free).
  Web UI is at `http://127.0.0.1:18097/`. OpenCode options
  `strata-muse/muse-q4kxl-32k` (32K), `muse-q4kxl-262k` (262K),
  `muse-q5kxl-32k` (32K), `muse-q5kxl-131k` (131K) exist; see
  [REAL-PROMPTS-2026-12.md](REAL-PROMPTS-2026-12.md) and
  [PRESETS-2026-12.md](PRESETS-2026-12.md). `-Preset <name>` on
  `scripts/start_muse_glimmer.ps1` selects preconfigured launch settings.
- Stopped: all Q5 servers (baseline and DFlash), Q4 DFlash, the Basalt-RTX40
  test server (port 18098), the DeepSeek ISTA-DAS-Coder server, and the
  Qwen4/Swift server.
- Start Q4 (dry run without `-Run`; add `-Run` to launch):
  `.\scripts\start_muse_glimmer.ps1 -Quant Q4_K_XL -Context 32768 -Run`
- Start Q5:
  `.\scripts\start_muse_glimmer.ps1 -Quant Q5_K_XL -Context 32768 -Run`
- Start Q4 with DFlash:
  `.\scripts\start_muse_glimmer.ps1 -Quant Q4_K_XL -Context 32768 -Dflash -Run`
- Start Q5 with DFlash (CPU mmproj; tight VRAM):
  `.\scripts\start_muse_glimmer.ps1 -Quant Q5_K_XL -Context 32768 -Dflash -NoMmapProjOffload -Label muse-glimmer-q5_k_xl-ctx32768-dflash-cpummproj -Run`
- Stop the default Q4 server:
  `.\scripts\stop_muse_glimmer.ps1 -Label muse-glimmer-q4_k_xl-ctx32768`
  (stop any other start with its `-Label`; stop before starting
  DeepSeek/Swift/Basalt on the same GPU).

Tracked in this repository:

- `README.md` — summary and quick start.
- `MUSE-GLIMMER-15-30B-2026-12.md` — this report.
- `USE-CASES-2026-12.md` — per-use-case recommendations, comparisons and
  follow-up testing (effort sweep, tool calls, code2, vision, video, long
  context, DFlash validation).
- `REAL-PROMPTS-2026-12.md` — real coding task, real screenshot QA, 67k-token
  codebase QA, and OpenCode option `strata-muse/muse-q4kxl-32k`.
- `REAL-PROMPTS-2026-12.md` — real coding/screenshot/long-codebase prompt
  results and the four OpenCode `strata-muse` model options.
- `PRESETS-2026-12.md` — six server presets, client settings by use case,
  OpenCode option mapping and validation.
- `BASALT-2026-12-19.md` — first Basalt-RTX40 (CUDA 12.9) test, upstream
  reference check.
- `BASALT-CUDA13-2026-12-19.md` — CUDA 13.0.88 rebuild and 64K–260K
  context sweep.
- `AGENTS.md` — workspace guide, protocol and environment state.
- `scripts/muse_context_sweep.py` — calibrated long-context needle sweep
  client (`/apply-template` + `/tokenize`, JSON/CSV/samples).
- `scripts/bench_muse_glimmer.py` — benchmark client (includes `tool`,
  `code2`, `vision`, `video` tests).
- `scripts/real_prompt_tests.py` — real-prompt client (`short` coding +
  screenshot; `long` codebase constant retrieval).
- `scripts/make_vision_asset.py`, `assets/vision-test.png` — deterministic
  vision QA asset (14,975 bytes, sha256 `be599024…ed52911`).
- `scripts/make_video_asset.py`, `assets/video-test.mp4` — deterministic 3 s
  video QA asset (11,578 bytes, sha256 `cc11b68b…db1c2`).
- `assets/screenshot-round2.png` — real Qwen4 visual-QA Round 2 screenshot
  (1,033,767 bytes, sha256 `7ec221a2…3f53e`).
- `scripts/start_muse_glimmer.ps1`,
  `scripts/stop_muse_glimmer.ps1` — headless llama-server helpers.
- `results/muse-glimmer-2026-12/` — all raw JSON/CSV/samples and logs:
  - final Q4/Q5 baseline files from 20261219-201557 / -201203 with engine,
    load and launch logs;
  - use-case follow-ups: `*-usecase-retest-*`, `*-effort-medium-high-*`,
    `*-tool-xhigh-*`, `*-video-*`, `muse-q4_k_xl-ctx262144-*`,
    `muse-q5_k_xl-ctx131072-*`, `*-dflash-usecase-*`;
  - real prompts: `real-short-q4-low-*`, `real-short-q4-high-*`,
    `real-short-q4-dflash-low-*`, `real-short-q5-low-*`,
    `real-long-q4-262k-*`, `real-long-q5-131k-cpummproj-*` (+ engine logs for
    long runs);
  - retained probes: `*-dflash-decode-*`, `*-xhigh-probe-*`, preliminary
    `muse-q5_k_xl-ctx32768-20261219-200716.*`, ad-hoc
    `muse-q4_k_xl-video-test-20261219-210448.json`.

Outside the repo (not committed):

- Models: `D:\llm-models\Muse-Glimmer-1.5-30B-GGUF\` (four GGUF files above,
  41,011,614,304 bytes).
- Engine: `C:\Users\MSI\muse-glimmer-bench\llama-b13510\bin\`
  (`llama-server.exe` + `ggml-cuda.dll` + CUDA 12.4 DLLs from the official
  release zips).
- Local server stdout/stderr/PID logs: `logs/` (gitignored).
- Other models untouched: `D:\llm-models\DeepSeek-V4.1-Flash-1214-GGUF\UD-IQ3_XXS\`
  and Strata/DeepSeek assets under `D:\Strata0213\`.

Reproduce:

```powershell
cd D:\Github\muse-glimmer-1.5-30b-rtx4090-audit

# Download/verify the four GGUFs from Hugging Face revision
# 2f2d818a542e31d00203291df69713c8fbbf11bf into
# D:\llm-models\Muse-Glimmer-1.5-30B-GGUF (see table above).

# Start Q4, run the full suite, stop; repeat for Q5.
.\scripts\start_muse_glimmer.ps1 -Quant Q4_K_XL -Context 32768 -Run
$srvPid = [int](Get-Content .\logs\muse-glimmer-q4_k_xl-ctx32768.pid -Raw).Trim()
python .\scripts\bench_muse_glimmer.py `
  --url http://127.0.0.1:18097 --model muse-glimmer-1.5-30b-ud-q4_k_xl `
  --engine-label "llama.cpp-b13510-Muse-Glimmer-1.5-30B-UD-Q4_K_XL-ctx32768-kv-q8_0-mmproj-Q4_K_M" `
  --config .\logs\muse-glimmer-q4_k_xl-ctx32768-launch.json `
  --server-log .\logs\muse-glimmer-q4_k_xl-ctx32768-stderr.log `
  --llama-server C:\Users\MSI\muse-glimmer-bench\llama-b13510\bin\llama-server.exe `
  --llama-pid $srvPid `
  --tests smoke,identity,decode,prefill,reasoning,thinking,json,code,vision `
  --decode-reps 3 --decode-max-tokens 128 `
  --prefill-targets 512 2048 8192 32768 --prefill-max-tokens 512 `
  --reasoning-arms low,xhigh --reasoning-max-tokens 8192 `
  --thinking-max-tokens 1024 --json-max-tokens 768 --code-max-tokens 768 `
  --vision-max-tokens 512 `
  --out .\results\muse-glimmer-2026-12\muse-q4_k_xl-ctx32768-<timestamp>.json
.\scripts\stop_muse_glimmer.ps1 -Label muse-glimmer-q4_k_xl-ctx32768

# Q5: repeat with -Quant Q5_K_XL and the q5 alias/config/log names.
```

Sources: Unsloth guide <https://unsloth.ai/docs/models/muse-glimmer> and
model card `unsloth/Muse-Glimmer-1.5-30B-GGUF` (retrieved 2026-12-19);
llama.cpp releases <https://github.com/ggml-org/llama.cpp/releases/tag/b13510>.
