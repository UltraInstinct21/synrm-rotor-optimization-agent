---
type: decision
title: "Mechanical-loss inputs for the 37 kW PMaSynRM — 426 W (bearings 58 W each + airgap/rotor 10 W + shaft fan 300 W)"
project: 37kw
date: 2026-10-17
revision: 2
status: accepted
confidence: Verified (Motor-CAD behaviour) / High (fan) / Moderate (bearing magnitude)
supersedes: "181 W rev 1 (6310, 100 W lumped windage)"
source_files:
  - bearing_windage_loss.md
  - scratch/bearing_windage_loss.py
  - scratch/compare_loss.py
  - scratch/optimize_37kw_v16.py
  - scratch/v16_validation_best_6312fan.json
  - workspace/wiki/motorcad/bearing_loss_37kw.md
---

# Decision D-001 — mechanical (bearing + windage + fan) loss inputs

## ⚠️ REVISION 2 — supersedes the 181 W decision

Two facts were supplied after rev 1 was taken:

1. **The bearing is a 6312, not a 6310** — 60 × 110 × 28 mm, not 50 × 110 × 27.
2. **The machine has a shaft-mounted fan consuming 300 W.**

| | Rev 1 | **Rev 2** |
|---|---|---|
| Bearing | 6310, bore 50, $d_m = 80$ mm | **6312, bore 60, $d_m = 85$ mm** |
| Friction per bearing | 40 W | **58 W** |
| Windage (airgap + rotor) | 100 W, one lumped input | **10 W** |
| External fan | not known | **300 W** |
| **Total** | 181 W | **426 W** (1.15 % of 37 kW) |

## Decision (rev 2)

At the 3000 rpm reference speed, enter:

| Variable | Value |
|---|---|
| `Friction_Loss_[F]_@Ref_Speed` (DE) | **58 W** |
| `Friction_Loss_[R]_@Ref_Speed` (NDE) | **58 W** |
| `Windage_Loss_@Ref_Speed` (airgap + rotor drag) | **10 W** |
| `Windage_Loss_(Ext_Fan)@Ref_Speed` (shaft fan) | **300 W** |
| `Encoder_Loss_@Ref_Speed` | 1 W — **not consumed by an EMag solve** |
| `Loss_Function_Speed` / `Single_Value_Of_Speed_Ref` | `True` |
| `Ref_Speed_-_Friction_Loss_[F]/[R]`, `Ref_Speed_-_Windage_Loss` | `3000` rpm |
| `Speed_Coeff_-_Friction_Loss_[F]/[R]` | `1.0` |
| `Speed_Coeff_-_Windage_Loss`, `Speed_Coeff_-_Windage_Loss_(Ext_Fan)` | `3.0` |
| `Brush_Friction_Loss_@Ref_Speed`, `Brush_VI_Loss_@Ref_Speed` | `0.0` |

**Total consumed by an EMag solve = 426 W.**

## Why the bearing number rose

$M_0 \propto d_m^3$, and the 6312's mean ball-orbit diameter is larger:

$$\frac{d_m^3(\text{6312})}{d_m^3(\text{6310})} = \left(\frac{85}{80}\right)^3 = 1.1995 \quad\Rightarrow\quad +19.9\%$$

| Method | 6310 ($d_m$=80) | 6312 ($d_m$=85) |
|---|---|---|
| Palmgren/Schaeffler, $\nu = 20$…45 mm²/s | 37 … 63 W | **44.3 … 76.1 W** |
| Measured 6310ZZ rescaled by $d_m^3$ | 41 … 51 W | **49.4 … 60.7 W** |
| **Recommended** | 40 W | **58 W** |

Two independent methods overlap at **49–61 W** → 58 W entered.
`ZZ` is a **non-contact** shield so $M_{\text{seal}} \approx 0$; `2RS` would add
+77 to +160 W per bearing.

## Why the windage input fell from 100 W to 10 W

Rev 1 entered 100 W as a deliberate midpoint across an unknown cooling
arrangement. With the fan known, the term must be **decomposed**:

* `Windage_Loss_@Ref_Speed` — only what the model can compute: airgap
  (Taylor–Couette 5.55 W, Motor-CAD automatic 8.27 W) + rotor OD and end faces
  (~4 W) ≈ **10 W**.
* `Windage_Loss_(Ext_Fan)@Ref_Speed` — the fan, **300 W**, scaled as $n^3$.

Lumping them into one input, as rev 1 effectively had to, is what made the
number meaningless. **The fan is now 70 % of the mechanical loss.**

## Alternatives considered and rejected

| Alternative | Why rejected |
|---|---|
| 6310 (rev 1) | 50 mm bore cannot mount on the 70 mm shaft. The 6312's 60 mm bore resolves it. |
| Lumping fan + windage into one input | Loses the fan's $n^3$ speed scaling, which matters at any speed other than the reference. Motor-CAD provides a dedicated input. |
| `BearingLossSource = 1` (automatic table) | Shipped default interpolates to ~6–7 W for **both** bearings — an order of magnitude low — and forces front and rear identical. |
| `Windage_Loss_Definition = 1` or `2` (automatic) | Returns 8.27 W: the **airgap term only**, not a whole-machine budget. |
| `Bearing_Dia_(F)` = 110, `Bearing_Width_(F)` = 28 | **Not settable via PyMotorCAD** — GUI only (`Input Data Editor » Interface Gaps » Bearing Model`). Feeds only the *automatic* model, so not blocking. |
| A single lumped "mechanical loss" | No such variable exists. `MechanicalLoss` in `wiki/motorcad/pymotorcad-thermal-example.md` is **not in the 13 005-row ActiveX list**. |
| Extrapolating the published 152 W F&W benchmark @1500 rpm | Its fan arrangement is unknown; $n^3$ fan scaling would give ~1200 W. **Not transferable.** |

## Verification performed — twice

Energy balance, $P_{\text{mech}} = P_{\text{out}}/\eta - P_{\text{out}} - (P_{\text{Cu}} + P_{\text{Fe,st}} + P_{\text{Fe,rot}})$:

| Case | electrical + iron | mechanical consumed |
|---|---|---|
| rev 1, 181 W entered | 696.71 W | **180.00 W** |
| rev 2, 427 W entered | 696.71 W | **426.00 W** |

Torque shift between the two runs: $-0.7831$ Nm $\Rightarrow 246.0$ W, exactly the
246 W difference. Geometry physics ($L_d$, $L_q$, SR, PF and all three loss
components) **bit-identical** — same design, loss re-applied. **Verified.**

## Consequences

1. **Efficiency falls from 97.695 % to 97.048 %** for the same design — still
   1.05 pp above the 96 % floor.
2. **Torque falls from 118.261 to 117.478 Nm**, which is 0.66 % *closer* to the
   117.83 Nm target (+0.37 % → −0.30 %). The design still passes all targets, and
   **the optimiser does not need re-running**: the fan loss is a
   geometry-independent constant, so it shifts every candidate's torque-deviation
   term equally and the ranking is unchanged.
3. Rev 1's conclusion that "the loss choice barely matters" **no longer holds**.
   8 W → 426 W is a 1.2 pp efficiency swing and 0.78 Nm of torque — about a third
   of the ±2 % torque budget.
4. The unexplained measured-loss gap shrinks from **744 W to 500 W**, evidence
   that the fan was indeed part of the missing term.
5. **The 1 W encoder loss is not consumed by an EMag solve** (426.00 W consumed
   from 427 W entered).
6. **All efficiency and torque figures recorded before 2026-10-17 in this project
   are optimistic** — they predate mechanical loss entirely.

## Follow-ups, in priority order

1. **Confirm the fan is on the same shaft.** If separately driven, its 300 W is
   *not* a loss on this machine and the total falls to **126 W** — a 3.4×
   difference. Highest-value open question.
2. **~500 W of measured loss still unaccounted for** (stray load, inverter
   harmonics, or model-versus-hardware error). Larger than the bearing question.
3. Grease base-oil viscosity at 40/80 °C — a 1.7× swing on the bearing number.
4. 6312 load ratings $C$ / $C_0$ are **NOT VERIFIED** — web search was
   unavailable in this session. Needed for the minimum-load check and bearing
   life, **not** for the loss number.
5. Thermal steady-state run for the bearing-node temperature, hence a real grease
   viscosity. **The only number worth refining further.**
6. Mechanical risk: $P_0/C_0 \approx 0.008$ puts the bearing **marginally below**
   the SKF minimum load ($F_{\text{rm}} \approx 363$–435 N at $d_m = 85$ mm). Add
   DE preload or an NDE wave spring. Bearing-life concern, not a loss term.

## Rejected inputs carried forward from rev 1

| Claim | Why rejected |
|---|---|
| "SKF 4-component model ⇒ ~11 W/bearing" | $R_1 \approx 4.1\times10^{-7}$ was **recalled from memory, NOT FOUND**. Cannot outrank a published formula *and* a direct measurement. |
| "Friction torque scales as $n^{2/3}$" | **Contradicted by the measurement being re-interpreted**, which shows $M$ constant from 900→1800 rpm. |
| "Minimum radial load $= 0.03\,C = 1950$ N" | **Not an SKF figure.** Conflates $k_r$ with a fraction of $C$. |
| ISO 15312 as the friction-torque source | ISO 15312 is *thermal reference rating*. The correct citation is Palmgren / Schaeffler `tpi_176` p. 40. |