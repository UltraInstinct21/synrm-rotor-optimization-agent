
> ## ⚠️ REVISION 2 — 2026-10-17. The number below is SUPERSEDED: **426 W**, not 181 W.
>
> | | rev 1 | **rev 2** |
> |---|---|---|
> | Bearing | 6310, bore 50 mm, `dm = 80` mm | **6312, bore 60 mm, `dm = 85` mm** |
> | Friction per bearing | 40 W | **58 W** |
> | Windage (airgap + rotor) | 100 W, one lumped input | **10 W** |
> | External fan | not known | **300 W** (shaft-mounted) |
> | **Total consumed by EMag** | 181 W | **426 W** |
>
> `dm` rose 80 -> 85 mm, so friction rose by `(85/80)^3 = 1.1995`. The fan is now
> **70 % of the mechanical loss**, which forced the windage term to be split into
> `Windage_Loss_@Ref_Speed` (airgap + rotor, 10 W) and
> `Windage_Loss_(Ext_Fan)@Ref_Speed` (300 W).
>
> **Full rev-2 document, with all LaTeX derivations:**
> `workspace/projects/37kw/bearing_windage_loss.md`
> **Decision record:** `workspace/projects/37kw/decisions/D-001_mechanical_loss.md`
>
> Everything below is retained as the rev-1 derivation trail. Two things in it
> are now known to be **superseded**: the 6310 identity and the 100 W lumped
> windage. The formulas, the Motor-CAD variable set and the verification method
> are unchanged and still apply.
---
type: motorcad_workflow
title: "Bearing (friction), windage and fan loss inputs for the 37 kW PMaSynRM -- REV 2: 426 W (6312 + 300 W shaft fan); rev 1 was 181 W (6310, no fan)"
motor_types: [PMaSynRM, SynRM]
projects: [37kw]
topics: [bearing_loss, windage, mechanical_loss, friction, loss_inputs]
source_files:
  - D:/SRM/Agent/workspace/projects/37kw/scratch/bearing_windage_loss.py
  - D:/SRM/Agent/workspace/projects/37kw/scratch/bearing_loss_results.json
  - D:/SRM/Agent/workspace/projects/37kw/scratch/bearing_apply.log
  - D:/SRM/Agent/workspace/projects/37kw/scratch/probe_contexts.log
  - D:/SRM/Agent/workspace/wiki/raw/ActiveXParameters.xlsx
confidence: Verified (Motor-CAD behaviour) / High (fan, given) / Moderate (bearing magnitude)
revision: 2
verification_status: measured in Motor-CAD 2025.1.1.1 on 2026-10-17
---

# Bearing and windage loss for the 37 kW machine

## 1. Hardware the numbers are derived from

From the Mechanical Assembly Data:

| Item | Value |
|---|---|
| Bearing DE | 6310-ZZ/C3 |
| Bearing NDE | 6310-ZZ/C3 |
| Boundary dimensions | **50 × 110 × 27 mm** (bore × OD × width) |
| Bearing type | deep-groove ball bearing, ISO dimension series 10 |
| Shield | `ZZ` = **non-contact metal shield on both sides** (2Z/ZZ) |
| Internal clearance | C3 |

Catalogue cross-check (all manufacturers agree within ~5 %):

| Source | C (dyn) | C₀ (stat) | n_lim grease | mass |
|---|---|---|---|---|
| SKF 6310-2Z/C3 | 65 kN | 38 kN | 6700 r/min | 1.118 kg |
| NSK 6310ZZ C3 | 68 kN | 38.5 kN | 7100 r/min | 1.06 kg |
| FAG 6310 | 68 kN | 38.5 kN | 9500 r/min (open) | 1.1 kg |

**No manufacturer publishes a frictional torque or power-loss figure for the
6310 series.** *NOT FOUND* — do not quote one.

Speed check: 3000 r/min is **45 % of the 6700 r/min grease limit**. Acceptable.

## 2. How the loss number was obtained

### 2.1 Schaeffler / Palmgren method (primary)

> ⚠️ **CITATION CORRECTION (2026-10-17).** An earlier revision of this page cited
> **ISO 15312** as the source. That is **wrong** — ISO 15312 is *Rolling bearings
> — Thermal reference rating*, not a friction-torque standard. The formula below
> is the **Palmgren** rolling-resistance expression as reproduced in the
> **Schaeffler/FAG technical information `tpi_176`, p. 40**, and in older SKF
> catalogues. **It has not been verified against the current ISO/SKF edition** —
> do not cite it as ISO 15312 in a report.

Rolling-resistance torque model for a lubricated rolling bearing:

```
M = M0 + M1                                            [N·mm]
M0 = f0 · 1e-7 · (ν·n)^(2/3) · dm³                      [N·mm]   (viscous part)
M1 = f1 · P1 · dm                                      [N·mm]   (load part)
P_loss = M · 2πn / 60000 = 1.047e-4 · M · n             [W]
```

Coefficients quoted for deep-groove ball bearings, **dimension series 63**, grease
lubricated — Schaeffler `tpi_176`, p. 40:

```
f0 = 1.5
f1 = 0.0009 · (P0/C0)^0.5
```

> ⚠️ **Verification status of f0 = 1.5: UNVERIFIED.** Sourced once from
> `tpi_176_de_en.pdf` p. 40; a second, independent check against the Schaeffler
> coefficient table was never completed. It has been neither confirmed nor
> refuted. Treat as **Moderate confidence**, not Verified.

Machine-specific values:

| Symbol | Value | Source |
|---|---|---|
| dm | 80 mm | (d + D)/2 = (50 + 110)/2 |
| n | 3000 r/min | `spec.json` operating point |
| P₁ (DE, est.) | ≈ 300 N | engineering estimate from rotating mass ≈ 45–60 kg, DE ≈ 60 % radial |
| P₀/C₀ | ≈ 0.0078 | from the estimate above |
| **M₁** | **≈ 1.9 N·mm** | negligible — the bearing is very lightly loaded |

Because M₁ is negligible the loss is almost purely viscous and depends only on
the **grease base-oil viscosity ν at operating temperature**:

| ν at bearing temp | M₀ [N·mm] | P_loss per bearing |
|---|---|---|
| 20 mm²/s (VG100 @ 80 °C) | 118 | **37 W** |
| 30 mm²/s (VG100–150 @ 70 °C) | 154 | **48 W** |
| 45 mm²/s (VG150 @ 70 °C) | 201 | **63 W** |

### 2.2 Independent experimental check (same bearing)

UTFPR / *ABCIM* study, 18 × 8 h tests on **6310ZZ/C3 double-shielded**, polyurea grease:

| Speed | measured friction torque | power per bearing |
|---|---|---|
| 900 r/min | 0.134 – 0.150 N·m | 13 – 14 W |
| 1350 r/min | 0.113 – 0.173 N·m | 16 – 24 W |
| 1800 r/min | 0.131 – 0.161 N·m | **25 – 30 W** |

Extrapolating to 3000 r/min: the `(ν·n)^(2/3)` speed gain and the viscosity drop
from the hotter bearing roughly cancel ⇒ **41 – 53 W per bearing**.

> ⚠️ That same study found the SKF 4-component model under-predicts *measured*
> torque by 1.6×–7.5× at low speed/load. Treat the numbers as a **best estimate,
> not a bound**.

### 2.3 Seal drag — why `ZZ` matters

`ZZ` is a **non-contact** metal shield. NTN catalogue 3015E states the shield
"does not increase starting or running torque" — **friction torque same as the
open type**. NACHI rates shield friction "Low" versus "Higher" for contact
rubber seals (2RS/2NSL).

⇒ **M_seal ≈ 0 for this bearing.** Had the assembly used 2RS instead, SKF's own
seal model (Table 3, D > 100 mm: `M_seal = 0.018·ds^2.25` N·mm) gives
**+77 to +159 W per bearing** at 3000 r/min.

## 3. Result and the values entered into Motor-CAD

| Component | Recommended | Plausible range | Basis |
|---|---|---|---|
| Airgap windage (Motor-CAD automatic) | **8.3 W** | 8 – 15 W | **measured** in Motor-CAD, §3.2 |
| Other windage / rotor drag / fan | **92 W** | 40 – 140 W | engineering estimate, §3.1 |
| **Windage entered as one input** | **100 W** | 50 – 150 W | §3.1 + §3.2 |
| Bearing friction, **DE (front)** | **40 W** | 25 – 55 W | §2.1 ∩ §2.2 |
| Bearing friction, **NDE (rear)** | **40 W** | 25 – 55 W | same bearing |
| **Encoder** | 1 W | — | Motor-CAD default, kept explicit |
| **Total mechanical loss at 3000 r/min** | **181 W** | 100 – 260 W | 0.49 % of 37 kW |

Total **181 W = 0.22 % of 37 kW**, which sits inside the wiki loss-budget table
(`equations/loss-equations.md`): windage 0.1–0.3 %, bearings 0.1–0.2 %.

### 3.1 Windage — decomposition, because Motor-CAD's own model covers only part of it

Motor-CAD's automatic windage model computes **only the airgap** ("the losses
produced by the fluid movement in the airgap", Ansys User Guide). It excludes
rotor outer-surface drag, end-winding drag, any cooling fan, and shaft/brake
seal drag. Those excluded terms are where most of the real number lives.

Independent sanity check on the airgap term alone — pure Couette dissipation on
the stator bore surface, ρ(60 °C) = 1.06 kg/m³, µ(60 °C) ≈ 2.0 × 10⁻⁵ Pa·s,
u = 29.8 m/s (π × 0.190 × 3000/60), gap g = 1 mm, bore area A = 0.131 m²:

```
P = µ · u² · A / g = 2.0e-5 × 888 × 0.131 / 0.001  ≈  2.3 W
```

Motor-CAD's automatic windage model is **airgap-only** — "the losses produced by
the fluid movement in the airgap" (Ansys User Guide). It excludes rotor
outer-surface drag, end-winding drag, cooling-fan power and shaft/brake seal
drag. **So 6-8 W is the defensible airgap figure; the remaining ~92 W of the
100 W entered is an unsourced engineering allowance covering terms no available
model addresses.**

> ⚠️ **CORRECTION (2026-10-17).** An earlier revision of this page presented the
> laminar Couette calculation above as *confirming* Motor-CAD's 8.27 W. It does
> **not** — the two are not like-for-like. The laminar estimate ignores
> **Taylor vortices**, which appear above a Taylor number of ~41. For this
> machine (`Re ~ 1900`, `Ta ~ 197`) Taylor-Couette flow applies and raises the
> airgap dissipation roughly **3x**, to about **6 W**. Motor-CAD's 8.3 W and the
> Taylor-Couette ~6 W agree; the laminar 2.3 W is only a lower bound. Air
> temperature has little effect (~3 % from 0 to 90 °C) because density and
> viscosity effects partly cancel.

**Confidence: Moderate.** If the machine carries an external fan, put that fan's
power into `Windage_Loss_(Ext_Fan)@Ref_Speed` instead of folding it into
`Windage_Loss_@Ref_Speed`.

**Materiality check — this choice barely matters.** Across the full plausible
range 8 W → 250 W of mechanical loss, `MotorEfficiency` only moves between
98.24 % and 97.62 %. No optimisation decision in this project changes. The
181 W figure is therefore good enough to design with; do not spend more effort
refining it before a Thermal run exists.

## 4. Exact Motor-CAD variable set (VERIFIED working on this model)

All fifteen writes below were read back and confirmed on
`models/37kw_with_holes.mot` with PyMotorCAD 0.8.6 — see `scratch/bearing_apply.log`.

```python
# Mechanical losses, set BEFORE the solve.  All readbacks verified.
mc.set_variable("Loss_Function_Speed", True)            # losses vary with speed
mc.set_variable("Single_Value_Of_Speed_Ref", True)      # one common reference speed

mc.set_variable("Ref_Speed_-_Friction_Loss_[F]", 3000.0)          # rpm
mc.set_variable("Ref_Speed_-_Friction_Loss_[R]", 3000.0)          # rpm
mc.set_variable("Friction_Loss_[F]_@Ref_Speed", 40.0)             # Watts  <-- DE
mc.set_variable("Friction_Loss_[R]_@Ref_Speed", 40.0)             # Watts  <-- NDE
mc.set_variable("Speed_Coeff_-_Friction_Loss_[F]", 1.0)           # ~linear in n
mc.set_variable("Speed_Coeff_-_Friction_Loss_[R]", 1.0)

mc.set_variable("Ref_Speed_-_Windage_Loss", 3000.0)                # rpm
mc.set_variable("Windage_Loss_@Ref_Speed", 100.0)                  # Watts
mc.set_variable("Speed_Coeff_-_Windage_Loss", 3.0)                 # ~n^3

mc.set_variable("Encoder_Loss_@Ref_Speed", 1.0)                    # Watts
mc.set_variable("Ref_Speed_-_Encoder_Loss", 3000.0)
mc.set_variable("Speed_Coeff_-_Encoder_Loss", 1.0)
mc.set_variable("Brush_Friction_Loss_@Ref_Speed", 0.0)   # not a PMDC machine
mc.set_variable("Brush_VI_Loss_@Ref_Speed", 0.0)
```

Scaling law (Ansys Motor-CAD User Guide, *Loss Variation with Speed*):

```
Loss @ n = P[Input] · ( n / SpeedRef ) ^ SpeedCoeff
```

Guide's stated typical coefficients: `0` copper, `1.5` iron, **`3.0` windage**.
Because this machine runs **at** the 3000 r/min reference speed, every factor
is exactly 1 and the readback must equal the input.

### 4.1 Variable-name traps

* The bearing-loss inputs use **square brackets**:
  `Friction_Loss_[F]_@Ref_Speed`, **not** `Friction_Loss_(F)_@Ref_Speed`.
* `set_variable()` accepts `int|float|str|bool` **only — not a list**.
  The 20-point `Bearing_Loss_Values_*` arrays must use `set_array_variable()`.

## 5. Variables that DO NOT work via PyMotorCAD in this build

Probed live on Motor-CAD 2025.1.1.1 — `scratch/probe_contexts.log`.
**All of these raise `MotorCADError` from `get_variable()` in every context
(EMag, Thermal, Lab):**

```
Loss_(Friction_-_F_Bearing)      Loss_(Friction_-_R_Bearing)
Loss_(Windage)                    Loss_(Windage)_(Ext_Fan)
Loss_(Encoder)                    Loss_(Brush_Friction)
Loss_(Stray_Load)                 Loss_(Total)
Bearing_Dia_(F)   Bearing_Dia_(R)
Bearing_Width_(F) Bearing_Width_(R)
```

They exist in `ActiveXParameters.xlsx` as outputs, but they are **not readable
through the PyMotorCAD RPC in this build**. Consequences:

* `Bearing_Dia_(F)` / `Bearing_Width_(F)` (which would carry the 6310's
  110 mm / 27 mm) **must be set in the GUI**:
  `Input Data Editor » Interface Gaps » Bearing Model`. They only feed the
  *automatic* bearing-loss model, not the user-input path used here, so the
  181 W is **not** blocked by this.
* `Power_Mech` and `LabOpPoint_MechanicalLoss` **are** readable but stay `0`
  after an EMag-only solve — they are populated by the Thermal / Lab modules.
  So any `MechLoss_W` column logged from an EMag-only run reads 0. **That is not
  evidence that the loss is absent** — the loss is consumed on the shaft side
  and appears as the −0.573 Nm torque / −0.45 pp efficiency shift proved in §6.1.
  Reading it back requires `show_thermal_context()` + `do_steady_state_analysis()`.
* `get_variable_names()` does not exist on the MotorCAD object in PyMotorCAD 0.8.6.
* ⚠️ `wiki/motorcad/pymotorcad-thermal-example.md` uses `MechanicalLoss`,
  `StrayLoadLoss`, `RotorIronLoss` — **none of those variable names exist in the
  13 005-row ActiveX list. Treat that page as unverified.**

## 6. Measured verification (this is the proof the input is consumed)

### 6.1 User-input path — 181 W

Same model, same operating point (3000 r/min, PhaseAdvance 65, 89.095 A peak),
one EMag solve with and one without the mechanical losses:

| | baseline | with 181 W mech loss | Δ |
|---|---|---|---|
| `ShaftTorque` | 125.5206 Nm | **124.9477 Nm** | **−0.5729 Nm** |
| `OutputPower` | 39 433.5 W | 39 253.5 W | −180.0 W |
| `InputPower` | 40 130.8 W | 40 130.8 W | unchanged |
| `MotorEfficiency` | 98.2624 % | **97.8139 %** | **−0.4485 pp** |
| `ConductorLoss` | 424.86 W | 424.86 W | unchanged |
| `StatorIronLoss_Total` | 251.39 W | 251.39 W | unchanged |
| `RotorIronLoss_Total` | 21.05 W | 21.05 W | unchanged |

Arithmetic check: `0.5729 Nm × 314.159 rad/s = 179.98 W`. **Motor-CAD consumes
the mechanical loss exactly as specified**, subtracting it from shaft output
while leaving the electromagnetic loss budget untouched. **Confidence: Verified.**

> ⚠️ **The 1 W encoder loss is NOT included.** 181 W was entered
> (40 + 40 + 100 + 1) but **exactly 180.0 W was consumed** — i.e. the bearings
> and windage only. An independent energy-balance check on all 25 solved rows of
> the v16 run gives `P_out/η − P_out − (Cu + Fe_st + Fe_rot) = 179.98…180.02 W`
> on every single row. Conclusion: **`Encoder_Loss_@Ref_Speed` is not consumed by
> an EMag-only solve**; it appears to be applied only by the Lab/Thermal modules.
> Harmless here (0.003 % of 37 kW) but do not expect it in an EMag result.

### 6.2 Automatic windage path — 8.27 W

`Windage_Loss_Definition` set to 1 and then to 2, both accepted, both giving an
identical `Calculated_Windage_Loss`:

| `Windage_Loss_Definition` | `Calculated_Windage_Loss` | `ShaftTorque` | `MotorEfficiency` |
|---|---|---|---|
| 1 | **8.273 W** | 125.4943 Nm | 98.2418 % |
| 2 | **8.273 W** | 125.4943 Nm | 98.2418 % |

Check: `125.5206 − 125.4943 = 0.0263 Nm × 314.159 = 8.27 W`. The automatic model
is consumed correctly too.

**Findings / warnings**

1. The model works and is trustworthy for the **airgap term only**.
2. Definitions **1 and 2 are indistinguishable here**. The Ansys guide
   documents a third option *"Automatic calculation (includes Saliency
   Coefficient)"* for salient-pole rotors like this one — so the
   saliency coefficient is **either not reachable through this API or not
   applied**. **UNVERIFIED** — treat 8.27 W as the non-saliency airgap figure.
3. `Airgap_Temperature` ships as **0 °C** on this model. The automatic model is
   driven by fluid properties, so at 0 °C the air is far denser and far less
   viscous than at a real operating temperature. **Set `Airgap_Temperature` to a
   realistic ~60–80 °C before trusting this model.** It was left at 0 °C for
   this comparison, so 8.27 W is if anything a *lower* bound on the airgap term.
4. The guide states the automatic method was validated experimentally **up to
   4500 rpm**, so 3000 rpm is inside its stated range.

## 7. Consequences for the project's optimisation

* The reported baseline `MotorEfficiency 98.26 %` was **magnetic** efficiency
  with **zero** mechanical loss. With the 6310 bearings and windage the
  honest number is **97.81 %**.
* Both are still above the 96 % spec minimum, so the target is not threatened.
* But **every torque figure previously logged is 0.57 Nm optimistic**
  (125.52 Nm real 124.95 Nm) if "shaft torque" is meant to be usable output.
  `optimize_37kw_v16.py` now sets the losses before its first solve, so its
  efficiency and torque numbers are directly comparable to this table.

## 8. What still needs doing

* **NOT DONE** — a Thermal steady-state run, so the actual bearing-node
  temperature rise and its effect on the grease viscosity (`M0 ∝ (νn)^(2/3)`)
  and hence on the 40 W figure are unknown. This is the single largest
  remaining uncertainty (roughly ±35 %).
* **NOT DONE** — a Motor-CAD Mechanical stress run to get the real DE/NDE
  radial loads, which would replace the `P₁ ≈ 300 N` estimate in §2.1.
  M₁ is negligible either way, so this is a low-value check.
* **NOT DONE** — no IEC 60034-30-1 loss-separation measurement. IE5 remains an
  engineering target, not a certification claim.
* **OPEN — mechanical risk.** A 37 kW, 3000 rpm machine of this frame size is
  very lightly loaded on its bearings (`P₀/C₀ ≈ 0.008`, estimated `P₁ ≈ 250 N`).
  > ⚠️ **CORRECTION (2026-10-17): an earlier revision of this page quoted an SKF
  > minimum radial load of `0.03·C = 1950 N` and called the bearing "8× under
  > loaded". That figure is NOT an SKF criterion** — it appears to conflate SKF's
  > dimensionless `k_r` factor (0.03) with a fraction of C. The genuine SKF
  > minimum-load definition is
  > `F_rm = k_r · (ν·n/1000)^(2/3) · (dm/100)^2`, with `k_r = 0.03` for the 6300
  > series and `0.025` for the 6208 series. For `ν = 30 mm²/s`, `n = 3000 rpm`,
  > `dm = 80 mm` that gives **F_rm ≈ 320–390 N**, and the older rule of thumb
  > `≈ 0.01·C₀` gives **≈ 385 N**. The *k_r* for the 6310 specifically is
  > **NOT FOUND**; 0.025–0.03 is a bracketing guess.
  >
  > So the correct statement is **"marginally under-loaded, roughly at the
  > threshold"**, not "8× under". Still worth addressing: add light DE preload
  > or a wave-spring locating arrangement at the NDE. Expect possible grease/ball
  > skidding, which is a **bearing-life and grease-condition** risk rather than a
  > significant loss term.
  >
  > **Do not** quote `0.03·C` in a report.

## Related pages

- [[ushape-flux-barrier-arrays]] — the six `UShape_*` barrier arrays
- [[workflow]] — standard Motor-CAD workflow
- `equations/loss-equations.md` — loss-separation theory and the loss budget
- `parameter_database/parameters/Friction_Loss__F__@Ref_Speed.md`
- `parameter_database/parameters/Bearing_Loss_Values_Loss.md`
- **full worked document, LaTeX derivations**: `workspace/projects/37kw/bearing_windage_loss.md`
- project: `workspace/projects/37kw/` (`decisions/D-001_mechanical_loss.md`, `scratch/bearing_windage_loss.py`)
