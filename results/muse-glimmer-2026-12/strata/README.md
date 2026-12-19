# Strata results slot (pending bring-up)

No Strata Muse Glimmer 1.5 30B runs are recorded yet. This directory is the
reserved output location for:

- `scripts/run_cross_engine_eval.py --engine strata` (saved as
  `cross-engine-eval-strata-<timestamp>.json`)
- `scripts/run_context_sweep.py --engine strata` (saved under
  `context-sweep/context-sweep-<timestamp>.json` and `.md`)

See [docs/engines/strata-bringup.md](../../../docs/engines/strata-bringup.md)
for the mandatory five-part bring-up playbook and correctness gate. Do not
create placeholder result JSONs or estimated numbers here; add measured files
only after the gate passes (or record failures verbatim).
