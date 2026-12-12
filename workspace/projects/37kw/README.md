# 37 kW PMaSynRM rotor flux-barrier optimization

Machine: **37 kW, 4-pole, 48-slot, 3000 rpm, 220 mm stack, 415 V / 63 A.**
Topology in the model: `BPM_Rotor=13 (Interior_UShape)` with `Magnet_Layers=4`
→ a **PM-assisted** synchronous reluctance machine with U-shaped interior
magnets *and* four flux-barrier layers. Stator, winding, airgap, shaft and
poles are LOCKED; only rotor barrier arrays and rotor skew may vary.

---

## ⚠️ 3 NEW. Mechanical losses are now in the model — old efficiency numbers are optimistic

See `decisions/D-001_mechanical_loss.md` and
`workspace/wiki/motorcad/bearing_loss_37kw.md`.

Bearings are **6310-ZZ/C3** DE and NDE, 50 × 110 × 27 mm. No manufacturer
publishes a 6310 loss figure, so it was derived from ISO 15312 / Schaeffler
(37–63 W/bearing) and cross-checked against a published measurement of the same
bearing (41–53 W/bearing). `ZZ` is a non-contact shield, so seal drag ≈ 0.

**Entered:** 40 W DE + 40 W NDE + 100 W windage + 1 W encoder = **181 W**.

**Measured effect** (one EMag solve, before/after, same operating point):

| | baseline | with 181 W | Δ |
|---|---|---|---|
| `ShaftTorque` | 125.5206 Nm | 124.9477 Nm | −0.5729 Nm |
| `MotorEfficiency` | 98.2624 % | **97.8139 %** | −0.4485 pp |

`0.5729 Nm × 314.159 rad/s = 179.98 W` — the input is consumed exactly.
**Every efficiency and torque figure recorded before 2026-10-17 is optimistic.**
`scratch/optimize_37kw_v16.py` sets these losses before its first solve.

### Variables that DO NOT work via PyMotorCAD (verified, all contexts)

`Loss_(Friction_-_F_Bearing)`, `Loss_(Friction_-_R_Bearing)`, `Loss_(Windage)`,
`Loss_(Encoder)`, `Loss_(Brush_Friction)`, `Loss_(Stray_Load)`, `Loss_(Total)`,
`Bearing_Dia_(F/R)`, `Bearing_Width_(F/R)` → all raise `MotorCADError`.
Bearing geometry must be set in the GUI
(`Input Data Editor » Interface Gaps » Bearing Model` = 110 / 27).
Use `Power_Mech` / `LabOpPoint_*` to read mechanical loss back.
See `scratch/probe_contexts.log`.

### Automatic windage cross-check

`Windage_Loss_Definition` = 1 and 2 both return `Calculated_Windage_Loss` =
**8.273 W**, and consume it correctly (torque drops 0.0263 Nm). That model is
**airgap-only** and agrees with a hand Couestimate (2.3 W), so it is not a
whole-machine windage budget. Definitions 1 and 2 are indistinguishable — the
documented "includes Saliency Coefficient" option appears unreachable via this
API. `Airgap_Temperature` ships at 0 °C; set it realistically before trusting it.

---

## ⚠️ 4 NEW. `optimize_37kw_v16.py` — the v14 4-stage generative method, ported

`scratch/optimize_37kw_v16.py`. **Method** ported from
`D:\SRM\Motor _CAD\ScriptFiles\active\archive\optimize_synrm_v14.py`
(45 kW machine: shaft 80, rotor 214). Ranges re-derived for this machine.

### What was kept from v14 (method, not machine)

Four sequential **generative** stages, each optimising a few architecture
variables that generate all 24 barrier parameters; stage-to-stage freezing;
**Top-N handoff** (each stage re-evaluated against the best N parameter sets of
the previous stage); LHS for continuous stages, grid for the 2-variable angle
stage; bound expansion on recovery; a final validation stage; FEA failures never
raise — logged, sweep continues, Motor-CAD reconnects.

| Stage | Architecture variables | Sampler |
|---|---|---|
| 1 Diameter | `L1_Diameter`, `Gap12`, `Gap23`, `Gap34` | LHS |
| 2 Web | `Web_Slope`, `Web_Offset` | LHS |
| 3 Angle | `Angle_Base`, `Angle_Step` | grid |
| 4 Wall/Bridge | `InnerScale`, `OuterScale`, `L4_Outer_Bias`, `Bridge_Scale` | LHS |

### What changed, and why (each traceable to evidence in this project)

1. **Machine constants** shaft 70 / rotor 188 / bore 190 (not 80 / 214).
2. **Diameters back to ADDITIVE GAPS.** Lineage of the 45 kW scripts:
   v12 used gaps (`Gap21/Gap32/Gap43`); v13 "Fix 4" switched to ratios
   (`R12/R23/R34`) and v14 kept them. That change is wrong here because this
   template's envelope is absolute and tight — `L2_Diameter = 114` aborts FEA,
   `L4_Diameter = 165.5` aborts FEA. Gaps gave **100 % geometric feasibility**
   in the dry run; ratios would have burned solves on guaranteed aborts.
3. **Webs parameterised as a line in the diameter–web plane**:
   `Web_i = Web_Slope·Diameter_i − Web_Offset`.
   This is *measured*, not guessed. Least squares on the four baseline layers
   (D = 80/108/134/160, W = 12/38/63/87) gives `W = 0.938·D − 63.0`, R² = 0.9998.
   Being expressed in Diameter, the webs follow whatever stage 1 chose — the same
   generative coupling v14 got from its `Web_Growth` chain, with one fewer
   degree of freedom and anchored on data.
4. **Angle range re-centred on this machine**: base −22…−2°, step 0…6°
   (v14 used −12…−5° / 1…5°). Evidence: 0° → 125.52 Nm / 22.72 % ripple,
   −10° → 115.04 Nm / 18.93 %, −20° → 100.92 Nm / 5.14 %.
5. **Objective changed.** v14 rewarded *more* torque
   (`T_norm = min(T/TARGET, 1.2)`). This machine **overshoots** rated torque by
   +6.5 %, so that objective is actively harmful. v16 uses the project's own
   `src.motor.scoring.score_candidate` (lower-is-better) plus a ripple penalty,
   negated so v14's "higher score is better" ranking still holds.
6. **Array index `i` only** — v14's `try i, except i+1` fallback is **dangerous
   on this model**: slots 4–5 hold stale values (InnerDiameter 78, 90) that
   break the monotone ordering rule. Every write is read back and compared.
7. **Mechanical losses** set before the first solve (see above) — v14 had none.
8. **Hard allowlist** of the six `UShape_*` arrays (plus the two
   `UMagnet_Length_*_Array` in v17) only; 19 stator/template variables
   snapshotted and drift-checked after every stage.

### Running it

**v17 is the current optimiser** (`scratch/optimize_37kw_v17.py`); v16 is kept
for the record. v17 adds the coupled PM length (D-002) and works on
`models/37kw_v17_base.mot`, a copy of `37kw_with_holes.mot`, so the source model
stays pristine.

```powershell
cd D:\SRM\Agent\workspace\projects\37kw\scratch
python optimize_37kw_v17.py --dry-run --n 12 --top 3        # no Motor-CAD
python optimize_37kw_v17.py --stage 1,2,3,4 --n 12 --top 3 --seed 7 --save-best
python optimize_37kw_v17.py --stage report                  # tabulate
python watch_run.py --once --version v17                    # is it alive?
python watch_run.py --watch --version v17 --stall-minutes 15 --solve-timeout 900 --kill
```

`--threads auto|on|off` controls `MagThreads_Option`. **The default `off` is
correct and it will not cost you anything** — Motor-CAD refuses the option with
*"Multithreading not valid for calculated currents"* in every configuration
tested, and worse, in a real run it **hung the solve for 9 minutes** with no
exception raised. Only use `auto`/`on` as an attended experiment under the
watchdog. See `workspace/wiki/motorcad/magthreads_multithreading.md`.

Results: `scratch/runs/v17_stage<N>.csv`, one `CANDIDATE_RESULT:` line per solve
into the ledger, `scratch/v17_progress.json` for liveness. Every row also carries
`MagLen_Inner` / `MagLen_Outer` and `MechLoss_Applied_W`, so a result can be
audited without re-opening the model.
Auto-resume: candidates already in the CSV are skipped.
EMag solve ≈ 135–170 s. `python -u` is required or the log will look hung.

---

## ⚠️ Two things about this project that are not what they look like

> The `spec.json` `machine_type` was previously `SynRM`. It is `PMaSynRM`:
> the model carries 8.45 kg of magnets (Br 0.394 T) and `results.csv` reports
> magnet demagnetisation ratios for L1/L2/L3. The **measured** machine
> (`D:/SRM/pdf/37kW 3000 RPM.xlsx`) has Ld = 2.54 mH and Lq = 8.77 mH giving
> saliency 3.45 with a measured PF of 0.99 at rated load — a pure SynRM cannot
> reach PF 0.99 (`(ζ−1)/(ζ+1)` = 0.55 for ζ = 3.45), so the real machine is
> PM-assisted too. The model is the right topology; it is simply much *more*
> salient (6.80) than the real thing.

## ⚠️ Two things about this project that are not what they look like

### 1. The rotor cooling holes are not in any result

`37kw_with_holes.mot` contains a 55-line adaptive-template script that builds
8 rotor cooling holes. **It does not execute on a headless `load_from_file`.**

| Check | Value |
|---|---|
| `mc.get_region("Rotor_Hole_Top")` (all 8) | `Failed to find region` |
| `Weight_Total_Rotor_Lam` headless | **25.0944 kg** |
| `Weight Rotor Lam` in `results.csv` | **25.09 kg** |
| mass the holes would remove | **0.381 kg** |

25.0944 kg is exactly what a **hole-free** rotor weighs. Every result in this
project — the shipped `results.csv`, the ledger, and every row the optimiser
writes — is for a rotor **without** cooling holes. Any statement about cooling,
rotor mass or rotor thermal behaviour is unsupported.

Use `Weight_Total_Rotor_Lam` as the presence test; `get_region()` cannot see
adaptive-template regions in this PyMotorCAD build, which is why the earlier
`persist_holes_template.py` verification could not have caught it.

### 2. The `L1_Diameter`-style parameters never existed

See the section below and `wiki/motorcad/ushape-flux-barrier-arrays.md`.

---

## The bounds probe (11 candidates / 8 solved)

> ⚠ The `L1_Angle_Offset` rows below were obtained **before** the degree/MDeg
> correction in the next section. Those values were actually whole-degree
> rotations wrapping around the circle, not small angles. The rows that do not
> use the angle offset are unaffected and still valid.

| Probe | T [Nm] | eff % | ripple % | SR | cost |
|---|---|---|---|---|---|
| baseline | 125.52 | 98.26 | 22.72 | 6.80 | 620.6 |
| `L1_Angle_Offset = −2000` | 95.95 | 97.59 | 7.52 | 5.46 | 343.2 |
| `L1_Bridge_Thickness = 1.0` | 126.53 | 98.26 | 21.89 | 6.74 | 604.0 |
| `L2_Inner_Thickness = 7.0` | 127.05 | 98.25 | 21.46 | 6.99 | 595.4 |
| `L4_Diameter = 164` | 126.29 | 98.27 | 24.44 | 6.95 | 704.5 |
| `L3_Diameter = 140` | 127.26 | 98.27 | **32.78** | 6.93 | 1063.0 |
| `L2_Diameter = 114` | — | — | — | — | FEA abort: *L2 Outer Magnet Length exceeds available space* |
| `L3_Web_Thickness = 45` | — | — | — | — | FEA abort: *Layer 3 Outer Angle Offset too large* |

**Still valid (angle not involved):**

* **Thicker barriers improve everything at once.** `L2_Inner_Thickness`
  5.1 → 7.0 mm gave +1.2 % torque, ripple 22.72 → 21.46 %, saliency
  6.80 → 6.99. Confirms the literature-normalised finding that your barriers
  are ~40 % too thin.
* **Thinner bridges help slightly.** 2.3 → 1.0 mm gave ripple 22.72 → 21.89 %.
* **Moving barriers outward is harmful.** `L3_Diameter` 134 → 140 raised
  torque but pushed ripple to **32.8 %**.
* **The real constraint is magnet space.** In this Interior-U-shape template
  the flux barrier and the PM pocket occupy the same cleared iron.
  `MagnetThickness_Array` and `MagnetBarWidth_Array` are locked in this project
  — releasing them would widen the barrier space and is the highest-value
  decision to revisit.

### Direction the search should take

1. fine-sweep the first-barrier end angle in **degrees** over ±30°
   (`--phase angle --angle-step 5`) to find the point nearest 117.8 Nm
2. thicken the q-axis barriers (`L2/L3_Inner_Thickness`)
3. thin the bridges toward 1.0 mm
4. **do not** push `L3_Diameter` / `L4_Diameter` outward — both wreck ripple
5. only then consider **rotor skew** (`RotorSkewAngle_Array`, MDeg) as a second
   ripple lever, since the stator is locked and this is the only skew available

---

## ⚠ 3. `UShape_OuterAngleOffset_Array` is in DEGREES, not MDeg

The parameter database says MDeg. It is **degrees, wrapping mod 360**.

Proof: array values `0`, `360`, `720`, `1800`, `3600` return **bit-identical**
results (125.52 Nm, 39.43 kW, 98.26 %, PF 0.9966, 22.72 %, SR 6.80, 584.9 V).
Reproduce with `python diag_angle_units.py`.

This invalidated an earlier conclusion in this session. A sweep at "MDeg" steps
of 250 was actually stepping **250 degrees**, wrapping most of the way round the
circle — which is why torque appeared to fall 36 % for a "0.25° step" and why
the feasible set looked fragmented. `spec.json` bounds are now **±45 deg**.

Corrected, the best ripple point is a **−20° rotation of the first barrier
end: 5.14 % ripple** (vs 22.72 % baseline), for 100.92 Nm.

---

## Files

| File | Purpose |
|---|---|
| `spec.json` | targets, **verified** barrier params + bounds, constraints, locked list, operating point |
| `ledger.jsonl` | scored candidate log (append-only, written by the optimiser and by the agent wrapper) |
| `scratch/run_barrier_opt.py` | **the optimiser** (screening → LHS → pattern search → MTPA) |
| `scratch/runs/barrier_*.csv` | per-candidate result log |
| `models/37kw_with_holes.mot` | base model — **never overwritten by the optimiser** |
| `models/results.csv` | Motor-CAD results export for the shipped baseline |
| `models/best_barrier_*.mot` | saved only with `--save-best` |
| `scratch/verify_barrier_arrays.py` | proof that array index *i* maps to `.mot` slot *i* |
| `scratch/baseline_probe.py` | one-shot EMag that reproduces the shipped baseline |

## Why the barrier parameters in `spec.json` changed

The previous `spec.json` copied the 45 kW template verbatim. Every one of its
parameter names (`L1_Diameter`, `L1_Bridge_Thickness`, `L1_Web_Thickness`,
`L1_Outer_Angle_Offset`, `L1_Outer_Thickness`, `L1_Inner_Thickness`, `L2_*`,
`L3_*`) **does not exist in Motor-CAD** — verified live:
`mc.get_variable("L1_Diameter") → Could not find L1_DIAMETER`.

Its geometric constraints were also wrong for this machine: they said
*shaft 80 mm, rotor 214 mm, bore 215 mm* (the 45 kW numbers). The real
37 kW machine is **shaft 70 mm, rotor 188 mm, bore 190 mm**.

`spec.json` now carries 24 parameters that map 1:1 onto the six Motor-CAD
arrays. See `wiki/motorcad/ushape-flux-barrier-arrays.md` for the full mapping,
units, the proven index convention, and the list of variables that do *not*
exist.

## Operating point

`RMSCurrent = 63 A` is the **nameplate rated line current**, and
`PeakCurrent = 89.095 A = 63·√2` is its amplitude — both read from the model.
`PhaseAdvance` is **65 EDeg** (the model baseline, which reproduces the shipped
`results.csv`). The old spec's 45 EDeg was inherited from the 45 kW template and
is not this machine's operating point. Phase advance is treated as an
*operating-point* variable, never as a free design variable — `--phase mtpa`
sweeps it per candidate to find the drive angle that minimises current for
rated torque.

## Baseline vs. spec

| | Baseline | Spec | Verdict |
|---|---|---|---|
| Torque | 125.52 Nm | 117.83 ± 2 % | **+6.53 % over** |
| Output power | 39.43 kW | 37.0 ± 2 % | **+6.58 % over** |
| Efficiency | 98.26 % | ≥ 96 % | pass |
| Power factor | 0.99664 | ≥ 0.85 | pass |
| Torque ripple | **22.7 %** | (not in spec) | **unacceptable** |

`score_candidate` charges `|dev %|` for `tol_pct` targets and `2 × shortfall %`
for `min` targets, so **over-shoot is penalised exactly like under-shoot**. The
baseline scores **13.10** and `all_passed = False` despite beating every
minimum.

The real optimisation problem is therefore **not** "maximise torque". It is:

> Land the machine on 117.83 Nm / 37.0 kW **at rated current**, while driving
> torque ripple down from 22.7 % to a usable level and recovering flux-density
> headroom — using rotor barrier geometry only.

`run_barrier_opt.py` encodes exactly that: a penalty-first scalar cost with
hard gates on ripple, the torque window, efficiency and PF, then soft
tie-breakers on ripple, torque deviation and efficiency.

## Method — `scratch/run_barrier_opt.py`

One Motor-CAD session, ~151 s per EMag solve.

| Phase | What it does | Solves |
|---|---|---|
| **`bounds`** | which directions actually converge, using real solves | 11 |
| **`angle`** | fine sweep of the first-barrier end angle, ±2.5° at 250 MDeg steps | 21 |
| **A `screen`** | one-at-a-time sensitivity, step = 25 % of each parameter's range, ranked by Δcost | 1 + 24 |
| **B `lhs`** | seeded Latin-hypercube over the `--top` most sensitive parameters | `--n` |
| **C `refine`** | pattern search (coordinate descent) from the best point, 12 % steps | ≤ ~16 |
| **D `mtpa`** | PhaseAdvance sweep 20…80° in 5° steps on the final geometry | 13 |
| **`full`** | A → B → C → D, then `--save-best` | ~55 (≈ 2.3 h) |

Safety rules baked into the script:

* hard allowlist — only the six `UShape_*` barrier arrays are ever written
* **array index *i* maps 1:1 to `.mot` slot *i*** — verified empirically; the
  `i` → `i+1` fallback in older optilib code is **not** used because slots 4/5
  hold stale values that break the ordering rule
* every write is read back and compared before solving
* 19 stator/template variables are snapshotted and must not move
* FEA errors are logged and the sweep continues, reconnecting the session
  (a failed solve leaves Motor-CAD unable to delete its own `.mes` files)
* `validate_parameters` before every solve, `score_candidate` after every solve
* one `CANDIDATE_RESULT: {...}` JSON line per evaluation for the ledger
* the base `.mot` is never written; best is saved to a new file only on
  `--save-best`

### Run it

```powershell
cd D:\SRM\Agent\workspace\projects\37kw\scratch
python run_barrier_opt.py --phase baseline        # 1 solve, sanity check
python run_barrier_opt.py --phase angle           # the decisive experiment
python run_barrier_opt.py --phase screen          # 25 solves, ~1 h
python run_barrier_opt.py --phase full --n 14 --top 4 --seed 7 --save-best
```

Results land in `scratch/runs/barrier_<phase>.csv`. Resume is automatic —
candidates already present in the run CSV are skipped. Inspect a run with:

```powershell
python show_runs.py runs\barrier_bounds.csv
```

## Known uncertainties (do not treat as fact)

* **`UShape_WebThickness_Array` geometry is not decoded.** The parameter DB only
  says "the web thickness of the U layer"; the baseline values 12/38/63/87 mm
  match no single simple radial or arc-length relation. Phase A exists precisely
  to measure it empirically. Bounds for it are engineering guesses.
* **`UShape_OuterAngleOffset_Array` sign/reference is UNVERIFIED** — every layer
  is at 0 MDeg in the base model, so no worked example exists.
* Bridge and rib minima (1.5 mm / 3.5 mm) are mechanical engineering
  constraints for a laminated 4-pole rotor at 29.5 m/s peripheral speed. They
  are **not** literature-verified.
* IE5 is an **engineering target**, not a certification claim. No thermal or
  IEC 60034-30-1 validation has been run.
* `Magnet_Layers`, `MagnetThickness_Array`, `MagnetBarWidth_Array` and
  `RotorDiameter` are locked in this project even though they change the
  magnet/rotor template — they are out of the flux-barrier scope here.
---

## Bearing / windage loss — full technical document

`bearing_windage_loss.md` (this folder) is the complete worked document:
bearing data, every formula and calculation in LaTeX, the recommended Motor-CAD
inputs, the clarifying questions to put to the mentor, and the v16 method
summary. Start there.

Quick reference:

| Item | Rev 1 | **Rev 2 (current)** |
|---|---|---|
| Bearings | 6310-ZZ/C3, 50 x 110 x 27 mm | **6312-ZZ/C3, 60 x 110 x 28 mm** |
| Friction | 40 W each = 80 W | **58 W each = 116 W** |
| Windage (airgap + rotor) | 100 W | **10 W** |
| Shaft-mounted fan | not known | **300 W** |
| Encoder | 1 W (not consumed by EMag) | 1 W |
| **Total @ 3000 rpm** | 181 W | **426 W** (1.15 % of 37 kW) |
| Largest open question | - | **is the fan on this shaft?** (3.4x swing) |

`dm` rose 80 -> 85 mm for the 6312, so friction rose by `(85/80)^3 = 1.1995`.
The fan is now 70 % of the mechanical loss, which forced the windage term to be
split into `Windage_Loss_@Ref_Speed` and `Windage_Loss_(Ext_Fan)@Ref_Speed`.

**Delivered design with the 426 W loss: `models/37kw_v16_best_6312fan.mot`**
- Torque **117.478 Nm** (target 117.83 +/- 2 %) - ripple **7.164 %** (goal <= 10 %)
- Efficiency **97.048 %** - PF 0.9920 - all spec targets met, energy balance
  closes at 426.00 W against 426 W entered.
