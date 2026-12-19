# Patches — Minimal Diffs for Custom Engine Bring-Up

This directory stores minimal, auditable source diffs required to make an
engine run Muse Glimmer 1.5 30B on the RTX 4090 (`sm_89`, Ada) when upstream
support is missing or architecture-specific.

## Conventions

- **Naming format:**
  `<engine>-<short-fix>-<base-commit-short>.patch`
  Example pattern only: `strata-dflash2-sm89-<7-char-sha>.patch` (no such
  patch is stored yet).
- **Minimal scope:** one logical fix per patch; no generated build files,
  binaries, downloaded models/packs, logs, or unrelated formatting.
- **Provenance:** include base repository URL, exact base commit hash,
  toolchain/architecture (`sm_89`, CUDA version), and the measured command or
  log that proves the patch is required.
- **Never edit measured results to match a patch:** keep raw results in
  `results/` and reference the patch/commit in docs.

## Generate a patch

From the engine source clone at the pinned base commit:

```powershell
# After making the minimal source change (without committing)
git diff > patches/<engine>-<short-fix>-<base-commit-short>.patch
```

For changes already committed relative to the base:

```powershell
git diff <base-commit>..HEAD > patches/<engine>-<short-fix>-<base-commit-short>.patch
```

## Apply a patch

```powershell
git apply --check patches/<engine>-<short-fix>-<base-commit-short>.patch
git apply patches/<engine>-<short-fix>-<base-commit-short>.patch
```

If the patch does not apply, verify the base commit hash and branch first;
do not hand-edit measured docs to hide a patch mismatch.

## Patch index

No standalone `.patch` files are stored in this repository yet. The table
records real source/commit references and reserves rows for upcoming patches.

| Patch file | Engine | Fix / upstream reference | Base commit | Status | Notes / docs |
|---|---|---|---|---|---|
| — (merged upstream in fork; no local `.patch` file) | `Basalt-RTX40` | Ada port + Muse Glimmer 1.5 support: `FahadAlAlawi/Basalt-RTX40` PR #65 ("Sync upstream 0.10.0 + follow-up fixes (Muse Glimmer 1.5) with Ada port") | `143e1d22007b6f51ffa5b70cf42ecd37fa016f8a` | Merged in fork `main` before test; no official release with Muse existed at test time; self-built for this audit | Upstream `jesdga95/basalt` v0.10.0 is Blackwell-only (`sm_120`/`sm_121`); local CUDA 12.9 `release.yml` edit was reverted before the CUDA 13 rebuild. See [basalt-rtx40.md](../docs/engines/basalt-rtx40.md) and [basalt-cuda13.md](../docs/engines/basalt-cuda13.md). |
| `patches/strata-<short-fix>-<base-commit-short>.patch` | `Strata` | Muse Glimmer 1.5 bring-up | `TBD (Pending Bring-Up)` | Blocked: `strata scan` does not know the model; engine 0.1.83 lacks Muse architecture support; no patch created | See [strata-bringup.md](../docs/engines/strata-bringup.md) and `results/muse-glimmer-2026-12/strata/strata-bringup-probe-20261220.txt`. |
