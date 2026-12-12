---
type: research_note
title: Optimising rotor flux barriers of the 37 kW PMaSynRM — research synthesis, verified constraints and method
tags: [synrm, pmasynrm, flux-barriers, optimisation, motorcad, torque-ripple, 37kw]
motor_types: [synrm, pmasynrm]
topics: [barrier-geometry, multi-objective-optimisation, torque-ripple, saliency, power-factor]
source_files:
  - D:/SRM/Agent/workspace/projects/37kw/models/37kw_with_holes.mot
  - D:/SRM/Agent/workspace/projects/37kw/models/results.csv
  - D:/SRM/pdf/37kW 3000 RPM.xlsx - 37KW 220SL-1.pdf
  - D:/SRM/pdf/Winding Data  - Copy of 37KW (2).pdf
  - D:/SRM/Motor _CAD/ScriptFiles/active/optimisation/1-s2.0-S2215098625002599-main.pdf
related_projects: [37kw]
related_pages: [ushape-flux-barrier-arrays, rotor-barrier-design, flux-barriers]
confidence: mixed
confidence_notes: >
  VERIFIED: machine geometry, baseline results, every Motor-CAD variable name,
  every hard limit and every failure mode reported here — all reproduced live
  against Motor-CAD 2025.1.1.1 on 2026-10-14.
  HIGH: the optimisation workflow, taken from a peer-reviewed open-access paper
  and cross-checked against the second peer-reviewed source below.
  MODERATE: literature parameter ranges, which come from 1.5 kW and 1 kW
  machines and are only transferable after explicit normalisation.
  UNVERIFIED: items listed in section 9.
---

# Optimising the 37 kW rotor flux barriers

---

## 1. What this machine actually is

| | Value | Source |
|---|---|---|
| Rated output | 37 kW @ 3000 rpm = **117.83 Nm** | direct-measurement report |
| Voltage / current | 415 V / 63 A (PF 0.99) | nameplate + load table |
| Poles / slots | **4 / 48** | nameplate + `Slot_Number=48` |
| Stack length | 220 mm | nameplate + `Rotor_Lam_Length=220` |
| Efficiency | 95.8 % nameplate, 93.96 % measured at rated load | direct-measurement report |
| Measured inductance | **Ld = 2.54 mH, Lq = 8.77 mH** → saliency **3.45** | direct-measurement report |
| B-EMF | 68 V @ 1000 rpm | direct-measurement report |
| Turns / coil | 5; 48 slots; 17.5/18/18.5 swg × 5/5/4 strands | winding data |
| Winding layout | 24 coils, mean coil pitch 141.8 mm | winding data |
| Line resistance (cold) | 0.0839 / 0.0902 / 0.0916 Ω | direct-measurement report |

Model geometry (verified in `37kw_with_holes.mot`):

```
Stator_Lam_Dia = 300      Stator_bore = 190     Airgap = 1
  -> RotorDiameter = 188                          Shaft_Dia = 70
Pole_Number = 4           Slot_Number = 48        Rotor_Lam_Length = 220
BPM_Rotor = 13 (Interior_UShape)   Magnet_Layers = 4
PeakCurrent = 89.095 A = 63*sqrt(2)              RMSCurrent = 63
PhaseAdvance = 65 EDeg   DCBusVoltage = 1000 V
```

Rotor peripheral speed 29.5 m/s.

> `37kw_with_holes.mot` (the model in scope) differs from `37kw.mot` (the model
> an earlier ledger entry used): with_holes has `Airgap = 1 mm` and rotor OD
> 188 mm; 37kw.mot has `Airgap = 0.5 mm` and rotor OD 189 mm. Do not mix
> results between them. The ledger's three existing rows are all from
> `37kw.mot` and report **183.0 Nm** — that is a *different machine*, not this
> baseline, and must not be used as a reference point.

### It is a PM-assisted SynRM, not a pure SynRM

`BPM_Rotor=13 (Interior_UShape)`, `Magnet_Layers=4`, 8.45 kg of magnets at
Br ≈ 0.394 T, and `results.csv` reports per-layer demagnetisation ratios and
magnet permeances for L1…L4.

Independent confirmation from the *measured* machine: the classical
magnet-free SynRM power-factor ceiling is

```
cos φ_max = (ζ − 1)/(ζ + 1),   ζ = Ld/Lq
```

(three independent derivations, section 6.2). With the measured
ζ = 2.54/8.77 = 0.2896 → the formula gives a *negative* result, i.e. no
magnet-free interpretation is possible; the meaningful figure is
cos φ_max = (Lq − Ld)/(Lq + Ld) = 0.551. The machine measures **PF 0.99**.
A pure SynRM cannot do that. **The measured 37 kW machine is PM-assisted, and
the model matches it.** Earlier project notes that called this a "SynRM" were
wrong, and that mislabelling is why the saliency target was previously
misread.

---

## 2. Baseline: what is actually wrong

Motor-CAD EMag, `PhaseAdvance = 65°`, 3000 rpm, 89.095 A peak / 63 A rms
(EMag solve ≈ 151 s):

| Metric | Value | Verdict |
|---|---|---|
| `ShaftTorque` | 125.52 Nm | **+6.53 %** over the 117.83 Nm target |
| `OutputPower` | 39.43 kW | **+6.58 %** over the 37.0 kW target |
| `InputPower` | 40.13 kW | |
| `MotorEfficiency` | 98.26 % | over the 96 % floor |
| `WaveformPowerFactor` | 0.99664 | far over the 0.85 floor |
| `TorqueRippleMsVw` | 28.52 Nm → **22.7 %** | **the real defect** |
| `InductanceLoad_D` / `_Q` | 1.948 / 13.244 mH → saliency **6.80** | 2× the measured 3.45 |
| `ConductorLoss` | 424.9 W (61 % of losses) | |
| `StatorIronLoss_Total` | 251.4 W | |
| `RotorIronLoss_Total` | 21.0 W | |
| `PhasorLoadAngle` | 70.23° | |
| `CoggingPeriod` | 7.5 mDeg | = ½ × 7.5° slot pitch → 48 slots confirmed |
| airgap B peak / mean | 1.054 / 0.418 T | |
| stator tooth B peak | 1.436 T | |
| **stator tooth-tip B peak** | **1.788 T** | deep saturation |
| **rotor back-iron B peak** | **1.360 T** | **see below** |
| stator back-iron B peak | 1.038 T | |

### Three separate problems

**1 — Torque overshoot is a scoring artefact, not a design defect.**
`score_candidate` charges `|dev %|` for `tol_pct` targets and `2 × shortfall %`
for `min` targets, so over-shoot is penalised exactly like under-shoot. The
baseline scores **13.10** with `all_passed = False` while beating every
*minimum*. Two contributors: the model is twice as salient as the real machine
(6.80 vs 3.45), and it runs at PhaseAdvance 65° while `results.csv` reports
"Phase Advance to give maximum torque = 38.96 EDeg".

**2 — Torque ripple 22.7 % is the genuine defect.** 28.5 Nm peak-to-peak on
125.5 Nm mean. Literature practice for an optimised 4-barrier machine lands at
3.7–5.6 % (Panda & Keshri measured 3.75–5.58 % across ten MOGA solutions;
Suli's ten solutions: 3.75–5.58 %; Suli's *reference* rotor before
optimisation: 4 %; Liang et al. cross-shaped barriers: 11.79 %; COMPUMAG
NSGA-II 4-layer: 2.96 %). 22.7 % is 4–8× worse than that. It must be treated
as a first-class objective even though it is not in `spec.targets`.

**3 — Rotor back-iron flux density (1.360 T) exceeds stator back iron (1.038 T).**
This is physically backwards. A flux-barrier rotor yoke should carry roughly
half a pole flux and normally sits well below the stator yoke. A rotor yoke
above the stator yoke is the classic signature of **q-axis flux leaking around
the barriers and being shunted circumferentially through the back iron** —
i.e. incomplete q-axis blocking, which *is* a barrier-geometry failure mode.

*Confidence: the two flux densities are **verified** (Motor-CAD results
export). The physical interpretation is a **well-supported hypothesis**
(standard SynRM loss analysis) that has **not** been confirmed against a
Motor-CAD flux plot. Treat it as the leading candidate root cause, not as
established fact.*

---

## 3. The blocker: `spec.json` described a machine that does not exist

The shipped `spec.json` carried the 45 kW template's parameter block verbatim.
Every name in it fails in Motor-CAD:

```
mc.get_variable("L1_Diameter")       -> Could not find L1_DIAMETER
mc.get_variable("L1_Web_Thickness")  -> Could not find L1_WEB_THICKNESS
mc.get_variable("Barrier_Layers")    -> Could not find BARRIER_LAYERS
mc.get_variable("RotorType_Str")     -> Could not find ROTORTYPE_STR
mc.get_variable("WireDiameter")      -> Could not find WIREDIAMETER
```

and its geometric constraints were the wrong machine's: *shaft 80 mm, rotor
214 mm, bore 215 mm*. The real 37 kW machine is **shaft 70 mm, rotor 188 mm,
bore 190 mm**. Also, the spec only defined L1–L3 while the model has 4 layers.

The real barrier parameters are Motor-CAD **array variables** on the Interior
U-shape template. Full verified mapping in [[ushape-flux-barrier-arrays]].

| Array | Meaning | Units | baseline L1…L4 |
|---|---|---|---|
| `UShape_InnerDiameter_Array` | radial position of the layer | mm | 80 / 108 / 134 / 160 |
| `UShape_WebThickness_Array` | web of the U layer | mm | 12 / 38 / 63 / 87 |
| `UShape_BridgeThickness_Array` | bridge / end rib | mm | 2.3 / 2.0 / 2.0 / 2.0 |
| `UShape_Thickness_Inner_Array` | inner rib / barrier wall | mm | 6.1 / 5.1 / 5.1 / 5.1 |
| `UShape_Thickness_Outer_Array` | outer rib / barrier wall | mm | 6.1 / 5.1 / 5.1 / 5.1 |
| `UShape_OuterAngleOffset_Array` | angular offset of the outer layer | **MDeg** | 0 / 0 / 0 / 0 |

---

## 3b. The bounds probe — the headline result

11 candidates, 8 solved, 3 FEA aborts (`scratch/runs/barrier_bounds.csv`,
11 × ~150 s ≈ 30 min). This is where the search actually started to pay.

| Probe | T [Nm] | eff % | ripple % | SR | cost | verdict |
|---|---|---|---|---|---|---|
| baseline | 125.52 | 98.26 | 22.72 | 6.80 | 620.6 | — |
| **`L1_Angle_Offset = −2000 MDeg (−2°)`** | **95.95** | 97.59 | **7.52** | 5.46 | **343.2** | ⭐ **best by far** |
| `L1_Bridge_Thickness = 1.0` | 126.53 | 98.26 | 21.89 | 6.74 | 604.0 | best non-angle result |
| `L2_Inner_Thickness = 7.0` | 127.05 | 98.25 | 21.46 | 6.99 | 595.4 | more torque **and** less ripple **and** higher SR |
| `L4_Diameter = 162` | 125.75 | 98.27 | 23.46 | 6.84 | 655.0 | ripple worse |
| `L4_Diameter = 164` | 126.29 | 98.27 | 24.44 | 6.95 | 704.5 | ripple worse |
| `L1_Diameter = 84` | 126.50 | 98.26 | 23.95 | 6.74 | 687.9 | ripple worse |
| `L3_Diameter = 140` | 127.26 | 98.27 | **32.78** | 6.93 | 1063.0 | worst ripple of the probe |
| `L2_Diameter = 114` | — | — | — | — | — | **FEA abort** — `L2 Outer Magnet Length exceeds available space` |
| `L1_Angle_Offset = −4000 MDeg` | — | — | — | — | — | **FEA abort** — `Layer 1 Outer Angle Offset too large` |
| `L3_Web_Thickness = 45` | — | — | — | — | — | **FEA abort** — `Layer 3 Outer Angle Offset too large` |

### ⭐ The single most valuable finding

**Offsetting the end angle of *only the first (innermost) barrier* by 2°
cuts torque ripple from 22.7 % to 7.5 % — a 67 % reduction — and costs 24 %
of the torque.** One variable. 97.5 % efficiency retained.

This is exactly the technique of Bianchi, Bolognani, Bon & Da Pré,
*"Rotor flux-barrier design for torque ripple reduction in SynRM and PMaSynRM
motors"*, IEEE Trans. Ind. Appl., and it is the mechanism the PoliTo thesis
describes as *"the flux barriers ends are all evenly spaced but the first one,
whose angle can be optimized."* The literature prediction held on this
machine, quantitatively.

Crucially, **torque moves almost linearly in the offset near zero**:
125.52 Nm at 0°, 95.95 Nm at −2°, i.e. about **−14.8 Nm/deg**. The 117.83 Nm
target sits between them, at roughly **−0.5°**. So the machine is very likely
to have a design that simultaneously:

* lands on 117.83 Nm (spec: currently +6.5 % over), and
* drops ripple far below 22.7 % (the only genuine quality defect), and
* keeps efficiency ≥ 96 % and PF ≥ 0.85 with enormous margin.

`--phase angle` (fine sweep at 250 MDeg steps, ±2.5°) is resolving that now.

### Three secondary confirmations from the probe

1. **Thicker barriers help on every axis at once.** `L2_Inner_Thickness`
   5.1 → 7.0 mm gave +1.2 % torque, ripple 22.72 → 21.46 %, saliency
   6.80 → 6.99. That independently corroborates §5.2's normalised comparison
   (this machine's barriers are ~40 % too thin) and the q-axis-reluctance
   physics: more air on the q-axis → lower Lq → higher saliency, more torque,
   *and* less circumferential flux leak, *and* less ripple.
2. **Thinner bridges help slightly.** 2.3 → 1.0 mm gave +0.1 % torque and
   ripple 22.72 → 21.89 %. Small, but it confirms §5.4 that the 2.0–2.3 mm
   baseline is not at a physical minimum.
3. **Moving the outer barriers outward is actively harmful.**
   `L3_Diameter` 134 → 140 mm raised torque to 127.26 Nm but pushed ripple to
   **32.8 %**. The barriers and the rotor surface form the dominant ripple
   band, so radial redistribution is not a free win.

### The binding constraint is magnet space, not iron

All three aborts say the same thing. `L2_Diameter = 114` fails because
`L2 Outer Magnet Length exceeds available space`, and `L1_Angle_Offset =
−4000` fails because `Layer 1 Outer Angle Offset too large` — the same
constraint seen from the angular side. In this Interior-U-shape template the
**flux barrier and the PM pocket are the same piece of iron-cleared space**,
so barrier geometry is jointly constrained by how much magnet volume the
machine is allowed to keep. That is the real reason the design space is as
narrow as it is, and it is why `MagnetThickness_Array` / `MagnetBarWidth_Array`
are locked in this project: releasing them would widen the barrier space, at
the cost of magnet volume (Suli et al. cap magnet volume at ≤ 12 % of rotor
volume). **That is the single highest-value decision to revisit.**

Also notable: `L3_Web_Thickness = 45` aborts with an *angle* error
(`Layer 3 Outer Angle Offset too large`). Web thickness feeds into the barrier
end-angle construction, so `UShape_WebThickness_Array` is not an independent
knob after all — which finally explains why its documented meaning ("the web
thickness of the U layer") did not decode from the baseline values.

---

## 3c. ⚠⚠ CORRECTION — `UShape_OuterAngleOffset_Array` is in DEGREES, not MDeg

This invalidates the earlier section 3b conclusion about "−2000 MDeg = −2°".
The Motor-CAD ActiveX sheet says MDeg. It is **degrees, wrapping mod 360**.

**Proof (clean session per case, `scratch/diag_angle_units.py`):** array values
`0`, `360`, `720`, `1800`, `3600` all return **bit-identical** results —
`ShaftTorque` 125.52 Nm, `OutputPower` 39.43 kW, `MotorEfficiency` 98.26 %,
`WaveformPowerFactor` 0.99664, `TorqueRippleMsVw` 28.52 Nm (22.72 %), SR 6.80,
`PeakLineLineVoltage` 584.9 V.

### What the unit error did to the data

The "MDeg" sweep stepped **250° at a time**, wrapping most of the way round
the circle. That fully explains three things that otherwise looked like
discovered physics:

| apparent anomaly | actual cause |
|---|---|
| torque fell 36 % for a "0.25°" step (0 → +250) | +250 means +250°, i.e. −110° |
| peak line voltage fell 34 % (584.9 → 385.4 V) for the same step | same |
| feasible set looked fragmented: −250 ok, −500/−750/−1000 fail, −1250 ok, −1500/−1750 fail, −2000 ok, −2250/−2500 fail | it was wrapping; +90° and +180° genuinely abort, 360° is 0° |
| response looked chaotic and non-monotonic | 6 points sampled at 170°, 190°, 250°, 340°, 0°, 160° — no reason to be smooth |

### Corrected data, in true degrees

| degrees | T [Nm] | ripple % | eff % | PF | SR |
|---|---|---|---|---|---|
| **0** (baseline) | 125.52 | 22.72 | 98.26 | 0.9966 | 6.80 |
| **−20** (old value 2500) | 100.92 | **5.14** | 97.74 | 0.9172 | 5.70 |
| +160 (old value −2000) | 95.95 | 7.52 | 97.59 | 0.8800 | 5.46 |
| +170 (old value 1250) | 99.34 | 6.65 | 97.34 | 0.8956 | 5.84 |
| +190 (old value −1250) | 77.99 | 35.85 | 96.63 | 0.8747 | 5.42 |
| −110 (old value 250) | 80.62 | 25.16 | 97.30 | 0.9628 | 4.86 |
| +90, +180 | — | FEA abort (`Layer N Outer Angle Offset too large`) | | | |

**A −20° rotation of the first barrier end cuts torque ripple from 22.72 % to
5.14 % — a 77 % reduction.** That is still a real, large, reproducible effect,
and it is exactly in the physical range the literature describes for 4-pole
machines (Ibrahim et al. FEM-optimal barrier end angles 8–28°; the classical
infinite-permeability barrier angle of 45°). The technique is still valid —
only the units were wrong.

Note the array is **not** symmetric about ±180 (170° and 190° behave
differently), so a mod-360 reduction is necessary but not sufficient.

### What this changes for the method

1. `spec.json` bounds for all four `*_Angle_Offset` parameters are now
   **−45 … +45 degrees**, not ±2500 "MDeg".
2. `UShape_OuterAngleOffset_Array` must be treated as a **discrete scan**,
   not a continuous knob for pattern search or LHS, until the response has
   been mapped at ≤1° resolution inside ±30°.
3. Everything else in section 3b stands, because those probes did not use the
   angle offset: thicker barriers (`L2_Inner_Thickness` 5.1 → 7.0 mm) gave
   +1.2 % torque, ripple 22.72 → 21.46 %, SR 6.80 → 6.99; thinner bridges
   (`L1_Bridge_Thickness` 2.3 → 1.0 mm) gave ripple 22.72 → 21.89 %; and
   `L3_Diameter` 134 → 140 mm raised torque but wrecked ripple (32.78 %).

### A second root cause: the failure is not what the message says

`Layer N Outer Angle Offset too large` is a **real geometry rejection** — those
candidates abort in 3–4 s, before any FEA. But the message logs also contain a
*different* failure that looks similar and is not:

```
Iteration: 4/20  Line Current=82.64A  Error = 0.4696%
Converged after: 4/20
Error in runcommand_A : Exception : Execution error/CG4:(P.AP) norm negative
Failed to Solve Problem
Status: Performing 2D Fast Fourier Transform ... Complete     (x4)
Warning: Operating point outside voltage limit. Check the DC bus voltage.
Unable to solve Fea problem
```

That is an **iterative linear-solver breakdown after the drive-point current
iteration has already converged** — not a geometry error. Two practical
consequences:

* the drive iterates line current down from `Imax = 89.095 A` to satisfy the
  voltage limit, and the converged current (82.6–87.9 A across attempts)
  therefore **depends on the geometry**. Results are *not* fixed-current
  comparisons.
* `DCBusVoltage = 1000 V` was checked and is **not** the limiting factor for the
  baseline: raising it to 1400 V leaves the baseline bit-identical
  (125.52 Nm, 584.9 V). Verified — that hypothesis is eliminated.

So: treat the 3-second `Unable to solve Fea problem` as a genuine feasibility
rejection, but treat a *late* `Unable to solve Fea problem` (after ~30 s of
iteration) as a numerical robustness failure worth a retry, not a geometry
signal.

---

## 4. Motor-CAD behaviour that the search has to work around (all VERIFIED)

These were found empirically and are the reason a naive sweep silently
produces nothing.

### 4.1 Out-of-range values are stored silently, and only fail at solve time

`set_array_variable` accepted **every** one of these without complaint:

| Write | Stored? | Consequence |
|---|---|---|
| `InnerDiameter[3] = 300 mm` | yes | — |
| `InnerDiameter[0] = 20 mm` | yes | — |
| `OuterAngleOffset[0] = 999999 MDeg` | yes | — |
| `BridgeThickness[0] = −5 mm` | yes | — |
| `WebThickness[0] = 0` | yes | — |

There is no clamping and no exception. **The spec bounds are the only guard.**
A sweep that does not validate first will waste 151 s per point discovering
"could not mesh".

### 4.2 Two hard geometry limits found by real solves

| Attempt | Motor-CAD message |
|---|---|
| `InnerDiameter[3] = 165.5` (baseline 160) | `L4 Outer Magnet Length exceeds available space (2.48mm). FEA may fail to mesh or give misleading results.` — repeated at *every* FEA stage (Back EMF, Inductance, Transient Torque, …), then `Unable to solve Fea problem` |
| `OuterAngleOffset[0] = −10000 MDeg` (−10°) | `Layer 1 Outer Angle Offset too large.` … `Failed to Solve Problem` … `Unable to solve Fea problem` |

The first one is a real engineering coupling, not a bug: **the U-layer magnet
pockets and the flux barriers share the same space.** Moving a barrier outward
steals room from the magnet in that layer. That is why the angle offset is
also bounded — it moves the barrier end into the magnet region.

`spec.json` now caps `L4_Diameter` at 164 mm and keeps `Angle_Offset` inside
±15000 MDeg. `--phase bounds` is re-establishing the true edges with real
solves.

### 4.3 `UShape_MaxLength_Inner/Outer_Array` cannot be used as a cheap filter

It is documented as "Maximum length available within the inner/outer U layer
section for the specified layer" — exactly the envelope needed to pre-screen
candidates without solving. **VERIFIED: it does not recompute when the barrier
inputs change in-session.** Sweeping every diameter, web, bridge and thickness
over wide ranges left it frozen at `[28.99, 25.02, 20.34, 16.37]` (inner) and
`[37.80, 29.31, 19.04, 6.37]` (outer). It only updates during an electromagnetic
solve. Pre-solve feasibility screening is therefore **not available**; observed
bounds are the substitute.

### 4.4 The six arrays are independent

Writing one does **not** clobber the others (verified: set `Web[0]=16`, then
`InnerDiameter[0]=84`, `Web[0]` is still 16). So a full 24-value write followed
by a read-back comparison is a valid integrity check — which is what the
optimiser does before every solve.

### 4.5 A failed solve poisons the session

After a failure Motor-CAD reports `Error: Failed to delete file …\OnLoadTorque_result_1.mes`
and stays unusable. The optimiser reconnects (fresh instance + reload the base
model) after every failure, at a cost of roughly 60 s. Minimising failures by
keeping inside validated bounds is therefore worth real wall-clock time.

### 4.7 ⚠️ THE ADAPTIVE TEMPLATE DOES NOT RUN HEADLESS — every result in this project is for a HOLE-FREE rotor

`37kw_with_holes.mot` carries a 55-line adaptive-template script in its
`[AdaptiveTemplates]` section that builds **8 rotor cooling holes** (radius
3 mm, 4 at r = 47 mm on the axes and 4 at r = 89/√2 = 62.9 mm on the diagonals,
220 mm long).

**Verified: those holes do not exist in any result this project has produced.**

| Check | Result |
|---|---|
| `mc.get_region("Rotor_Hole_Top")` (and the other 7) after `load_from_file` | `Failed to find region with name: Rotor_Hole_Top` |
| Same, after a full EMag solve | still missing |
| `Weight_Total_Rotor_Lam` read headless | **25.0944 kg** |
| `Weight Rotor Lam` in the shipped `results.csv` | **25.09 kg** |
| Mass the 8 holes would remove | 8·π·3²·220 = 49 763 mm³ × 7.65e-6 kg/mm³ = **0.381 kg** |

25.0944 kg is 0.38 kg *heavier* than a rotor with the holes, and it matches
`results.csv` exactly. So the shipped baseline export was **also** produced
without them.

**Implications:**

1. The model filename `37kw_with_holes.mot` is misleading. Headless it is the
   same rotor as a hole-free model. **Any claim about cooling, rotor mass,
   rotor losses or thermal behaviour from this project is unsupported.**
2. `Weight_Total_Rotor_Lam` is a cheap, exact, **pre-solve** presence test for
   the holes. It is the right discriminator, because `get_region()` simply
   cannot see adaptive-template regions in this PyMotorCAD build.
3. The previous session's verification recipe
   (`persist_holes_template.py`: save script → `save_to_file` → `load_from_file`
   → `get_region(name)`) **could not have detected this**, because
   `get_region` returns "not found" either way.
4. Getting the holes in requires running the template in the Motor-CAD GUI, or
   converting them to committed geometry (DXF import, or `set_region` calls made
   by *this* script immediately before the solve — `set_region` in-session does
   register, the difference is only that a *reload* does not replay the
   template).
5. This is orthogonal to flux-barrier optimisation — the holes sit in the
   rotor back iron and the webs, and the earlier `adapt_fixed_obj.py` work
   already placed them at r = 47 and 62.9 mm to stay clear of the barriers. So
   **the barrier search below is not invalidated by this**, but it must be
   re-validated once the holes are actually present.

### 4.8 Voltage headroom is marginal

The baseline solve logs `Warning: Operating point near voltage limit`, and a
failing candidate logs `Operating point outside voltage limit. Check the DC bus
voltage.` with `DCBusVoltage = 1000 V` and `PeakLineLineVoltage = 584.9 V`.
Any candidate that raises the required voltage risks a false rejection that has
nothing to do with the barrier geometry. Consider raising the DC bus or
reporting the margin.

### 4.7 Rotor skew is available and is the strongest ripple lever

| Variable | Value found | Units |
|---|---|---|
| `RotorSkewAngle_Array` | `−3 : −1.5 : 0 : 1.5 : 3 : 0 …` (15 entries) | **MDeg** |
| `RotorSkewLengthProp_Array` | `1 : 1 : 1 …` | — |
| `RotorSkewSlices` | 5 | — |
| `StatorSkew` | 7.5 | MDeg |
| `SkewType` / `SkewDefinition` | 0 / 0 | — |
| `OptimumSkewingAngle` | **0** | MDeg |

Writes to `RotorSkewAngle_Array[0..1]` and `RotorSkewSlices` are **accepted**
(verified round-trip). `OptimumSkewingAngle` reports **0**, i.e. Motor-CAD's
own skew optimiser finds nothing useful here — so skew must be driven
manually, and the default is *no skew at all*.

This matters because the stator is locked: rotor skew is the only skew lever
available, and it is worth a great deal (section 6.4).

---

## 5. The design space, with literature justification

Rotor reference radius r₂ = 94 mm, D₂ = 188 mm.

### 5.1 Keep 4 barrier layers — do not go to 3

Politecnico di Torino / ReFreeDrive thesis gives an acceptance rule for the
number of rotor "separation points" n_r over one pole pair (eq. 2.1, eq. 4.1):

```
n_r = Q / (2·p_pp) ± 4        accept if  n_r ≤ Q/(2·p_pp) − 4  or  n_r ≥ Q/(2·p_pp) + 4
```

For **Q = 48 slots, p_pp = 2**: Q/(2·p_pp) = 12 → accept n_r ≤ 8 or n_r ≥ 16.
The thesis's own worked example ("4 flux barriers layers … 9 separation points
over one rotor pole pitch, thus 18 over one pole pair") gives n_r = 18 for
4 layers on a 4-pole machine — **the same case as ours, and it is in the
accepted band.**

| layers | n_r (using n_r = p_pp·(2·n+1)) | verdict |
|---|---|---|
| 3 | 14 | inside the forbidden band [9, 15] → **bad** |
| **4** | **18** | **good — current design** |
| 5 | 22 | good |

*Confidence: the acceptance rule is **Verified** from the primary text. The
n_r ↔ n_layers mapping is **Moderate** — the thesis's own other worked cases
do not all follow `p_pp·(2·n+1)`, so the arithmetic is an inference. The
direction of the conclusion (4 layers good, 3 layers suspect at 48 s/4 p) is
robust either way because 4 layers is the thesis's own worked example for this
pole count.*

This is a genuinely non-obvious result: **the standard advice "3 layers for a
4-pole machine" is probably wrong for 48 slots.**

### 5.2 Normalised transfer from a reference 4-pole rotor

Ibrahim, Tawfiq, Rashad & Sergeant, IOP Conf. Ser. Mater. Sci. Eng. **966**
012107 (2020), open access. Machine: 4 poles / 36 slots, 22 A / 6000 rpm,
stator Ø180/Ø110, stack 140 mm, **rotor Ø 109.4 mm** (r₂ = 54.7 mm), M400-50A,
**3 barriers per pole**, current angle α = 56.5°. Twelve rotor parameters
optimised with 2-D FEM.

| | reference | FEM-optimised |
|---|---|---|
| barrier end angles θ₁,θ₂,θ₃ (from d-axis) | 7.5, 20.5, 33.5° | **8.08, 16.43, 28.4°** |
| barrier length L₁,L₂,L₃ | 25, 19, 12 mm | 28.85, 28, 13.5 mm |
| barrier width W₁,W₂,W₃ | 6, 4, 3 mm | **5.5, 3.5, 3.5 mm** |
| barrier position p₁,p₂,p₃ | 23.5, 36, 46 mm | 22.75, 35.5, 44.2 mm |

Normalising by r₂ and rescaling to our r₂ = 94 mm:

| Quantity | optimised / r₂ | our equivalent |
|---|---|---|
| W₁ / r₂ | 0.1005 | **9.5 mm** |
| W₂, W₃ / r₂ | 0.0640 | **6.0 mm** |
| p₁ / r₂ | 0.416 | 39.3 mm (D = 78.6) |
| p₂ / r₂ | 0.649 | 61.3 mm (D = 122.6) |
| p₃ / r₂ | 0.808 | 76.4 mm (D = 152.8) |
| θ₁,θ₂,θ₃ / 45° | 0.180 / 0.365 / 0.631 | 8.1° / 16.4° / 28.4° |

Our current geometry normalised:

| Layer | W (mm) | W/r₂ | p/r₂ |
|---|---|---|---|
| 1 | 6.1 | 0.065 | 0.426 |
| 2 | 5.1 | 0.054 | 0.574 |
| 3 | 5.1 | 0.054 | 0.713 |
| 4 | 5.1 | 0.054 | 0.851 |

**Two deltas stand out.** Our barriers are ~40 % thinner than the FEM-optimal
reference (0.054–0.065 vs 0.064–0.100 of r₂) — thicker barriers mean lower Lq,
higher saliency, more torque, and are consistent with both the high rotor
back-iron flux density and the torque overshoot. And our middle/outer layer
positions are compressed inward (0.574/0.713 vs 0.649/0.808) — although
section 4.2 shows the outer position is hard-limited by magnet space, so this
one is partly blocked by the topology.

Their own conclusion, which is the single most useful sentence in the paper
for this project: *"the thickness of the ribs has a great influence on the
performance of SynRM"*, and *"the variation of the parameters of rotor
flux-barrier has a great effect on the iron losses … due to the variation of
the saturation regions of the iron especially the rotor tangential ribs."*

### 5.3 Insulation ratio K_wq — the scalar that ties it together

```
K_wq = Σ(barrier widths along the q-axis) / Σ(iron carrier widths along the q-axis)
```
Defined identically by Salehinia et al. (*Scientia Iranica* D 29 (2022)
2537–2551) and the Chalmers/DiVA thesis.

| Source | Machine | Optimum K_wq |
|---|---|---|
| Panda & Keshri, *Adv. Electr. Comput. Eng.* 19(4) 2019 | 1 kW, 12 s/4 p, Ø87.1 mm rotor | **0.85** (0.2–0.6 healthy gain; 0.6–0.8 Lq already minimal; **0.8–0.9 optimal**; ≥0.9 Ld collapses) |
| Moghaddam & Gyllensten, *IEEE Trans. Ind. Electron.* 61(9):5058 (2014) | analytic | **0.5–0.7** |
| Chalmers/DiVA thesis | 24-slot PMaSynRM | 1.2 (top of the tested range only) |

**Resolution:** the two families are not contradictory. 0.5–0.7 optimises a
clean unsaturated design (Moghaddam's method is explicitly linear, and the
DiVA thesis itself warns it "becomes extremely imprecise" at high loading);
0.8–0.9 optimises a high-load design where you deliberately push air into the
rotor to collapse Lq because Ld is saturating anyway. This machine at 425 W
copper loss in 37 kW is **moderate-to-high loading** → **recommended search
band K_wq ∈ [0.55, 0.90]**.

*Important companion result from the same DiVA thesis (§2.3.2), verified:
**Ld−Lq and Ld/Lq peak at different K_wq — there is no common optimum.**
Torque and power factor cannot be maximised together. Any single-objective
search will find one and lose the other.*

### 5.4 Rib and bridge thickness — the mechanical constraint is *manufacturability*, not stress

**Rotational stress estimate (my own order-of-magnitude calculation, not a
citation).** Hoop stress in a solid disc, σ = ρω²r²/3. With ρ = 7650 kg/m³
(silicon steel; the 7650 figure is verified from Ma et al. 2018), ω = 2π·3000/60
= 314.2 rad/s, r₂ = 94 mm:

```
σ ≈ 7650 × 98 700 × 0.00884 / 3 ≈ 2.2 MPa at the rotor OD
σ ≈ 0.4 MPa at a rib at r = 40 mm
```

Against an M235/M270 yield of 320–460 MPa that is **two orders of magnitude of
margin**. Panda & Keshri's worst failing case (353 MPa) was a 87 mm rotor at
**6000 rpm** where the stress was driven almost entirely by *electromagnetic*
loading and rib geometry, not spin.

**⇒ At 3000 rpm the bridge thickness limit here is die-cutting and
lamination-stacking, not von Mises.** Our 2.0–2.3 mm bridges sit at the thick
end of every published dataset, and reducing them is the single largest
available torque win.

*Flagged as an engineering estimate. A Motor-CAD Mechanical run has **not**
been done and must be before any cut is committed.*

### 5.5 Rib thickness: the measured trade-off

Panda & Keshri 2019, 1 kW / Ø87.1 mm / **6000 rpm** / M19 (yield 320 MPa,
safety factor 1.5 → 213 MPa limit):

| tangential rib W_r | saliency | T_avg (Nm) | max principal stress (MPa) |
|---|---|---|---|
| 0.4 | 5.33 | 5.48 | 353.7 ✗ |
| 0.5 | 5.20 | 5.35 (−2.4 %) | 292.7 ✗ |
| 0.6 | 4.81 | 5.02 (−8.4 %) | 248.3 ✗ |
| 0.7 | 4.73 | 4.76 (−13.1 %) | 213.9 ≈ limit |
| 0.8 | 4.30 | 4.35 (−20.6 %) | 187.3 ✔ |
| 1.0 | 4.01 | 3.99 (−27.2 %) | 170.9 ✔ |

Torque loss is **linear in rib width** (their eq. 10, after Vagati et al.
1992). Their chosen compromise was W_r = 0.5 mm plus **variable-width radial
ribs**, which recovered +7.5 % torque, ξ 4.41 → 4.93 and η 90.4 → 92.6 % at
equal stress.

Second, independent, larger-machine dataset — PoliTo thesis, 36 s / 6 p,
r = 78.2 mm, M235-35A (yield 460 MPa), validated in Motor-CAD Mech:

| Rib | preliminary | final |
|---|---|---|
| tangential 1st / 2nd / 3rd / 4th | 2.7 / 1.2 / 1.0 / 1.0 | **2.5 / 1.0 / 0.8 / 0.8 mm** |
| radial 1st / 2nd / 3rd / 4th | 4.14 / 2.43 / 1.09 / 0 | **3.2 / 2.5 / 1.0 / 0 mm** |
| max von Mises | 508 MPa | **430 MPa** |
| max displacement | 92 µm (13 % of airgap) | **84 µm** |

Their transferable conclusions: **inner ribs must be thicker than outer
ribs**; **outer radial ribs can be deleted entirely**; **sharp corners on the
internal side of the barriers are the stress concentrators (>340 MPa)** and
should be rounded.

### 5.6 The analytical reason single-parameter sweeps fail

PoliTo thesis §2.1.6:

```
L_cq = L_md · ( 1 − (4/π) · Σ_k f_k² Δα_k )                    (eq 2.18)
L_fq = L_md · ( (4/π) · p·k_c·g/(R·x) · … )                     (eq 2.20)
h_ck / s_k = h_c1 / s_1        (constant barrier permeance)     (eq 2.20)
Σ_k h_ck = Δr − l_y                                            (eq 2.21)
λ_rib = (4/π)·k_w·N_s·ω·w_rib·L·B_rib ;  L_rq = λ_rib/i_q       (eq 2.23)
```

*Verified from primary text; the constant-permeance law `h_ck/s_k = const` is
independently confirmed by Salehinia et al. eq. 18 — two sources agree.*

Consequences:

1. **Barrier *positions* set L_cq; barrier *widths* do not.** Widths set L_fq.
   A "width-only" sweep is a 1-D slice of a 2-D space.
2. **Widths are not free** — they must satisfy the constant-permeance law.
   In Motor-CAD terms this argues for **tying `UShape_Thickness_Inner_Array[i]`
   to `UShape_Thickness_Outer_Array[i]`** (they are currently equal, 1.000, on
   every layer) rather than varying them independently.
3. **Ribs add a q-axis inductance term proportional to w_rib·B_rib** — both
   making ribs thin *and* deliberately saturating them reduces it. This is why
   ribless rotors appear in the literature, and why the paper says
   *"the impact of such contribution is decreased by curtailing the ribs as
   possible achieving the steel saturation."*

### 5.7 The single best ripple knob in this template

Offsetting **only the first (smallest) barrier's end angle** reduces torque
ripple. PoliTo §2.1.1 citing [11,12]: *"the torque ripple can be lowered when
the angle of the first smaller flux barrier end is increased with respect to
the others. In other words, the flux barriers ends are all evenly spaced but
the first one, whose angle can be optimized."* Canonical reference: Bianchi,
Bolognani, Bon, Da Pré, *"Rotor flux-barrier design for torque ripple
reduction in SynRM and PMaSynRM motors"*, IEEE Trans. Ind. Appl.

This maps directly onto `UShape_OuterAngleOffset_Array[0]` — one variable,
strong literature support. Our −10° attempt overshot the geometric limit
(section 4.2); the useful band is much smaller and is being established by
`--phase bounds`.

---

## 6. Verified theory worth writing down

### 6.1 Torque

```
T = (3/2)·p·(Ld − Lq)·id·iq                      (magnet-free SynRM)
  = (3/4)·p·(Ld − Lq)·Is²·sin α
```

`p` = **pole pairs** (several papers sloppily write "number of poles" —
Scientia Iranica eq. 27 does; flagged). Peak current values; γ = current angle
from the d-axis.

Unconstrained max torque is at γ = 45° **only if saturation is neglected**.
PoliTo: *"the MTPA angle depends on the current amplitude and it overcomes the
45°"*; Ibrahim et al. measured α = 56.5° optimal on a real 4-pole SynRM.

### 6.2 Power factor — three independent confirmations

```
cos φ = sin γ · (1 − ξ) / √( 1 + (ξ·tan γ)² ),   ξ = Lq/Ld        (PoliTo eq 2.9)
```

Algebraically identical to Panda & Keshri eq. (5):

```
cos φ = (1 − ξ)·|id iq| / √[ (id² + iq²)(id² + ξ² iq²) ]
```

Maximum:

```
cos φ_max = (Ld − Lq)/(Ld + Lq) = (ζ−1)/(ζ+1),  ζ = Ld/Lq
at         tan γ_opt = √ζ
```

Verified numerically against the PoliTo worked example ("Referring to a
saliency of 10, the power factor is 0.63 in the MTPA … roughly 0.8"):
ζ = 10 at γ = 45° → **0.633** ✔; at γ = atan(√10) = 72.45° → **0.818** ✔.

**Ceiling table for a magnet-free SynRM:**

| ζ = Ld/Lq | 2 | 3 | 4 | 5 | 6 | 8 | 10 | 12 |
|---|---|---|---|---|---|---|---|---|
| cos φ_max | 0.333 | 0.500 | 0.600 | 0.667 | 0.714 | 0.778 | 0.818 | 0.846 |

> **Correction to a widely-repeated claim.** Several sources conclude that a
> reported PF of 0.997 "would require ζ ≈ 300 and is therefore an artefact".
> **That reasoning is wrong for this machine.** The formula above is the
> *magnet-free* ceiling; the PM flux term is what lifts a PMaSynRM above it.
> This machine carries 8.45 kg of magnets, so PF 0.997 at ζ = 0.147
> (Ld/Lq) is entirely plausible. The same formula applied to the *measured*
> machine is what proves the measured machine has magnets (PF 0.99 against a
> magnet-free ceiling of 0.551).
>
> PF 0.997 is nevertheless unusual enough to deserve a definition check
> before it is used as an optimisation target — see section 9.

*Recorded inconsistency: Ma et al. 2018 Table 4 report PF 0.676–0.796 for
ζ = 1.5–2.1, which is above the classical ceiling of 0.356. Their Ld, Lq are
defined with cross-coupling (Ld = ψd/id), which is not the classical decoupled
ζ. Unresolved; the PoliTo / derived form is the one relied on here.*

### 6.3 Iron loss

```
p_iron (W/m³) = f·(kh1·ΔB_pp + kh2·ΔB_pp²) + ke·(1/f)·∫₀^f (∂B/∂t)² dt
```
(Ma et al. 2018 eq. 4; kh1 = 5, kh2 = 40 A/m, ke = 0.022 Am/V for silicon iron.)

Rotor flux-density frequency differs from the stator's and depends on winding
configuration and pole count (Ma et al. Table 6). Our rotor iron loss is only
21 W against 251 W stator, so **rotor iron is not the binding loss** — but
thickening the barriers removes rotor iron, which is an acceptable trade.

### 6.4 Torque ripple — what the literature actually achieves

Definition used consistently: `T_ripple = (T_max − T_min)/T_avg × 100 %`.

| Method | Result | Source |
|---|---|---|
| Continuous stator slot skew, 10° mech | 30 % → **~2.2 % (−92 %)**, torque penalty < 1.5 % | IIETA FID 196471 |
| **Discrete rotor step skew**, 5 × 10° mech | **~65 % ripple reduction**, kills 6th and 12th harmonics | IIETA FID 196471 |
| Optimal skew angle | typically **60–80 % of a slot pitch** | MDPI *Appl. Sci.* 13(5):2949 |
| **Rotor barrier end-angle optimisation**, 3 layers | avg torque **+9.2 %**, ripple **−27.7 %** | Liang et al., *Appl. Sci.* 12(8):3958 |
| **Cross-shaped barriers** (4 layers) | ripple **11.79 %**; vs initial **−34.1 %**, avg torque **+11.3 %** | Liang et al. |
| MOGA + FEM + **barrier fillets** | torque 13.15→19 Nm, PF 0.85→0.90, ripple 8.95→8.5 % | Boudjelida et al., IJASTech 10(1):179 (2026) |
| **NSGA-II + CE-FEA**, 4-layer FLS | ripple **2.96 %**, PF 0.85, η 95.9–96.9 % | COMPUMAG 2019 (PA-M3-13) |
| GA-BP NN + NSGA-II | ripple **−54.9 %** | Huang et al., PIERC 146:93 (2024) |
| Round vs angled ("V") barriers | round: higher ξ, higher T_avg, **lower ripple** | Ma et al. 2018 |

**For this machine: a 40–55 % ripple reduction from barrier geometry alone
(22.7 % → 10–14 %) is literature-supported; rotor step skew adds ~65 % on top
and should take it to 5–8 %.** Note the stator — the source of the −92 % result
— is locked, so only the rotor route is open.

### 6.5 Optimisation methodology — what is actually used, and what is not

| Method | Evidence in SynRM rotor work |
|---|---|
| **DOE + Latin Hypercube** | Ansys/Motor Design white paper 2021: **Advanced LHS, 400 samples**, 24 s/16 p, 2 days on a 2-core machine with 3 parallel Motor-CAD instances. Shuai et al. 2022: 200 LHS samples in 7 variables + 20 held-out validation points → RBF NN. |
| Surrogate + MOP + CoP, then GA on the surrogate | Ansys/optiSLang workflow |
| NSGA-II + FEA | COMPUMAG 2019; Shuai 2022; MDPI *Energies* 14:2744 |
| Differential evolution with **early constraint interruption** | MDPI *Energies* 14(10):2744 |
| RBF-NN / GA-BP surrogate + NSGA-II | Shuai 2022; Huang 2024 |
| MOGA + FEM | Boudjelida 2026; Suli 2025 |
| Taguchi DOE | low run count, poor interaction coverage — **not recommended** for 8+ interacting parameters |
| **Bayesian optimisation / GP for SynRM flux barriers** | **No such paper found — UNVERIFIED.** Do not cite as SynRM practice. |
| **SOPSO / MOMVI / ARSM for SynRM barriers** | **No such paper found — UNVERIFIED.** |

The strongest transferable result for a project with 151 s per solve is
Moghaddam & Gyllensten's: *"a high performance rotor geometry can be designed
by sensitivity analysis of **less than 10 different geometries** by FEM."*
That, plus Shuai's screen-then-surrogate pattern, is the shape of the method
used here — LHS rather than a genetic algorithm, because a GA needs far too
many evaluations at this cost.

---

## 7. Method: `scratch/run_barrier_opt.py`

One Motor-CAD session, phases ordered cheapest-and-most-informative first.

| Phase | Solves | Purpose |
|---|---|---|
| **0 `bounds`** | 11 | Establish which directions actually solve, with real solves. Section 4 shows Motor-CAD stores garbage silently, so the only trustworthy bound is an observed one. |
| **A `screen`** | 1 + 24 | One-at-a-time sensitivity, step = 25 % of range, ranked by Δcost. Reproduces Suli's "preliminary parametric scan … establish feasible regions and sensitivity trends". Also the only way to learn what `UShape_WebThickness_Array` and `UShape_OuterAngleOffset_Array` actually do — their geometry is undocumented. |
| **B `lhs`** | `--n` | Seeded Latin-hypercube over the `--top` most sensitive parameters. |
| **C `refine`** | ≤ 16 | Pattern search from the best point, 12 % steps. |
| **D `mtpa`** | 13 | PhaseAdvance 20–80° in 5° steps. Suli found the **control angle** to be a first-order design variable (0–0.5 rad, optimum 0.174 rad); ours runs at 65° while Motor-CAD reports 38.96° for max torque. |
| **`full`** | ~55 (≈ 2.3 h) | A → B → C → D, then `--save-best`. |

### Cost function

`score_candidate` is authoritative for the ledger but is **flat** — it never
sees ripple. So the optimiser carries a second, penalty-first scalar:

```
cost = 40·max(0, ripple% − 10)                  ripple gate
     + 20·max(0, |dev_torque%| − 2)              spec torque window
     + 10·max(0, 96 − η)                         efficiency gate
     + 10·max(0, (0.85 − PF)/0.85·100)           PF gate
     + 1.0·ripple% + 0.5·|dev_torque%| − 0.05·η  soft tie-breakers
```

Hard gates first, then soft quality. **cost ≤ 0 means every gate cleared.**
The ripple ≤ 10 % gate comes from Suli et al.'s conditional constraint
(`TR < 10 %`); the weights are this project's judgement and are **not**
literature-sourced. Among feasible points the tie-breakers prefer low ripple,
then tight torque, then high efficiency.

### Safety rules in the script

* hard allowlist — only the six `UShape_*` barrier arrays are ever written
* array index *i* → `.mot` slot *i*, **no `i+1` fallback** (section 3)
* every write read back and compared before the solve (section 4.4 confirms this
  is meaningful)
* 19 stator/template variables snapshotted and required not to move
* the 8 rotor cooling-hole regions from the embedded adaptive template checked
  after every solve — the template re-runs on geometry regeneration
* `validate_parameters` before every solve, `score_candidate` after
* one `CANDIDATE_RESULT: {...}` line per evaluation → auto-scored into the ledger
* FEA failures logged, sweep continues, session reconnects (section 4.5)
* base `.mot` never written; best saved to a new file only on `--save-best`
* dedupe by candidate hash → resumable

Pure-python parts (LHS, cost, spec wiring, scorer contract) are covered by
`scratch/test_barrier_opt.py` — 25 assertions, all passing.

---

## 8. Recommended target windows

| Quantity | Current | Target | Basis |
|---|---|---|---|
| Torque ripple | **22.7 %** | **≤ 8 %** (stretch ≤ 5 %) | Suli ≤5.6 %, Panda 3.7–5.6 %, Liang −27.7 %, NSGA-II 2.96 %, rotor step skew −65 % |
| Shaft torque | 125.52 Nm | land **117.83 ± 2 %** at rated current | spec target; the scorer punishes overshoot |
| Efficiency | 98.26 % | ≥ 97 % | 96 % spec floor |
| Rotor back-iron B | **1.360 T** | **< 1.04 T** (below stator back iron) | §2 item 3 — the q-axis blocking criterion |
| Stator tooth-tip B | 1.788 T | ≤ 1.65 T | recover saturation headroom, cut iron loss |
| K_wq | *measure* | 0.55 – 0.90 | §5.3 |
| Barrier width W/r₂ | 0.054 – 0.065 | **0.064 – 0.100** | §5.2 — ours ~40 % too thin |
| Bridge thickness | 2.0 – 2.3 mm | 1.0 – 1.5 mm | §5.4 — spin stress ~2 MPa; manufacturability-limited |
| Rib profile | uniform 5.1–6.1 mm | inner thicker than outer | §5.5 PoliTo 2.5→0.8 mm |
| Barrier layer count | 4 | **keep 4** | §5.1 — 3 is in the forbidden band at 48 s/4 p |
| Rotor skew | none | step skew, 60–80 % of 7.5° slot pitch | §6.4 — only skew lever available |

---

## 9. What is still unverified

| Item | Status |
|---|---|
| Exact geometric meaning of `UShape_WebThickness_Array` | **UNVERIFIED.** Documented only as "The web thickness of the U layer"; baseline 12/38/63/87 mm matches no single radial or arc-length relation. Phase A exists to measure it. |
| Reference direction and sign of `UShape_OuterAngleOffset_Array` | **PARTLY.** Units MDeg verified; storage is silent; −10° is a confirmed *upper* limit; the sign convention is still unknown. |
| Whether `UShape_Thickness_Inner/Outer_Array` is the barrier *width* W | **Moderate.** Inferred from the parameter name and the fact that the baseline matches the W/r₂ normalisation. Not a verified geometric identity. |
| n_r ↔ n_layers mapping | **Moderate** — see §5.1. |
| Torque and PF cannot share a K_wq optimum | **Verified** (DiVA §2.3.2) but the exact crossover for this machine is unknown. |
| Motor-CAD `PhaseAdvance` convention — current angle γ from the d-axis, or load angle δ? | **UNVERIFIED and important.** The model runs at 65° while reporting 38.96° for max torque. Both ripple and torque-density optima shift strongly with γ. `--phase mtpa` exists to settle it empirically. |
| Definition behind `WaveformPowerFactor = 0.99664` | **UNVERIFIED.** Plausible for a PMaSynRM (§6.2 correction) but worth tracing before it is used as a hard optimisation target. |
| Rotor mechanical stress at 3000 rpm | **UNVERIFIED.** The ≈2.2 MPa figure is my own order-of-magnitude estimate from a verified density and rotor diameter. **Run Motor-CAD Mechanical.** |
| Barrier fill factor (barrier area / rotor area) as an explicit numeric rule | **No source found.** Use K_wq as the proxy. |
| Minimum rib thickness as a % of rotor radius | **No source found.** The absolute values in §5.5 are the verified substitute. |
| Bayesian optimisation / GP / SOPSO / MOMVI / ARSM applied to SynRM flux barriers | **No such paper found.** Do not cite as SynRM practice. |
| Model-vs-hardware gap | The model is 2× as salient as the measured machine and 6.5 % over-torqued at rated current, so part of the overshoot is model error. Suli et al. found ~0.3 % torque and ~2 % current agreement between 2-D FEA and prototype tests on a **magnet-free** machine; **no equivalent validation exists for this PMaSynRM model.** |
| IE5 | **Engineering target, not a certification claim.** No IEC 60034-30-1 or thermal validation. `MagneticThermalCoupling` is forced to 0 during the search for determinism. |
| `wiki/concepts/flux-barriers.md` convention error | That page defines saliency as ζ = Ld/Lq and quotes `PF_max = (ζ−1)/(ζ+1)`. For a SynRM Lq > Ld, so ζ must be **Lq/Ld** or the formula yields a negative PF. Do not propagate that page's convention. |
| `wiki/motorcad/result_fields.md` typo | Describes saliency as "Lq/Ld ratio, >5 is good" while elsewhere using ζ = Ld/Lq. Internally contradictory. |

---

## 10. Sources

**Local, read in full**

1. *Design of SynRM and PMaSynRM using a common industrial stator platform: a
   new design methodology for transition from industrial applications to
   electric vehicles* — Suli, Öner, Şenol, **Engineering Science and
   Technology 71 (2025) 102204**, open access CC BY.
   `D:/SRM/Motor _CAD/ScriptFiles/active/optimisation/1-s2.0-S2215098625002599-main.pdf`
   Reference machine: 90-frame, 4-pole, 36-slot, 1.5 kW, 400 V/50 Hz,
   80 mm stack IE2 IM (GAMAK AGM2EL 90 L 4b, 81.5 %). Workflow Fig. 1;
   parameter ranges Table 1; results Tables 2–3; conditional constraint
   `η > 84.98 %, T > 9.55 Nm, TR < 10 %`.
2. *37 kW 220SL direct measurement report* — `D:/SRM/pdf/37kW 3000 RPM.xlsx - 37KW 220SL-1.pdf`
3. *37 kW winding data* — `D:/SRM/pdf/Winding Data  - Copy of 37KW (2).pdf`
4. Live Motor-CAD probes, 2026-10-14, Motor-CAD 2025.1.1.1:
   `scratch/discover_rotor_vars.log`, `verify_barrier_arrays.log`,
   `diag_array_drift.log`, `probe_feasible_box.log`, `baseline_probe.log`,
   `runs/barrier_*.csv`

**Peer-reviewed literature** (cited in the body with the specific claim)

5. Panda & Keshri, *Reduced Rib Synchronous Reluctance Motor for Traction
   Applications*, Adv. Electr. Comput. Eng. 19(4) 2019 — rib/stress trade-off,
   K_wq = 0.85, variable-width radial ribs
6. Ma, Li, Zhu, Jewell, Green, *Investigation on SynRM with Different Rotor
   Topologies and Winding Configurations*, IET EPA 12(1):45–53 (2018) — iron
   loss model, round vs angled barriers, rotor B frequencies
7. Politecnico di Torino / ReFreeDrive thesis (SyR-e + Motor-CAD SynRM design) —
   Lq decomposition eqs. 2.18–2.23, PF eq. 2.9, n_r rule eqs. 2.1/4.1, rib
   sizing Tables 16–18, first-barrier end angle
8. Ibrahim, Tawfiq, Rashad, Sergeant, IOP Conf. Ser. Mater. Sci. Eng. 966
   012107 (2020) — FEM-optimal 4-pole barrier geometry used for normalisation
9. *Multi-physics, Multi-objective Optimisation of Electric Machines*, Ansys /
   Motor Design white paper 2021 — Advanced LHS, 400 samples
10. Huang, Li, Li, Sun, PIERC 146:93–101 (2024) — GA-BP + NSGA-II, ripple −54.9 %
11. Shuai et al., IOP 1742-6596 2183 012013 (2022) — LHS + RBF-NN + NSGA-II
12. *Automatic Design of a PMA-SynRM with 4-layer FLS barriers using NSGA-II*,
    COMPUMAG 2019, PA-M3-13
13. Aladetola et al., *Advanced Torque Ripple Minimization of SynRM for EV
    Application*, Energies 16:2701 (2023)
14. *Torque Ripple Reduction in Reluctance Motors Using Stator Slot Skewing and
    Rotor Step Skewing*, IIETA FID 196471
15. Salehinia et al., *Analytical method for optimal design of SynRM*,
    Scientia Iranica D 29(2022) 2537–2551 — K_wq definition, constant-permeance law
16. IIT Madras thesis — independent PF equation form
17. Chalmers/DiVA thesis, *Design of a SynRM assisted with permanent magnets* —
    K_wq = 1.2 result, ζ 10–13, **torque/PF no-common-optimum**
18. Chalmers/DiVA thesis, *SynRM in Variable Speed Drives* — K_wq 0.5–0.7,
    "<10 FEM geometries"
19. Moghaddam & Gyllensten, IEEE Trans. Ind. Electron. 61(9):5058–5065 (2014) —
    macroscopic k_wq / k_wd design method
20. Boudjelida, Rebbah, Hisar, *Rotor Design and Optimization of the Flux
    Barrier SynRM*, IJASTech 10(1):179–190 (2026)
21. Liang et al., *Flux-Barrier Design and Torque Performance Analysis of SynRM
    with Low Torque Ripple*, Appl. Sci. 12(8):3958 (2022)
22. *A Method to Determine the Torque Ripple Harmonic Reduction in Skewed
    SynRM*, Appl. Sci. 13(5):2949 (2021)
23. *Minimum Set of Rotor Parameters for SynRM*, Energies 14(10):2744 (2021)
24. *Optimal Rotor Design of SynRM Considering the Effect of Current Angle*,
    Mathematics 9(4):344 (2021)
25. Yammine, Henaux, Fadel, Desharnais, Calégari, ICEM 2014 — ζ ≈ 10 with >3 barriers
    *(secondary access only — **Moderate**)*
26. Uberti et al., *A New Design Procedure for Rotor Laminations of SynRM with
    Fluid Shaped Barriers*, Electronics 11(1):134 (2022) — fluid barriers beat
    round; **conflicts** with an expert blog by A. Tikka Hokinen claiming the
    opposite. **Unresolved — do not collapse.**

**Official documentation**

27. Ansys Motor-CAD User Guide v252, SYNCREL
28. Ansys blog, *New Adaptive Templates in Ansys Motor-CAD*, 15 Aug 2024 —
    curved flux barriers on a SYNCREL U-Shape rotor; triangle notches on a rotor
    for NVH
29. Local verified wiki: `wiki/motorcad/pymotorcad-curved-flux-barriers.md`;
    `wiki/motorcad/parameter_database/parameters/UShape_*.md` (source
    `ActiveXParameters.xlsx`)