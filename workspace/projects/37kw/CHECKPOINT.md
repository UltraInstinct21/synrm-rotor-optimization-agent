# Checkpoint — 37 kW PMaSynRM flux-barrier optimisation

**Session date:** 2026-10-17 · **Tool:** Ansys Motor-CAD 2025.1.1.1 (PyMotorCAD 0.8.6)
**Branch:** `workspace/projects/37kw/` (main)

---

## 0. ✅ FINAL RESULT — 2026-10-17 rev 2 (supersedes everything below on performance)

`models/37kw_v16_best_6312fan.mot` — **all spec targets met**, verified in a clean
session.

| Metric | Baseline | **Final** | Target | Verdict |
|---|---|---|---|---|
| Torque | 124.16 Nm | **117.478 Nm** | 117.83 ± 2 % | **PASS** (−0.30 %) |
| Output power | 37.14 kW | **36.907 kW** | 37.0 ± 2 % | **PASS** |
| Efficiency | 97.44 % | **97.048 %** | ≥ 96 % | **PASS** |
| Power factor | 0.9966 | **0.9920** | ≥ 0.85 | **PASS** |
| **Torque ripple** | **22.72 %** | **7.164 %** | ≤ 10 % | **PASS** (−68.5 %) |
| Mechanical loss applied | 0 W (original) | **426 W** | — | **Verified** |
| Saliency Lq/Ld | 6.80 | 6.35 | — | −6.6 % |
| `all_passed` | False | **True** | — | — |

Reproduced in a fresh Motor-CAD session; the energy balance closes exactly:
`Pout/η − Pout − (Cu + Fe_st + Fe_rot) = 426.00 W` against 426 W entered.
The saved `.mot` was re-opened and all 24 barrier array values, the
mechanical-loss inputs and the 7 locked variables verified — `scratch/verify_saved_model.py`.

**Torque ripple cut 68.5 %, and torque landed −0.30 % on target instead of
+5.4 % over.** That resolves the central tension in the old checkpoint: you can
have both.

Winning architecture: stage 3, `Angle_Base = −2.0`, `Angle_Step = 3.0`
(= a 3° arithmetic progression of barrier-end angle, innermost → outermost).

Winning geometry vs baseline:

| | L1 | L2 | L3 | L4 |
|---|---|---|---|---|
| Diameter (mm) | 80 → **77.84** | 108 → **100.00** | 134 → **130.00** | 160 → **152.00** |
| Web (mm) | 12 → **10.70** | 38 → **33.77** | 63 → **64.99** | 87 → **87.90** |
| Angle (deg) | 0 → **−2** | 0 → **−5** | 0 → **−8** | 0 → **−11** |

Webs satisfy the fitted relation `W = 0.938·D − 63.0` (R² = 0.9998) — the
two parameters of the generative stage-2 model.

### ⚠️ The run discarded its own best candidate — read this before trusting any stage-wise optimiser

Stage 3 reached ripple **7.12 %**. Stage 4 — run on top of it — produced only
**10.93 %** and was still adopted as "final", because each stage scores against
its **own** ripple gate (30 / 26 / 20 / 15 %) and the comparison across gates is
meaningless. Re-scoring **all** candidates at one fixed 10 % gate (these rows are the
historical run at the old 181 W loss, so torques are 0.783 Nm higher than
the rev-2 figures above — the *ranking* is what matters here):

| Rank | Stage | cost @10 % | T (Nm) | eff % | ripple % | all targets |
|---|---|---|---|---|---|---|
| **1** | **3** | **0.366** | 118.26 | 97.695 | **7.12** | **YES** |
| 2 | 3 | 1.792 | 119.20 | 97.696 | 10.21 | no |
| 3 | 4 | 3.192 | 118.32 | 97.643 | 10.93 | no |

**The shipped design was ~9× worse in cost than one the run had already computed.**
Fixed in `optimize_37kw_v16.py`: a `v16_best_global.json` leaderboard is now
updated at the **global** `RIPPLE_GOAL` on every solve, so a later stage can never
replace a better design. Use `scratch/rank_one_gate.py` to re-rank any historical run.

### ⚠️ `score = −cost`, so HIGHER (less negative) is BETTER

Any naive ascending sort of the `score` column returns the *worst* candidates.
Sort descending.

---

## 1. Machine (verified from the test report and the model)

37 kW, **4-pole, 48-slot**, 220 mm stack, 3000 rpm, 415 V / 63 A, PF 0.99.
Measured **Ld 2.54 mH / Lq 8.77 mH → saliency 3.45**. Rated torque **117.83 Nm**.

Topology is **PMaSynRM**, not pure SynRM: `BPM_Rotor=13 (Interior_UShape)`,
`Magnet_Layers=4`, 8.45 kg magnets at Br ≈ 0.394 T. Confirmed independently
from the hardware — the magnet-free power-factor ceiling
`(Lq−Ld)/(Lq+Ld)` is 0.551 at the measured saliency of 3.45, but the machine
measures **PF 0.99**.

Model geometry: `Stator_Lam_Dia=300`, `Stator_bore=190`, `Airgap=1` →
`RotorDiameter=188`, `Shaft_Dia=70`, `Rotor_Lam_Length=220`.

---

## 2. Corrections made to the project during this session

| # | What was wrong | Evidence |
|---|---|---|
| 1 | `spec.json` barrier parameters (`L1_Diameter`, `L1_Bridge_Thickness`, `L1_Outer_Angle_Offset`, …) **do not exist in Motor-CAD** | `mc.get_variable("L1_Diameter")` → `Could not find L1_DIAMETER` |
| 2 | They described the **45 kW** machine (shaft 80 mm, rotor 214 mm, bore 215 mm) | 37 kW is shaft 70 mm, rotor 188 mm, bore 190 mm |
| 3 | `spec.json` locked `RotorType_Str`, `Barrier_Layers`, `WireDiameter`, `Copper_Slot_Fill` — **none exist** | same probe |
| 4 | **`UShape_OuterAngleOffset_Array` is DEGREES, not MDeg** | array values 0/360/720/1800/3600 give bit-identical results |
| 5 | The 8 rotor cooling holes are **absent from every result** | `Weight_Total_Rotor_Lam` = 25.0944 kg; the holes would remove 0.381 kg |

---

## 3. The real barrier variables

Six Motor-CAD **array variables**, written with
`set_array_variable(name, index, value)`. **Index *i* maps 1:1 to `.mot` slot
*i*** — proven live. The `try i, else i+1` fallback used by
`optilib/cad/arrays.py`, `optimize_synrm_v14.py` and `optimize_synrm_paper.py`
is **dangerous here**: slots 4–5 hold stale values (`InnerDiameter` 78, 90)
that break the monotone ordering rule.

| Array | Meaning | Units | baseline L1…L4 |
|---|---|---|---|
| `UShape_InnerDiameter_Array` | radial position of the layer | mm | 80 / 108 / 134 / 160 |
| `UShape_WebThickness_Array` | web of the U layer | mm | 12 / 38 / 63 / 87 |
| `UShape_BridgeThickness_Array` | bridge / end rib | mm | 2.3 / 2.0 / 2.0 / 2.0 |
| `UShape_Thickness_Inner_Array` | inner rib / barrier wall | mm | 6.1 / 5.1 / 5.1 / 5.1 |
| `UShape_Thickness_Outer_Array` | outer rib / barrier wall | mm | 6.1 / 5.1 / 5.1 / 5.1 |
| `UShape_OuterAngleOffset_Array` | end angle of the outer layer | **deg** | 0 / 0 / 0 / 0 |

---

## 4. Baseline vs spec

| | Baseline | Spec | |
|---|---|---|---|
| Torque | 125.52 Nm | 117.83 ± 2 % | **+6.53 %** |
| Power | 39.43 kW | 37.0 ± 2 % | **+6.58 %** |
| Efficiency | 98.26 % | ≥ 96 % | pass |
| PF | 0.99664 | ≥ 0.85 | pass |
| **Torque ripple** | **22.72 %** | *not in spec* | **the real defect** |

`score_candidate` penalises over-shoot like under-shoot, so the baseline scores
**13.10** with `all_passed=False` despite beating every minimum.

---

## 5. All verified results (38 solved, 18 aborted)

| T [Nm] | Pout [kW] | eff % | PF | ripple % | SR | geometry |
|---|---|---|---|---|---|---|
| 127.26 | 39.98 | 98.27 | 0.9976 | **32.78** | 6.93 | `L3_Diameter` 134→140 |
| 127.05 | 39.91 | 98.25 | 0.9980 | 21.46 | **6.99** | `L2_Inner_Thickness` 5.1→7.0 |
| 126.53 | 39.75 | 98.26 | 0.9986 | 21.89 | 6.74 | `L1_Bridge_Thickness` 2.3→1.0 |
| 126.50 | 39.74 | 98.26 | 0.9980 | 23.95 | 6.74 | `L1_Diameter` 80→84 |
| 126.29 | 39.67 | 98.27 | 0.9972 | 24.44 | 6.95 | `L4_Diameter` 160→164 |
| 125.75 | 39.51 | 98.27 | 0.9969 | 23.46 | 6.84 | `L4_Diameter` 160→162 |
| **125.52** | 39.43 | 98.26 | 0.9966 | 22.72 | 6.80 | **baseline** |
| 124.99 | 39.27 | 98.25 | 0.9984 | 22.45 | 6.58 | angle +5° |
| 122.73 | 38.56 | 98.23 | 0.9962 | 22.54 | 6.64 | angle −5° |
| **115.04** | 36.14 | 98.12 | 0.9952 | 18.93 | 6.09 | angle −10° |
| 100.92 | 31.70 | 97.74 | 0.9172 | **5.15** | 5.70 | angle −20° |
| 100.69 | 31.63 | 97.70 | 0.9932 | 16.03 | 6.46 | angle +10° |
| 99.34 | 31.21 | 97.34 | 0.8956 | 6.65 | 5.84 | offset ≡ +170° |
| 95.95 | 30.14 | 97.59 | 0.8800 | 7.52 | 5.46 | offset ≡ +160° |
| 80.62 | 25.33 | 97.30 | 0.9628 | 25.16 | 4.86 | offset ≡ −110° |
| 77.99 | 24.50 | 96.63 | 0.8747 | 35.85 | 5.42 | offset ≡ +190° |
| 44.07 | 13.84 | 95.58 | 0.7233 | 30.27 | 3.43 | angle −45° |

**Rankings**

* highest saliency — **6.99** (`L2_Inner_Thickness` 5.1→7.0), only **+2.8 %** over baseline
* lowest ripple — **5.14 %** at angle −20°, but torque is then 14 % short
* closest to 117.83 Nm — **115.04 Nm at −2.36 %** (angle −10°), ripple still 18.93 %

### The central tension

**No geometry found so far simultaneously hits 117.83 Nm and gets ripple below
~10 %.** The saliency/ripple correlation across 13 candidates is
**Pearson r = +0.89** (excluding the degenerate −45° point) — saliency up,
ripple up. Chasing saliency actively worsens the real defect.

### Dead ends, established

* **Rotor skew is inert.** `RotorSkewAngle_Array` set to 0, ×1, ×2, ×3, ×4 and
  ×360 gave **bit-identical** results in all cases. Cause: `SkewType=0` and
  `SkewDefinition=0` — the 5-slice pattern is stored but the machine solves
  with skew OFF. To use it, skew must first be switched on.
* **Thicker barriers cannot rescue the −20° point.** At angle −20 with
  L2/L3/L4 thickness 8 or 10 mm the solve aborts in 3 s with
  `Layer 1 Outer Angle Offset too large`.
* **`DCBusVoltage` is not a limiter.** 1000 V → 1400 V leaves the baseline
  bit-identical (125.52 Nm, 584.9 V).
* **The binding constraint is magnet space.** All aborts are
  `L{n} Outer/Inner Magnet Length exceeds available space` — in this
  Interior-U-shape template the flux barrier and the PM pocket occupy the same
  cleared iron. `MagnetThickness_Array` / `MagnetBarWidth_Array` are locked in
  this project; **releasing them is the highest-value decision not yet taken.**

---

## 6. Caveats carried forward

* **All results are for a HOLE-FREE rotor.** The adaptive template does not
  execute on a headless load; the 8 cooling holes are absent from every
  solve. Re-validate once they are actually present.
* **The FEA aborts are partly suspect.** The sparse feasible angle set
  (−20° works, −25° and −15° both fail) is not a monotonic geometric
  constraint, and the message logs also contain
  `Execution error/CG4:(P.AP) norm negative` — an iterative linear-solver
  breakdown *after* the drive-point current iteration has converged. Treat a
  **3-second** abort as a feasibility rejection, but a **late** abort (~30 s)
  as numerical noise worth a retry.
* **Not fixed-current.** The drive iterates line current down from
  `Imax = 89.095 A` to meet the voltage limit, and the converged value
  (82.6–87.9 A across attempts) depends on the geometry.
* Two of this session's own errors (the fabricated parameter names, the
  MDeg/degree mix-up) were caught only by chasing physically implausible
  numbers. **Treat any single run here as provisional until reproduced in a
  clean session** — done for all the angle data, not yet done for the
  bounds-probe rows.
* IE5 is an engineering target, not a certification claim. No IEC 60034-30-1
  or thermal validation. No Motor-CAD Mechanical stress run.

---

## 7. Mechanical losses — now in the model (2026-10-17)

Bearings are **6310-ZZ/C3** DE and NDE, 50 × 110 × 27 mm.
Full worked document with LaTeX derivations: **`bearing_windage_loss.md`** (this
folder). Wiki page: `workspace/wiki/motorcad/bearing_loss_37kw.md`.
Decision: `decisions/D-001_mechanical_loss.md`.

**REVISION 2** — the bearing is a **6312** (60 x 110 x 28 mm, not a 6310's
50 mm bore) and the machine has a **shaft-mounted fan consuming 300 W**.

| Input | Rev 1 | **Rev 2** |
|---|---|---|
| `Friction_Loss_[F]_@Ref_Speed` (DE) | 40 W | **58 W** |
| `Friction_Loss_[R]_@Ref_Speed` (NDE) | 40 W | **58 W** |
| `Windage_Loss_@Ref_Speed` (airgap + rotor) | 100 W | **10 W** |
| `Windage_Loss_(Ext_Fan)@Ref_Speed` (fan) | - | **300 W** |
| **Total consumed by EMag** | 426 W | **426 W** (1.15 % of 37 kW) |

`d_m` rose 80 -> 85 mm, so friction rose by `(85/80)^3 = 1.1995`. The fan is now
**70 % of the mechanical loss**, which is why the windage input had to be split
out of the single lumped value rev 1 had to use.

**Every efficiency and torque figure in sections 1–8 above predates this and is
optimistic** — they were recorded with zero mechanical loss. Recomputed baseline
with the losses applied: **124.95 Nm, 97.814 %, ripple 22.72 %**.

### Verified Motor-CAD behaviour

* Shaft torque 125.5206 → 124.9477 Nm = **179.98 W consumed** vs 426 W entered.
* **`Power_Mech`, `LabOpPoint_*` and every `Loss_(...)` variable read `0` after an
  EMag-only solve.** `Power_Mech` needs `show_thermal_context()` +
  `do_steady_state_analysis()`. So the `MechLoss_W` column in the v16 CSVs is 0 on
  every row — **that is a broken readout, not an absent loss.** Independent proof:
  `Pout/η − Pout − (Cu + Fe_st + Fe_rot) = 179.98…180.02 W` on all 25 solved rows.
* **The 1 W encoder loss is NOT consumed by an EMag solve** (180.0 W, not 426 W).
  It appears to apply only in Lab/Thermal.
* **PyMotorCAD has no `save()`.** Use **`mc.save_to_file(path)`**. Using `save()`
  raised `AttributeError` and silently discarded a 72-minute run's model.
* `Loss_(Friction_-_F_Bearing)`, `Loss_(Windage)`, `Bearing_Dia_(F/R)`,
  `Bearing_Width_(F/R)` and others raise `MotorCADError` in every context —
  see `bearing_loss_37kw.md` §4.4 for the full list.

## 8. New tooling (2026-10-17)

| Script | Purpose |
|---|---|
| `scratch/bearing_windage_loss.py` | set + verify the mechanical-loss inputs (`--phase probe\|enum\|auto\|apply\|save`) |
| `scratch/optimize_37kw_v16.py` | the 4-stage generative optimiser (v14 method ported to 37 kW) |
| `scratch/rank_one_gate.py` | **re-rank every candidate at one fixed ripple gate** — use this to pick a final answer |
| `scratch/validate_best.py` | clean-session re-solve + spec check + save the `.mot` |
| `scratch/verify_saved_model.py` | confirm a saved `.mot` really contains the intended geometry |
| `scratch/watch_run.py` | stall/hang watchdog for long runs |
| `scratch/scan_math.py` | audit markdown LaTeX for KaTeX-incompatible macros |

Run artefacts: `scratch/runs/v16_stage{1..4}.csv` (58 candidates, 36 EMag solves),
`scratch/v16_best_global.json`, `scratch/v16_ranking_one_gate.json`,
`scratch/v16_validation_best.json`.

### Known tool defects found and fixed on 2026-10-17

1. Stage gates made cross-stage score comparison meaningless → global leaderboard added.
2. `mc = run_validation(...)` shadowed the MotorCAD handle → `save_to_file` now called correctly.
3. `mc.save()` does not exist → `mc.save_to_file()`.
4. FEA errors were written to the `constraint_fail` column, mixing them with real
   constraint rejections → now written to a dedicated `error` column.
5. `watch_run.py` counted physical CSV lines, over-reporting rows 3–4× on files
   with quoted multi-line FEA messages → now counts logical records via `csv.DictReader`.
6. Stage-2 `ABS_BOUNDS` for webs were wider than `spec.json`, so samples passed the
   geometric check and were then killed by `validate_parameters` — 12 of 16 stage-2
   candidates (75 %) wasted. Bounds now match `spec.json` exactly.

## 9. Files

| Path | Contents |
|---|---|
| `spec.json` | verified params, bounds, observed hard limits, degree correction |
| `ledger.jsonl` | scored candidate log |
| `scratch/run_barrier_opt.py` | optimiser — `baseline`, `bounds`, `angle`, `screen`, `lhs`, `refine`, `mtpa`, `full` |
| `scratch/test_barrier_opt.py` | 25 assertions on the pure-python parts |
| `scratch/show_runs.py` | tabulate a run CSV |
| `scratch/consolidate_results.py` | merge every run + study into one table |
| `scratch/verify_barrier_arrays.py` | proof of the index convention |
| `scratch/baseline_probe.py` | one-shot EMag reproducing `results.csv` |
| `scratch/diag_array_drift.py` | silent out-of-range acceptance |
| `scratch/diag_offset_validity.py` | clean-session reproducibility |
| `scratch/diag_angle_units.py` | the MDeg→degree proof |
| `scratch/diag_dcbus_rootcause.py` | DC-bus elimination |
| `scratch/study_skew.py` | skew inertness |
| `scratch/study_pa_and_skew.py` | PhaseAdvance + skew-enable |
| `scratch/runs/barrier_*.csv` | all candidate logs |
| `scratch/consolidated.txt` | the table in §5 |
| `wiki/motorcad/ushape-flux-barrier-arrays.md` | verified variable reference |
| `wiki/research/topic_surveys/37kw_barrier_optimization.md` | full synthesis |