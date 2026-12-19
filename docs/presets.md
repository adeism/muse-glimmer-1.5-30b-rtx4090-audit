# Muse Glimmer 1.5 30B — ready-made server presets and client settings (2026-12-19)

Six launch presets for `scripts/start_muse_glimmer.ps1` map the measured
configurations in [use-cases.md](use-cases.md) and
[real-prompts.md](real-prompts.md) to named use cases, plus
OpenCode options and client-side settings. Every preset uses the same model
files, `--flash-attn on`, q8_0 K/V, batch 2048, ubatch 512, 16 threads, single
slot, sampling defaults temp 1.0 / top_p 0.95 / top_k 64 / seed 42.

```powershell
cd D:\Github\muse-glimmer-1.5-30b-rtx4090-audit
.\scripts\start_muse_glimmer.ps1 -ListPresets          # show all six
.\scripts\start_muse_glimmer.ps1 -Preset <name>        # dry run
.\scripts\start_muse_glimmer.ps1 -Preset <name> -Run   # start on :18097
.\scripts\stop_muse_glimmer.ps1 -Label <label>         # stop that preset
```

## Portable config setup (required for scripts)

The PowerShell launchers read local paths from `scripts/config.local.json`
(gitignored). Copy the example once and replace the placeholders:

```powershell
Copy-Item .\scripts\config.example.json .\scripts\config.local.json
# edit llama_server_bin / llama_bin_dir and models_dir (and engine paths if needed)
```

Resolution order for each value: **explicit CLI parameter** -> **environment
variable** (`LLAMA_BIN_DIR`, `MUSE_MODELS_DIR`, `MUSE_PORT`, `MUSE_HOST`,
`MUSE_LONG_CORPUS_FILE`) -> **`scripts/config.local.json`** -> actionable
error telling you to copy `scripts/config.example.json` to
`scripts/config.local.json`. `llama_bin_dir` may be omitted if
`llama_server_bin` is set (its parent directory is used). `-ListPresets`
needs no config; dry-run/start/stop do. Existing explicit flags
(`-Quant`, `-Context`, `-LlamaDir`, `-ModelsDir`, `-Port`, `-Preset`, etc.)
continue to work.

Only one server can run on `:18097`; stop the current one before starting
another. Presets reject conflicting explicit `-Quant`, `-Context`, `-Dflash`,
`-NoMmapProjOffload` or `-Label` values instead of silently mixing flags.
Explicit launch without `-Preset` still works as before.

## Server presets

| Preset (`-Preset ...`) | Label (for stop / logs) | Server config | Measured / expected | OpenCode option | Recommended for |
|---|---|---|---|---|---|
| **`chat-fast`** | `muse-chat-q4-32k` | Q4_K_XL, 32,768 ctx, q8 KV, mmproj Q4_K_M on GPU, no drafter | ~53.5 tok/s decode, ~6.2 GiB VRAM free, ~12 s load; full baseline suite passed | `strata-muse/muse-q4kxl-32k` | Quick chat, Q&A, summaries, classification; safest default with maximum headroom |
| **`coding-fast`** | `muse-coding-q4-32k-dflash` | Q4_K_XL, 32,768 ctx, mmproj GPU + DFlash-2 Q4_K_M (`-md`, `draft-dflash2`) | ~97.4 tok/s decode (256-token ×3 mean; ~103 on 128-token probe), ~3.8 GiB VRAM free; real coding 6.27 s, screenshot 2.10 s; validated subset all pass | `strata-muse/muse-q4kxl-32k` | Coding agent, tool calling, fast vision/screenshot QA, lowest latency with Q4 |
| **`quality-q5`** | `muse-quality-q5-32k` | Q5_K_XL, 32,768 ctx, q8 KV, mmproj GPU, no drafter | ~41.0 tok/s decode, ~0.9 GiB VRAM free; real coding 19.30 s, screenshot 4.99 s; all quick checks pass | `strata-muse/muse-q5kxl-32k` | Short single-task work where the upstream lower KLD of Q5 is preferred; no measured quality edge over Q4 in our suite |
| **`long-context-q4`** | `muse-long-q4-262k` | Q4_K_XL, **262,144 ctx**, q8 KV, mmproj GPU, no drafter | 53.6 tok/s decode, ~4.3 GiB VRAM free; 180,415-token prefill 2,576 tok/s ✓; real 67,429-token code QA 25.59 s / 3,180 tok/s prefill (5/5) | `strata-muse/muse-q4kxl-262k` | Long codebases, logs, retrieval >32K up to tested 262K; vision still GPU-fast |
| **`long-context-q5`** | `muse-long-q5-131k-cpummproj` | Q5_K_XL, **131,072 ctx**, q8 KV, mmproj on **CPU** (`--no-mmproj-offload`), no drafter | Real 67,429-token code QA 31.99 s / 2,941 tok/s prefill (5/5), ~2.2 GiB VRAM free; CPU vision slow (~19.6 s image encode) | `strata-muse/muse-q5kxl-131k` | Long-context **text-only** work when Q5 is preferred; do not use GPU mmproj at 128K with Q5 (prefill collapse to ~250 tok/s) |
| **`q5-dflash-experimental`** | `muse-q5-32k-dflash-cpummproj` | Q5_K_XL, 32,768 ctx, DFlash-2 on GPU + mmproj on **CPU** (`--no-mmproj-offload`) | ~82.4 tok/s decode (256-token ×3 mean; ~80 on 128-token probe), ~0.54 GiB VRAM free; CPU vision ~20.2 s; one reasoning-low sample 5/6 | `strata-muse/muse-q5kxl-32k` | Experimental Q5 speed only; tight VRAM, slower vision, less validation than Q4-DFlash |

Notes:

- `chat-fast`, `coding-fast` and `long-context-q4` share the Q4 model alias
  `muse-glimmer-1.5-30b-ud-q4_k_xl`, so OpenCode option
  `strata-muse/muse-q4kxl-32k` (limit 32,768) works with the first two;
  `muse-q4kxl-262k` (limit 262,144) is for `long-context-q4`. Use the context
  option matching the running server.
- `quality-q5`, `q5-dflash-experimental` and `long-context-q5` share the Q5
  alias `muse-glimmer-1.5-30b-ud-q5_k_xl`; `muse-q5kxl-32k` (limit 32,768)
  matches the first two, `muse-q5kxl-131k` (limit 131,072) matches the long
  context preset (name notes CPU mmproj).
- Default Q4 32K has the highest verification coverage (baseline suite,
  long-context, vision, video, tool/code, real prompts). DFlash on Q4 roughly
  doubles decode/short-prompt speed at the cost of ~1.75 GiB drafter VRAM and
  3.8 GiB headroom; Q5 adds no measured quality win on this suite and is
  ~30% slower and ~5.5 GiB larger. Long context beyond 32K should use Q4 262K
  (or Q5 131K CPU mmproj for text only).

## Client settings by use case

| Use case | Preset | `reasoning_effort` / OpenCode variant | Token / sampling notes |
|---|---|---|---|
| Quick chat / Q&A / summary | `chat-fast` | `low` (`#low`; default) | Recommended sampling temp 1.0 / top_p 0.95 / top_k 64; `max_tokens` ≥256 for replies, ≥512 when reasoning text is included |
| Agent tool calling / routine coding | `coding-fast` (or `chat-fast`) | `low` for simple tools, `medium`/`high` for multi-step code (docs recommend `high`/`xhigh` for hard agent work) | Tool test passed at `low` and Q4 `xhigh`; `low` real coding 653–811 completion tokens; `high` used 2,741 tokens and 52.4 s for the same pass — cap `max_tokens` ≥2048 (4096 for high) |
| Hard reasoning / math | `chat-fast` or `coding-fast` | Start `low`; raise to `medium`/`high`/`xhigh` only when needed | Six-problem suite was 6/6 at all four efforts; `xhigh` used 7,633 Q4 tokens/146 s vs 773/14.7 s at low — give `max_tokens` ≥8192 for xhigh |
| Long context >32K | `long-context-q4` (up to 262K tested) | `low` / `medium` | 32K default is insufficient; use `muse-q4kxl-262k` option limit; prefill real 67k tokens 25.6 s; Q4-DFlash was not tested at 262K |
| Long context Q5 text-only | `long-context-q5` | `low` | Requires `--no-mmproj-offload`; CPU image encode is ~19.6 s, so avoid images at 131K |
| Vision / screenshot QA | `coding-fast` (fastest) or `chat-fast` / `quality-q5` | `low` | GPU mmproj; default image cap 1,024 tokens (model up to 4,096 via `--image-max-tokens`, untested); screenshot prompt 1,224 tokens with image, ~0.6–0.8 s image prefill |
| Video / screen recording | `chat-fast` or `quality-q5` | `low` | Leave room for reasoning tokens: Q4 3 s video used 360 completion tokens; Q5 failed at `max_tokens=512` (all reasoning, no answer) and passed at 1024; use max_tokens ≥1024 (2048 safer); synthetic 3 s clip only |
| Maximum speed | `coding-fast` | `low`/`medium` | Q4 DFlash ~97 tok/s steady, 3.8 GiB free; validation subset all pass |
| Experimental Q5 speed | `q5-dflash-experimental` | `low` | CPU mmproj, 0.54 GiB VRAM free, vision ~20.2 s; one reasoning-low 5/6 sample — verify your tasks |

**OpenCode variants:** all four options in `strata-muse` support
`#low` (default), `#medium`, `#high`, `#xhigh`; there is no `off` (Muse's
template accepts only those four values). Example:
`opencode run --standalone --auto -m strata-muse/muse-q4kxl-32k#high "..."`.
The default OpenCode model `opencode-go/deepseek-v4.1-flash` is unchanged.

**OpenCode configuration state (outside this repo):**
`C:\Users\MSI\.config\opencode\opencode.jsonc` (11,209 bytes) exposes four
`strata-muse` options:
- `muse-q4kxl-32k` (32K, context limit 32,768)
- `muse-q4kxl-262k` (262K, context limit 262,144)
- `muse-q5kxl-32k` (32K, context limit 32,768)
- `muse-q5kxl-131k` (131K, context limit 131,072)

Clean backup before the first Muse edit:
`opencode.jsonc.bak-before-muse-20261219-clean` (7,766 bytes, no Muse block).
Backup before adding the remaining preset options:
`opencode.jsonc.bak-before-muse-presets-20261219-223602` (8,848 bytes, only
the original `muse-q4kxl-32k` option). To revert the latest change, copy the
pre-presets backup over `opencode.jsonc` and run `opencode reload`; to remove
Muse entirely restore the clean backup. `opencode debug config`, `opencode
models` (lists all four options), `opencode reload`, and a smoke run with
`strata-muse/muse-q4kxl-32k` all exited 0 on 2026-12-19. Only one server runs
on `:18097`; the other options become active when you launch their matching
preset.

## Validation of the presets

- `-ListPresets` prints all six presets with use case, OpenCode option and
  expected figures; dry-run (`-Preset <name>` without `-Run`) printed the
  expected flags for all six.
- Conflict guard checked: `-Preset chat-fast -Context 262144` throws
  `Preset 'chat-fast' uses Context=32768; do not pass a conflicting -Context.`
- Actual start tested: `-Preset coding-fast -Run` started the Q4+DFlash server
  on `:18097` with label `muse-coding-q4-32k-dflash`, PID 62952, READY
  request `muse-glimmer-1.5-30b-ud-q4_k_xl`, launch JSON recorded
  `preset=coding-fast`, `dflash_enabled=true`, `context=32768`; stopped cleanly
  with `stop_muse_glimmer.ps1 -Label muse-coding-q4-32k-dflash`.
- Final running state after the 2026-12-19 CUDA 13 Basalt test was restored to
  the default Q4 32K baseline (label `muse-glimmer-q4_k_xl-ctx32768`, PID
  57160, no DFlash, 18,187 MiB VRAM used / 5,952 MiB free), which is
  equivalent to `chat-fast` and uses the existing
  `strata-muse/muse-q4kxl-32k` OpenCode option. The Basalt-RTX40 test server
  on 18098 is stopped; details in [engines/basalt-rtx40.md](engines/basalt-rtx40.md)
  and [engines/basalt-cuda13.md](engines/basalt-cuda13.md).

## Artifacts

- `scripts/start_muse_glimmer.ps1` — added `-Preset` and `-ListPresets`
  (existing explicit parameters unchanged); launch JSON now records `preset`,
  `preset_use_case`, `opencode_option`, `expected` (null when unused).
- `scripts/stop_muse_glimmer.ps1` — accepts `-Label` matching the preset label.
- `presets.md` — this page.
- Existing evidence: `docs/full-audit.md`,
  `docs/use-cases.md`, `docs/real-prompts.md`, raw files in
  `results/muse-glimmer-2026-12/`.
