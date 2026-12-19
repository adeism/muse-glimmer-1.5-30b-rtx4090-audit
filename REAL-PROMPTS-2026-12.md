# Muse Glimmer 1.5 30B — real-prompt follow-up and OpenCode integration (2026-12-19)

Follow-up to [USE-CASES-2026-12.md](USE-CASES-2026-12.md) and
[MUSE-GLIMMER-15-30B-2026-12.md](MUSE-GLIMMER-15-30B-2026-12.md). Two things
were requested: (1) test real prompts (coding/agent task and a screenshot) on
Q4 baseline, Q4-DFlash and Q5, plus real long-context prompts at 262K/128K;
(2) add and smoke-test an OpenCode option for Muse on `:18097` (Q4 32K).
Everything was measured on this RTX 4090 + 128 GB machine on 2026-12-19.

## Results

| Config / run | Real coding task (executed) | Real screenshot QA | Long real codebase QA (67,429 prompt tokens) |
|---|---|---|---|
| **Q4 32K, effort low** | **pass**, 12.72 s, 653 completion tokens, 753 reasoning chars | **4/4**, 3.96 s, 163 tok | not run (32K context) |
| **Q4 32K, effort high** | **pass**, 52.37 s, 2,741 tok, 10,134 reasoning chars | **4/4**, 11.36 s, 560 tok | not run |
| **Q4 32K + DFlash, low** | **pass**, **6.27 s**, 811 tok, 724 reasoning chars | **4/4**, **2.10 s**, 163 tok | not run |
| **Q5 32K, effort low** | **pass**, 19.30 s, 776 tok, 1,203 reasoning chars | **4/4**, 4.99 s, 167 tok | not run at 32K; 131K below |
| **Q4 262K, effort low** | — | — | **5/5**, 25.59 s, prefill **3,180 tok/s**, 196 tok, 433 reasoning chars |
| **Q5 131K CPUproj, low** | — | — | **5/5**, 31.99 s, prefill **2,941 tok/s**, 325 tok, 961 reasoning chars |

- Q4-DFlash is **2.03× faster** than Q4 low on the coding task (6.27 vs
  12.72 s) and **1.89× faster** on the screenshot (2.10 vs 3.96 s), with both
  checks passing. High effort on Q4 passed too but took **4.1×** the coding
  wall time (52.37 s) and **2.9×** the screenshot time (11.36 s) for no
  measured correctness gain on this task.
- Q5 low passed both real prompts but was **1.52×** slower than Q4 on coding
  (19.30 vs 12.72 s) and **1.26×** slower on the screenshot (4.99 vs 3.96 s).
- Long-context: Q4 at 262K context prefetched the 67,429-token real code
  excerpt at **3,180 tok/s** and answered all 5 constants in **25.59 s**
  (VRAM 19,775 → 19,793 MiB used, ~4,346 MiB free). Q5 at 131,072 context
  with `--no-mmproj-offload` prefetched the same 67,429 tokens at
  **2,941 tok/s** and answered all 5 in **31.99 s** (VRAM 21,951 → 21,971 MiB,
  ~2,168 MiB free). This is the recommended Q5 long-context setup; Q5 128K
  with GPU mmproj collapsed to 250 tok/s in the earlier prefill test.

## Test details

### 1. Real Python coding task (executed against a fixture)

Script: `scripts/real_prompt_tests.py --suite short`. Prompt asks for a
standalone Python 3 program reading a JSON Lines log file from `sys.argv[1]`,
skipping blank/malformed lines (`bad_lines`), counting `total_events` and
`error_events`, computing nearest-rank `p95_latency_ms`, picking `top_path`
(ties lexicographic), and printing one JSON object with keys `total_events`,
`error_events`, `p95_latency_ms`, `top_path`, `bad_lines`. Generated code is
extracted (fences tolerated), written to a temp file, executed on a 20-event
fixture plus one malformed line and one blank line, and its stdout JSON is
compared with the reference result:

```json
{"total_events": 20, "error_events": 4, "p95_latency_ms": 250.0, "top_path": "/api/items", "bad_lines": 1}
```

All five configurations output the exact expected JSON (Q4 low/high,
Q4-DFlash, Q5 low; stdout recorded in each raw JSON). Raw results:
`real-short-q4-low-20261219-213050.*`, `real-short-q4-high-20261219-213114.*`,
`real-short-q4-dflash-low-20261219-213247.*`,
`real-short-q5-low-20261219-213328.*`.

### 2. Real screenshot QA

Asset: `assets/screenshot-round2.png` — the actual 1440×900 Playwright
screenshot from the Qwen4 audit's Round 2 visual QA page (1,033,767 bytes,
sha256 `7ec221a28161d6c5e0ec5548e589f26bf0bf0262285a3ed18a1ef5979373f53e`),
copied from `D:\Github\qwen4-35b-a3b-rtx4090-audit\visual-qa\round2.png`.
Ground truth from that audit: a geometric mechanical pod on a glowing water
slalom channel with numbered ring gates and a HUD; pod visible; HUD visible;
no humans or animals. The prompt asks for only a JSON object with keys
`scene` (one sentence), `mechanical_pod_visible`, `has_humans_or_animals`,
`hud_visible`. Checks: pod true, humans/animals false, HUD true, scene
mentions water/slalom/gate/pod/channel/ring.

All configurations scored 4/4, e.g. Q4 low:

```json
{"scene": "A geometric mechanical pod travels through a glowing blue water channel toward large ring gates labeled GATE 07.", "mechanical_pod_visible": true, "has_humans_or_animals": false, "hud_visible": true}
```

Prompt (text + image) was 1,224 tokens; image prefill was ~0.7–0.8 s on Q4/Q5
GPU mmproj. Raw output is in the same `real-short-*` JSON files.

### 3. Real long-context codebase QA

Corpus: first **280,000 characters** of Strata's real
`serve/server.py` (`D:\Strata0213\src\strata\serve\server.py`, sha256 of the
slice recorded in each result). Prompt = corpus + five questions asking for
values of constants spread through the excerpt:

| JSON key | Source constant | Expected | Q4 262K answer | Q5 131K CPUproj answer |
|---|---|---|---|---|
| `answer_room_min_cap` | `ANSWER_ROOM_MIN_CAP` | 1024 | 1024 | 1024 |
| `image_url_max_mib` | `IMAGE_URL_MAX = 32 << 20` | 32 | 32 | 32 |
| `split_max_lanes` | `SPLIT_MAX_LANES` | 8 | 8 | 8 |
| `ds41_slot_gb_default` | `DS41_SLOT_GB_DEFAULT` | "2" | 2 (accepted as string-equal) | "2" |
| `openai_max_stop` | `OPENAI_MAX_STOP` | 4 | 4 | 4 |

Both long runs used the same **67,429-token** prompt and answered 5/5:

- Q4, `-Context 262144`: 25.59 s wall, prompt 3,180 tok/s, decode 46.29 tok/s,
  196 completion tokens, 433 reasoning chars, finish `stop`. Raw:
  `real-long-q4-262k-20261219-213421.{json,csv}` + `real-long-q4-262k-engine.txt`.
- Q5, `-Context 131072 -NoMmapProjOffload`: 31.99 s wall, prompt 2,941 tok/s,
  decode 36.64 tok/s, 325 completion tokens, 961 reasoning chars, finish
  `stop`. Raw: `real-long-q5-131k-cpummproj-20261219-213521.{json,csv}` +
  `real-long-q5-131k-cpummproj-engine.txt`.

The answers were returned as JSON with all keys; both were graded by exact
string comparison (`str(got) == str(expected)`), so Q4's numeric `2` for
`ds41_slot_gb_default` is equivalent to the source string `"2"`.

## OpenCode integration (added, expanded and smoke-tested)

- Config: `C:\Users\MSI\.config\opencode\opencode.jsonc` (JSONC, **11,209
  bytes** after adding the preset options). Backups:
  - `opencode.jsonc.bak-before-muse-20261219-clean` (7,766 bytes; no Muse
    block — remove Muse entirely by restoring this and running `opencode reload`);
  - `opencode.jsonc.bak-before-muse-presets-20261219-223602` (8,848 bytes;
    state with only the original `muse-q4kxl-32k` option — restore this to
    drop the later preset options).
- Provider `strata-muse`:
  - name: `Strata | Muse Glimmer 1.5 30B (fixed :18097)`;
  - package `@opencode/ai/providers/openai-compatible`, settings
    `baseURL: http://127.0.0.1:18097/v1`, `apiKey: local`;
  - four model options (all share 16,384 output limit, tools + input
    `text`/`image`, `reasoningField: reasoning_content`, default
    `reasoning_effort: low`, variants `#low/#medium/#high/#xhigh`, no `off`):

| OpenCode option | modelID | Context limit | Launch server with |
|---|---|---:|---|
| `strata-muse/muse-q4kxl-32k` | `muse-glimmer-1.5-30b-ud-q4_k_xl` | 32,768 | `-Preset chat-fast` or `coding-fast` (DFlash same alias) |
| `strata-muse/muse-q4kxl-262k` | `muse-glimmer-1.5-30b-ud-q4_k_xl` | 262,144 | `-Preset long-context-q4` |
| `strata-muse/muse-q5kxl-32k` | `muse-glimmer-1.5-30b-ud-q5_k_xl` | 32,768 | `-Preset quality-q5` or `q5-dflash-experimental` |
| `strata-muse/muse-q5kxl-131k` | `muse-glimmer-1.5-30b-ud-q5_k_xl` | 131,072 | `-Preset long-context-q5` (CPU mmproj; vision slow) |

  - The default OpenCode model (`opencode-go/deepseek-v4.1-flash`) and other
    providers were not changed. Only one server runs on `:18097`, so launch
    the matching preset before selecting an option; see
    [PRESETS-2026-12.md](PRESETS-2026-12.md).
- Validation performed while Q4 baseline was running on `:18097`:
  - `opencode debug config` → exit 0.
  - `opencode models` → all four `strata-muse/*` options listed (and no
    `local-router`).
  - `opencode reload` → `Configuration reloaded`.
  - `opencode run --standalone --auto -m strata-muse/muse-q4kxl-32k "Reply with exactly: MUSE_OPENCODE_OK"`
    → exit 0, output `MUSE_OPENCODE_OK` (repeated after final restart:
    `MUSE_PRESET_SMOKE_OK`).
  - `opencode run --standalone --auto -m strata-muse/muse-q4kxl-32k#low "Reply with exactly: MUSE_OPENCODE_VARIANT_OK"`
    → exit 0, output `MUSE_OPENCODE_VARIANT_OK`.
  - PowerShell surfaces `opencode.cmd` ANSI output as a NativeCommandError
    stream warning; exit code and actual response text were correct.
- The OpenCode smoke test is text-only; it verifies provider routing and the
  model option, not a full multi-turn agent tool-execution loop. Vision/video
  through OpenCode UI was not exercised (API-level vision/video tests passed).

## Limitations

- One coding task and one screenshot (plus one real 67k-token code-QA prompt)
  are stronger than the synthetic baseline but still small samples; single
  request each at `temperature=1.0` for coding, `0.0` for screenshot/long QA.
- Q4 262K and Q5 131K use different context sizes and Q5 uses CPU mmproj; both
  answered the same 67,429-token prompt. The 1,048,576-token train context
  remains untested.
- OpenCode options are static and require launching the matching server
  preset on `:18097`; only one server can run at a time. Q4 `chat-fast` and
  `coding-fast` share the 32K option/alias; Q5 options require Q5 presets.
- Reasoning tokens count in completion tokens; `reasoning_effort=high` made
  responses ~4× longer with the same pass result on these tasks.

## Artifacts

- `scripts/real_prompt_tests.py` — coding/screenshot (`--suite short`) and
  long codebase (`--suite long`) client; writes JSON + CSV.
- `scripts/start_muse_glimmer.ps1` — `-Preset` / `-ListPresets` (see
  [PRESETS-2026-12.md](PRESETS-2026-12.md)).
- `assets/screenshot-round2.png` — real Qwen4 visual-QA Round 2 screenshot
  (1,033,767 bytes, sha256 `7ec221a2…3f53e`).
- `results/muse-glimmer-2026-12/real-short-*` — Q4 low/high, Q4-DFlash low,
  Q5 low JSON/CSV; `real-long-*` — Q4 262K and Q5 131K CPUproj JSON/CSV +
  `-engine.txt` logs.
- Local OpenCode config/backups outside the repo:
  `C:\Users\MSI\.config\opencode\opencode.jsonc` (11,209 bytes),
  `opencode.jsonc.bak-before-muse-20261219-clean` (7,766 bytes),
  `opencode.jsonc.bak-before-muse-presets-20261219-223602` (8,848 bytes).
- Final state: Q4 32K baseline running on `http://127.0.0.1:18097/v1`
  (alias `muse-glimmer-1.5-30b-ud-q4_k_xl`, PID **57160**, 18,187 MiB VRAM
  used / 5,952 MiB free); all Q5/DFlash/long-context/Basalt/DeepSeek/Swift
  servers stopped. D: 132.9 GiB free. Cross-engine Basalt-RTX40 real-prompt
  results (coding 2.88 s, screenshot 2.16 s, 67k long QA 28.12 s at 262K) are
  in [BASALT-2026-12-19.md](BASALT-2026-12-19.md); CUDA 13 rebuild results
  (coding 2.90 s, screenshot 2.18 s, 67k long QA 27.04 s) and 64K–260K
  context sweep are in [BASALT-CUDA13-2026-12-19.md](BASALT-CUDA13-2026-12-19.md).
