---
type: motorcad_reference
title: Motor-CAD UShape Flux-Barrier Arrays (Interior_UShape rotor)
aliases: [ushape-barrier-arrays, rotor-flux-barrier-variables, L1_Diameter]
tags: [motorcad, synrm, pmasynrm, flux-barriers, rotor, variables]
motor_types: [synrm, pmasynrm]
topics: [barrier-geometry, rotor, motorcad-mapping]
related_pages: [rotor-barrier-design, flux-barriers, rotor-bridge-design, saliency-ratio]
source_files:
  - D:/SRM/Agent/workspace/projects/37kw/models/37kw_with_holes.mot
  - D:/SRM/Agent/workspace/wiki/raw/ActiveXParameters.xlsx
related_projects: [37kw]
confidence: verified
verified_on: "2026-10-14, Ansys Motor-CAD 2025.1.1.1, PyMotorCAD"
---

# Motor-CAD UShape Flux-Barrier Arrays

## Summary

Rotor flux-barrier geometry in Motor-CAD's **Interior U-shape** rotor template is
NOT exposed as flat scalars named `L1_Diameter` / `L1_Bridge_Thickness` / … .
It is exposed as **six array variables** with one entry per barrier layer,
reachable only through `MotorCAD.set_array_variable(name, index, value)` and
`MotorCAD.get_array_variable(name, index)`.

Confidence: **Verified** — confirmed by live `get_array_variable` /
`set_array_variable` round-trip against `37kw_with_holes.mot`
(Motor-CAD 2025.1.1.1). Reproduce with
`projects/37kw/scratch/verify_barrier_arrays.py`.

## The six barrier arrays

| Motor-CAD array variable | Meaning (verbatim from Motor-CAD) | Units | i/p | Default |
|---|---|---|---|---|
| `UShape_InnerDiameter_Array` | "The inner diameter of the U layer" | mm | i/p | -1 |
| `UShape_WebThickness_Array` | "The web thickness of the U layer" | mm | i/p | 2 |
| `UShape_BridgeThickness_Array` | "The bridge thickness of the U layer" | mm | i/p | 2 |
| `UShape_Thickness_Inner_Array` | "The inner thickness of the U Layer" | mm | i/p | 4 |
| `UShape_Thickness_Outer_Array` | "The outer thickness of the U Layer" | mm | i/p | 4 |
| `UShape_OuterAngleOffset_Array` | "The offset angle of the outer U Layer" | **degrees** ⚠ see below | i/p | 0 |

Supporting barrier arrays (also present, defaults 0 on the 37 kW model):

| Variable | Meaning | Units |
|---|---|---|
| `UShape_CentrePost_Array` | thickness of the U layer centre post | mm |
| `UShape_Post_Inner_Array` | thickness of the inner post | mm |
| `UShape_Post_Outer_Array` | thickness of the outer post | mm |
| `UShape_Post_Inner_Offset` | offset of the inner post from the layer bend | mm |
| `UShape_Post_Outer_Offset` | offset of the outer post from the layer bend | mm |
| `UShape_MagnetSegments_Inner_Array` | number of inner magnet segments (integer) | — |
| `UShape_MagnetSegments_Outer_Array` | number of outer magnet segments (integer) | — |

Read-only feasibility outputs (`o/p`):

| Variable | Meaning | Units |
|---|---|---|
| `UShape_MaxLength_Inner_Array` | "Maxiumum length available within the inner U layer section for the specified layer" | mm |
| `UShape_MaxLength_Outer_Array` | "Maxiumum length available within the outer U layer section for the specified layer" | mm |

> On `37kw_with_holes.mot` the `MaxLength_*` outputs are numerically identical to
> the companion `UMagnet_Length_Inner_Array` / `UMagnet_Length_Outer_Array`
> (inner `[28.988, 25.018, 20.340, 16.369]`, outer `[37.803, 29.307, 19.042, 6.366]`).
> **This is not because one is derived from the other** — it is because the
> baseline magnets are built to fill 99.78–99.99 % of the space. See
> *PM length ↔ barrier coupling* below.
>
> ⚠ **`MaxLength_*` is a POST-SOLVE readout — live, but one step behind.**
>
> - It does **not** update when a barrier array is written. A full sweep of
>   `UShape_InnerDiameter_Array[0]` from 74 → 90 mm printed identical
>   `maxIn`/`maxOut` on every row (`scratch/probe_feasible_box.log`, 2026-10-14).
> - It **does** update once the new geometry has been solved. On the v17 run
>   (2026-10-20) the readout tracked every candidate's diameters and matched the
>   independently predicted envelope to **0.001 mm** — e.g. L4 inner at
>   `D = 152.0 mm` read `12.369 mm`, predicted `16.3692 + 0.5·(152 − 160) =
>   12.3692 mm`.
>
> So it is useless as a **pre-solve** feasibility filter, and valuable as a
> **post-solve check** on the envelope model. (An earlier version of this page
> called it flatly "stale"; that was an over-read of the first experiment, where
> the geometry had not changed so there was nothing for it to update to.)
> Confidence: **Verified**.

## PM length ↔ barrier coupling (VERIFIED 2026-10-20)

On `BPM_Rotor = Interior_UShape` the permanent magnet sits in the **same cleared
space** as the flux barrier. The magnet *radial thickness* is therefore not an
independent input — it follows `UShape_Thickness_Inner_Array` /
`UShape_Thickness_Outer_Array` because `UMagnet{Inner,Outer}_Clearance{I,O}_Array`
are all 0 on this model. Only the magnet **length** is an independent input, and
it does **not** follow the barrier on its own.

### What goes wrong if you leave it fixed

Changing a barrier and leaving `UMagnet_Length_*_Array` alone produces, at solve
time (never at `set_array_variable` time — the value is accepted happily):

```
L2 Outer Magnet Length exceeds available space (25.06mm).
L4 Outer Magnet Length exceeds available space (2.48mm).
```

Both observed on this project. They are the origin of the "L2 ≤ 110 mm,
L4 ≤ 164 mm" hard caps that were carried in `spec.json` / the optimiser.

### Envelope as a function of the layer geometry

The number in brackets is the **space actually available**, and it is a plane in
the layer's **diameter and web thickness** — not a function of the diameter
alone. The two faces move in opposite directions and are bounded by different
things: the outer arm runs into the rotor OD, while the inner arm moves away
from the shaft and is eaten by the centre post.

```
envelope_inner_i ≈ env_inner_0_i + 0.5    · (D − D0) − 0.70711 · (W − W0)
envelope_outer_i ≈ env_outer_0_i − 0.70711 · (D − D0) + b_i     · (W − W0)
```

Least-squares fit to 15 solved candidates, measured against Motor-CAD's own
post-solve `UShape_MaxLength_*` readout:

| face | ∂/∂D | ∂/∂W | max residual |
|---|---|---|---|
| inner L1 | +0.5000 | **−0.7072** | 0.0005 mm |
| inner L2 | +0.5000 | **−0.7071** | 0.0005 mm |
| inner L3 | +0.5000 | **−0.7071** | 0.0003 mm |
| inner L4 | +0.5000 | **−0.7071** | 0.0003 mm |
| outer L1 | −0.7071 | +0.4249 | 0.0005 mm |
| outer L2 | −0.7064 | +0.3496 | 0.0259 mm |
| outer L3 | −0.7064 | +0.2683 | 0.0237 mm |
| outer L4 | −0.7071 | +0.1774 | 0.2068 mm |

The inner web coefficient landing on **−√2/2** — the same magnitude as the outer
diameter coefficient — is what makes this look like geometry rather than curve
fitting. The outer web coefficients rest on only three candidates each and should
be treated as weakly determined.

> ⚠ **Two traps, both hit for real on this project (2026-10-20).**
>
> 1. **Using the outer diameter slope for the inner magnets is wrong.** It
>    over-predicts the inner pocket by up to 4.0 mm and aborts every candidate
>    with `L<n> Inner Magnet Length exceeds available space`. The inner slope is
>    `+1/2`, not `−√2/2` — different magnitude *and* opposite sign.
> 2. **Ignoring the web is silent, not loud.** A diameter-only model mis-sizes
>    every candidate whose centre post moves, and those solves *succeed* with
>    magnets longer than their pockets (`L1 inner 33.437 mm in a 29.203 mm
>    pocket`). Nothing errors; the design is simply not the one you asked for.
>
> Confidence: **Verified for diameter and web** (residuals above). **Not
> modelled at all:** layer angle offsets and barrier thickness, which also move
> the pocket. Hence the recipe below ends with a measured check, not with the
> formula.

The abort message is what makes this measurable: it reports the space that is
genuinely there, so each abort is a data point rather than a dead end.

### The ratio variables are inert

`RatioArray_UMagnetInnerLength` / `RatioArray_UMagnetOuterLength` are documented
as `(Length − Minimum)/(Maximum − Minimum)` and typed `i/p`, which suggests they
could drive the length automatically. **They cannot.** On this model they read
`0.6` for every layer (a template default, not the computed ratio), writing 0.30
does not change `UMagnet_Length_*_Array`, and the readback stays 0.6. Verified
2026-10-20, `scratch/probe_v17.log` §D. Do not use them.

### Parameter names — get the right ones

Three different "magnet length" quantities exist and only one of them is the arm
length that must track the barrier:

| Variable | What it is | Value here |
|---|---|---|
| `Magnet_Length` | **axial** stack length of the magnet | 220 mm (= stack) |
| `UMagnet_Length_Inner_Array` / `UMagnet_Length_Outer_Array` | **arm** length of the inner / outer magnet of each U layer, one entry per layer, `mm`, `double`, `i/p`, default `-1` | `[28.98, 25.00, 20.30, 16.36]` / `[37.80, 29.30, 19.00, 6.36]` |
| `UShape_MaxLength_Inner_Array` / `_Outer_Array` | envelope the arm has to fit in, `o/p` | see below |

The array writes go through `set_array_variable(name, i, value)` (scalars only —
`set_variable` will not take an array), and index `i = 0..3` is L1…L4.

### Working recipe

1. Derive the magnet length from the layer geometry each time the barrier moves,
   keeping the baseline fill fraction (`length/envelope` = 0.9978–0.9999 here),
   so a candidate at the baseline geometry reproduces the baseline magnet
   exactly.
2. Predict each envelope with both terms — the diameter slope **and** the web
   slope, with **+1/2 / −√2/2** for the inner face and **−√2/2 / b_i** for the
   outer face. They do not share a slope or a sign.
3. **Never trust the prediction alone.** After the solve, read
   `UShape_MaxLength_*`, and wherever a magnet is longer than its pocket (or
   more than ~0.1 mm from filling it), re-size the magnet to `fill × measured`
   and re-solve. That is the only step that also covers the parameters this
   model does not describe — angle offsets and barrier thickness.
4. On a hard abort, parse the available space out of the error text
   (`L(\d) (Inner|Outer) … (\d+\.\d+mm)`) and shorten that magnet to fit, then
   re-solve. The abort path and the measured check together mean the constraint
   can never be violated, only satisfied slightly more conservatively.

Implemented in `workspace/projects/37kw/scratch/optimize_37kw_v17.py`
(`magnet_lengths()`, `magnet_recovery()`).

### Related

- [[motorcad/ushape-flux-barrier-arrays]]
- [[motorcad/bearing_loss_37kw]]
- `workspace/projects/37kw/scratch/probe_v17.py`, `probe_v17b.py`, `probe_v17c.py`,
  `probe_v17d.py`, `smoke_v17.py`


## Index convention — PROVEN

`get_array_variable(name, i)` returns exactly the value stored at `[i]` in the
`.mot` text. Verified on `37kw_with_holes.mot`:

```
UShape_InnerDiameter_Array   [80.0, 108.0, 134.0, 160.0, 78.0, 90.0]   (.mot text identical)
UShape_WebThickness_Array    [12.0,  38.0,  63.0,  87.0,  50.0, 62.0]
UShape_BridgeThickness_Array [2.3, 2.0, 2.0, 2.0, 2.0, 2.0]
UShape_Thickness_Inner_Array [6.1, 5.1, 5.1, 5.1, 4.0, 4.0]
UShape_Thickness_Outer_Array [6.1, 5.1, 5.1, 5.1, 4.0, 4.0]
UShape_OuterAngleOffset_Array[0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
```

Indices **0..3 are the active layers L1..L4** (L1 = innermost, L4 = outermost).
Indices **4 and 5 are stale default slots** — on this model they hold
`InnerDiameter = 78, 90`, which would break the monotone
`shaft < L1 < L2 < L3 < L4 < rotor_OD` ordering rule.

> **DO NOT USE the "try index `i`, fall back to `i+1`" pattern** that appears in
> `optilib/cad/arrays.py`, `active/optimisation/optimize_synrm_v14.py` and
> `active/optimisation/optimize_synrm_paper.py`. On this model that fallback would
> write the innermost barrier into slot 1 and corrupt the rotor. Write index `i` only.

## Variables that DO NOT exist

Verified absent from the Motor-CAD parameter database **and** from the live
model (`mc.get_variable` → `Could not find …`):

`L1_Diameter`, `L1_Bridge_Thickness`, `L1_Web_Thickness`,
`L1_Outer_Angle_Offset`, `L1_Outer_Thickness`, `L1_Inner_Thickness`,
`L2_*`, `L3_*`, `Barrier_Layers`, `Barrier_Thickness`, `RotorType_Str`,
`Sync_Rotor`, `Rotor_Type`, `WireDiameter`, `Copper_Slot_Fill`,
`MagnetEmbed_Depth`.

`L{n}_Diameter`, `L{n}_Bridge_Thickness`, `L{n}_Web_Thickness`,
`L{n}_Angle_Offset`, `L{n}_Outer_Thickness`, `L{n}_Inner_Thickness` are
**optilib / project-spec flat keys**, not Motor-CAD variable names. They are
mapped to the arrays above by the project's own optimiser script.

## ⚠ `UShape_OuterAngleOffset_Array` is in DEGREES, not MDeg

The Motor-CAD ActiveX parameter sheet lists this variable's unit as **MDeg**
(millidegrees). **That label is wrong.** It is plain **degrees**, and it wraps
mod 360.

### Proof (verified, clean session per case)

Setting the array to `0`, `360`, `720`, `1800` and `3600` on
`37kw_with_holes.mot` gives **bit-identical** results every time:

| ShaftTorque | OutputPower | MotorEfficiency | WaveformPowerFactor | TorqueRippleMsVw | SR | PeakLineLineVoltage |
|---|---|---|---|---|---|---|
| 125.52 Nm | 39.43 kW | 98.26 % | 0.99664 | 28.52 Nm (22.72 %) | 6.80 | 584.9 V |

Reproduce: `projects/37kw/scratch/diag_angle_units.py`.

### Why this matters more than it looks

A sweep run at "MDeg" steps of 250 was in fact stepping **250 degrees** — i.e.
wrapping most of the way round the circle. The consequences were:

* torque appeared to fall 36 % for a "0.25° step"
* peak line voltage appeared to fall 34 % (584.9 V → 385.4 V) for the same step
* the feasible set looked fragmented (90° and 180° fail, 360° works) when in
  fact 360° *is* 0°
* the response looked chaotic and non-monotonic

Everything of this kind is explained by the unit error. **Use degrees, and
restrict the array to roughly ±45°** — outside that the barrier end crosses a
neighbour and the FEA aborts with `Layer N Outer Angle Offset too large`.

### Corrected reading of the earlier data

| Old "mdeg" value | True degrees | T [Nm] | ripple % | eff % | PF | SR |
|---|---|---|---|---|---|---|
| 360 / 720 / 1800 / 3600 | **0** | 125.52 | 22.72 | 98.26 | 0.9966 | 6.80 |
| 2500 | **−20** | 100.92 | **5.14** | 97.74 | 0.9172 | 5.70 |
| −2000 | **+160** | 95.95 | 7.52 | 97.59 | 0.8800 | 5.46 |
| 1250 | +170 | 99.34 | 6.65 | 97.34 | 0.8956 | 5.84 |
| −1250 | +190 | 77.99 | 35.85 | 96.63 | 0.8747 | 5.42 |
| 250 | +250 (≡ −110) | 80.62 | 25.16 | 97.30 | 0.9628 | 4.86 |
| 90, 180 | +90, +180 | — | FEA abort | | | |

Note the array is **not** symmetric about ±180 (170° and 190° behave
differently), so a plain mod-360 reduction is necessary but not sufficient.

**Best ripple points so far, in true degrees:** **−20° → 5.14 %** and
+160° → 7.52 %, against 22.72 % at 0°.

## Verified Motor-CAD result variable names (synch reluctance context)

Confirmed live on Motor-CAD 2025.1.1.1 with
`BPM_Rotor=13 (Interior_UShape)`, `Magnet_Layers=4`:

| Metric | Working name | Units | Notes |
|---|---|---|---|
| Shaft torque | `ShaftTorque` | Nm | |
| Input / output power | `InputPower`, `OutputPower` | W | |
| Efficiency | `MotorEfficiency` | % | |
| Power factor | `WaveformPowerFactor` | — | fall back `PhasorPowerFactor`, then `PowerFactor` |
| Torque ripple | `TorqueRippleMsVw` | **Nm** | peak-to-peak, not % |
| d/q inductance | `InductanceLoad_D`, `InductanceLoad_Q` | **H** | ×1000 for mH |
| Load angle | `PhasorLoadAngle` | deg | |
| Copper loss | `ConductorLoss` | W | fall back `StatorCopperLossAC` |
| Iron loss | `StatorIronLoss_Total`, `RotorIronLoss_Total` | W | |
| Cogging period | `CoggingPeriod` | mDeg | |
| Terminal voltage | `PeakLineLineVoltage` | V | |

**Confirmed NOT available** in EMag on this model:
`StatorCopperLossAC` (use `ConductorLoss`), `TotalLoss` (returns 0),
`DCMargin`, `DCUtilisation`, `AirgapFluxDensityPeak`,
`StatorToothFluxDensityPeak`, `StatorToothTipFluxDensityPeak`,
`RotorBackIronFluxDensityPeak`, `RadialForce`, `UnbalancedMagneticPull`,
`SkewAngle`.

The ActiveX sheet lists `TorqueRippleMsVwPerCent (MsVw)` in **Percent** — the
literal parameter name includes the trailing ` (MsVw)` suffix and it did not
resolve from `EMag` in this test. Compute
`ripple_pct = TorqueRippleMsVw / ShaftTorque * 100` instead; this reproduced
the shipped `results.csv` value of 22.569 %.

Flux densities and radial/unbalanced forces are **not scalar EMag variables** —
they appear as rows in a Motor-CAD results export (see
`projects/37kw/models/results.csv`, section `Flux Densities` / `Forces`). Read
them from an export, not from `get_variable`.

## Rotor skew is a rotor-side ripple lever

Motor-CAD exposes rotor skew for BPM machines, so it is inside the "rotor may
vary" envelope:

| Variable | Meaning | Units |
|---|---|---|
| `RotorSkewAngle_Array` | "The rotor skew angle for BPM machines" | **MDeg** |
| `RotorSkewSlices` | number of skew slices | — |
| `RotorSkewLengthProp_Array` | skew length proportion | — |
| `SkewType`, `SkewDefinition`, `StatorSkew`, `OptimumSkewingAngle` | skew setup / reported optimum | — |

`OptimumSkewingAngle` reported `7.5 mDeg` on `37kw_with_holes.mot`
(`SkewType = 0`, i.e. currently no skew applied).

## 37 kW baseline barrier geometry (read from `37kw_with_holes.mot`)

Machine: `Stator_Lam_Dia=300`, `Stator_bore=190`, `Airgap=1` →
`RotorDiameter=188`, `Shaft_Dia=70`, `Pole_Number=4`, `Slot_Number=48`,
`Rotor_Lam_Length=220`.

| Layer | InnerDiameter | Web | Bridge | Inner rib | Outer rib | AngleOffset |
|---|---|---|---|---|---|---|
| L1 | 80 mm | 12 mm | 2.3 mm | 6.1 mm | 6.1 mm | 0 MDeg |
| L2 | 108 mm | 38 mm | 2.0 mm | 5.1 mm | 5.1 mm | 0 MDeg |
| L3 | 134 mm | 63 mm | 2.0 mm | 5.1 mm | 5.1 mm | 0 MDeg |
| L4 | 160 mm | 87 mm | 2.0 mm | 5.1 mm | 5.1 mm | 0 MDeg |

Rotor back iron = (188 − 160)/2 = **14 mm**. Rotor speed 3000 rpm →
peripheral velocity 29.5 m/s (reported by Motor-CAD).

### Baseline performance (Motor-CAD EMag, PhaseAdvance 65°, 3000 rpm, 89.095 A peak / 63 A rms)

| Metric | Value |
|---|---|
| `ShaftTorque` | 125.52 Nm |
| `OutputPower` | 39.43 kW |
| `InputPower` | 40.13 kW |
| `MotorEfficiency` | 98.26 % |
| `WaveformPowerFactor` | 0.99664 |
| `TorqueRippleMsVw` | 28.52 Nm → **22.7 %** |
| `InductanceLoad_D` | 1.948 mH |
| `InductanceLoad_Q` | 13.244 mH |
| saliency ratio max/min | **6.80** |
| `ConductorLoss` | 424.9 W |
| `StatorIronLoss_Total` | 251.4 W |
| `RotorIronLoss_Total` | 21.0 W |
| `PhasorLoadAngle` | 70.23 deg |
| `CoggingPeriod` | 7.5 mDeg |

EMag solve time on this machine: **~151 s**.

## Geometric meaning of `Web_Thickness` — UNVERIFIED

Motor-CAD documents `UShape_WebThickness_Array` only as "The web thickness of
the U layer". It was **not** possible to pin down whether it is a radial gap, an
arc length, or a path length from the values alone: the baseline values
(12/38/63/87 mm for layers at radii 40/54/67/80 mm) match no single simple
relation. Treat it as a black-box knob and determine its effect **empirically**
by one-at-a-time screening before relying on any bound for it.

Likewise the reference direction and sign convention of
`UShape_OuterAngleOffset_Array` (MDeg) is **UNVERIFIED** — baseline is 0 on every
layer, so no example of a non-zero value exists in this model.

## Related pages

- [[rotor-barrier-design]] — barrier geometry design rules
- [[flux-barriers]] — barrier physics and trade-offs
- [[rotor-bridge-design]] — bridge / rib sizing
- [[saliency-ratio]] — Ld / Lq and how barriers drive it
- [[torque-ripple]] — ripple sources in reluctance machines

## Source

- `D:/SRM/Agent/workspace/wiki/raw/ActiveXParameters.xlsx` (units, defaults, i/o)
- Live verification: `D:/SRM/Agent/workspace/projects/37kw/scratch/verify_barrier_arrays.log`
  and `baseline_probe.log`, Motor-CAD 2025.1.1.1, 2026-10-14