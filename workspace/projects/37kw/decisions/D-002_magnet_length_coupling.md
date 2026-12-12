# D-002 — PM length is derived from the barrier geometry (v17)

**Date:** 2026-10-20
**Status:** implemented in `scratch/optimize_37kw_v17.py`, validated on the real model
**Supersedes:** nothing. **Amends:** the v16 optimiser (`optimize_37kw_v16.py`), which left the PM length fixed.

---

## Decision

The permanent-magnet **length** of every U-layer is now a *derived* quantity,
recomputed on every candidate from that layer's inner diameter:

```
env_inner_i(D, W) = env_inner_i(D0) + (1/2)·(D − D0) − (√2/2)·(W − W0)
env_outer_i(D, W) = env_outer_i(D0) − (√2/2)·(D − D0) + b_i·(W − W0)
length_i(D, W)    = fill_i · env_i(D, W)
```

with `b_i` a small, layer-dependent, **weakly determined** coefficient
(+0.4249 / +0.3496 / +0.2683 / +0.1774 for L1…L4). The two faces are bounded by
different things and move in **opposite directions**: the outer arm runs into
the rotor OD as the layer moves outward (so it shortens with `D`), while the
inner arm moves away from the shaft (so it *lengthens* with `D`) and is eaten by
the centre post (so it shortens with `W`).

with `fill_i` frozen at the value measured in the baseline model
(0.9978 – 0.9999), so a candidate at the baseline diameters reproduces the
baseline magnet length **exactly** (verified: max |Δ| = 0.0000 mm over all 8
magnets).

The magnet **radial thickness** is deliberately *not* parameterised: in
`Interior_UShape` it follows `UShape_Thickness_Inner/Outer_Array` because every
`UMagnet*_Clearance*_Array` is 0 on this model.

---

## Why

v16 wrote the six `UShape_*` barrier arrays but never touched
`UMagnet_Length_Inner_Array` / `UMagnet_Length_Outer_Array`. Those stayed at
`[28.98, 25.00, 20.30, 16.36]` / `[37.80, 29.30, 19.00, 6.36]` mm while the
pocket around them moved. Because the PM and the flux barrier share the same
cleared space, the result was one of two failures:

* the magnet no longer fits → FEA abort,
  `L<N> Outer Magnet Length exceeds available space (<x>mm)`;
* the magnet fits but under-fills the pocket, so the optimiser was searching
  barrier geometry against a PM that had silently stopped being part of the
  design.

The user's observation was exactly this: *"the magnets are smaller than the
barrier in terms of length"*.

---

## Alternatives considered and rejected

| Alternative | Why rejected |
|---|---|
| Keep reading `UShape_MaxLength_*_Array` as the ceiling | It only refreshes **after** a solve, so it cannot gate a pre-solve decision. It is used instead as a post-solve check on the model (it agrees to 0.001 mm). |
| Drive the length with `RatioArray_UMagnet{Inner,Outer}Length` | **Inert on this model.** Both read 0.6 for every layer; writing 0.30 changes neither the ratio nor `UMagnet_Length_*`. `probe_v17.log` §D. |
| Two solves per candidate: solve → read the envelope → re-fit → solve again | Doubles a ~150 s solve for every candidate. Rejected on cost; kept only as the *recovery* path after a residual abort. |
| Keep the hard caps `L2 ≤ 110`, `L4 ≤ 164` | They *are* this defect. They were added because those two diameters aborted with the fixed magnet. Once the magnet tracks the pocket, **L2 = 114 and L4 = 164 both solve** (verified in `smoke_v17.log`). |
| Let the optimiser sample the magnet length as a free variable | Adds a degree of freedom the user did not ask for, and decouples the PM from the pocket it lives in. The fraction is a manufacturing/design choice, not a search dimension. |

---

## Evidence for the slopes

Because the FEA abort reports the space that is genuinely available, **every
abort is a measurement**. That is what makes this model checkable rather than
assumed.

### Outer magnets — √2/2, from two aborts

| observation | Δ diameter | envelope before → after | slope (mm/mm) |
|---|---|---|---|
| L2 outer | 108 → 114 | 29.3073 → 25.06 | +0.707885 |
| L4 outer | 160 → 165.5 | 6.3660 → 2.48 | +0.706542 |

### Inner magnets — 1/2, from four aborts (opposite sign)

First real v17 run, `scratch/runs/v17_stage1.csv` (`magnet_refit` rows) plus the
matching `magnet recovery` lines in `v17_run.log`:

| layer | D [mm] | envelope at D0 | available | d(env)/dD |
|---|---|---|---|---|
| L1 | 76.675 | 28.988 | 27.330 | +0.4987 |
| L1 | 79.059 | 28.988 | 28.520 | +0.4970 |
| L3 | 131.700 | 20.340 | 19.190 | +0.4999 |
| L4 | 158.500 | 16.369 | 15.620 | +0.4995 |

Mean **+0.4993 ± 0.0013**, i.e. exactly 1/2 and *the opposite sign* to the outer
face. The replay in `scratch/_check_envelope.py` reproduces all four available
spaces to **0.04 mm** and always on the safe side (predicted magnet ≤ space).

### Both corrections were found by running the thing, not by reading it

The first v17 draft applied √2/2 to both faces. Against these four points that
was wrong by up to **4.0 mm**, and it aborted on an inner magnet at *every*
candidate, burning 2–3 solves per candidate before `magnet_recovery()` caught
it. Confidence in the current model: **Verified for the observed range**, with
one caveat — all four inner points are at `D < D0`, so the fit is extrapolated
for layers pushed outward. The recovery path is what covers that.

### Second defect found in the same run: clamp ordering

`derive_params()` computed the magnets, and only then did `run_stage` call
`_clamp_abs()` to snap out-of-bound samples onto the spec edge. A clamped
candidate therefore carried the magnet of the geometry it was *sampled* at
(e.g. `L4 = 150.7` clamped to `152.0`, magnet computed for 150.7). The error
direction is safe — the magnet comes out too long and aborts — but it wastes a
solve on every clamped candidate. `_clamp_abs()` now calls `sync_magnets()`
whenever it moves anything.

### Third defect: the envelope also depends on the centre post

Stage 2 varies `Web_Thickness`, and the web is the centre post of the U — it
takes length out of both arms. A diameter-only model therefore mis-sized every
stage-2 candidate, and unlike the earlier failures **these did not abort**: the
solve completed with magnets that were simply longer than their pockets
(`L1 inner mag 33.437 mm vs pocket 29.203 mm`, etc.). Silent, not loud.

The web coefficient is measurable because the stage-2 candidates that did solve
report both their geometry and the true pocket:

| face | a (per mm of D) | b (per mm of W) | max residual |
|---|---|---|---|
| inner L1…L4 | +0.5000 | **−0.7071** | 0.0005 mm |
| outer L1 | −0.7071 | +0.4249 | 0.0005 mm |
| outer L2 | −0.7064 | +0.3496 | 0.0259 mm |
| outer L3 | −0.7064 | +0.2683 | 0.0237 mm |
| outer L4 | −0.7071 | +0.1774 | 0.2068 mm |

The inner web coefficient comes out at **−√2/2**, the same magnitude as the
outer diameter coefficient. That agreement is the reason to believe the model is
geometry rather than a fit. The outer web coefficients rest on three candidates
each and are labelled **weakly determined** in the code.

### What actually guarantees the result

None of the above is trusted on its own. After every solve the script compares
the magnets it wrote with the `UShape_MaxLength_*` readout — the measured
pocket — and if a magnet is longer than its pocket, or more than 0.10 mm from
filling it, the magnet is re-sized to `fill × measured` and the candidate is
re-solved (`reconcile_magnets()`, ≤2 passes).

That is deliberate: the model covers diameter and web, and **knows nothing about
layer angle offsets (stage 3) or barrier thickness (stage 4)**, both of which
move the pocket as well. The reconciliation is what makes "the magnet tracks the
barrier" an invariant instead of a prediction that happens to be right on the
geometry seen so far.

### Fourth defect: the abort names several magnets, the recovery fixed one

Three stage-2 candidates were logged as `fea_fail` and dropped out of the
sample. The cause was in the recovery, not the physics:

```
L3 Outer Magnet Length exceeds available space (11.08mm).
L4 Outer Magnet Length exceeds available space (4.03mm).
```

`magnet_recovery()` used `re.search()`, so it patched only `L3`, retried, failed
again on `L4`, and ran out of its three attempts. Now it walks `finditer()`,
patches **every** magnet the abort names in a single pass (deduplicating the
repeated messages Motor-CAD emits), and gives up only if it cannot move any of
them. Verified against the recorded failure: `L3 11.284 → 10.858`,
`L4 4.410 → 3.949`, both in one pass.

The related fix is in the resume logic: `done_keys()` used to treat `fea_fail`
as finished, which is what silently punched the hole in the sample. A FEA
failure is only sometimes final, so it is now retried on the next resume — one
aborted solve each, bounded by the number of resumes.

---

## Residual-risk handling

The prediction is a **check, not a truth**. If a candidate still aborts, the
error message states the space that is actually available, and
`magnet_recovery()` parses it:

```
L(\d)\s+(Inner|Outer)\s+Magnet\s+Length\s+exceeds\s+available\s+space\s*\(\s*([0-9.]+)\s*mm\s*\)
```

then sets that magnet to `0.98 × available` and re-solves, up to 3 attempts.
The true number therefore wins over the model whenever the two disagree, and a
candidate can never be lost to this constraint — only shortened.

---

## Consequences

* The two hard caps are replaced by one constraint that actually exists: every
  predicted pocket must still hold a magnet of at least `MAGNET_MIN_LENGTH_MM`
  (1.5 mm — an **assumption**, flagged as such in the code and still to be
  confirmed with the manufacturer; it is a degenerate-geometry guard, not a
  claimed manufacturing limit).
* Magnet content now varies with the barrier geometry, so the v16 winner is
  **not** reproducible under v17 semantics and had to be re-derived. At its
  `L4 = 152 mm` the L4 outer magnet grows from 6.36 to ≈12.0 mm.
* Every result row now carries `MagLen_Inner`, `MagLen_Outer` and
  `MechLoss_Applied_W`, so a run can be audited without re-opening the model.

---

## Validation performed

`scratch/smoke_v17.py`, three solves on `models/37kw_v17_base.mot`:

| case | result |
|---|---|
| baseline geometry | T = **124.1646 Nm**, exactly the 124.19645 Nm at 416 W minus 10 W → **+0.0000 Nm**; PM lengths unchanged; mech loss applied **426.00 W** |
| `L2_Diameter = 114` (previously a hard abort) | **solves**, T = 122.2023 Nm, PM shrunk to 20.76 / 25.058 mm |
| `L1..L4 = 88/110/138/164` (far out) | **solves**, T = 120.7818 Nm, PM 23.325…13.533 / 32.144…3.534 mm |
| locked-variable drift | **NONE** |

---

## Related

- `workspace/wiki/motorcad/ushape-flux-barrier-arrays.md` — the verified parameter reference
- `scratch/probe_v17.py`, `probe_v17b.py`, `probe_v17c.py`, `probe_v17d.py`, `smoke_v17.py`
- `decisions/D-001_mechanical_loss.md` — the 426 W loss block used by the same run
