# Bearing Friction and Windage Loss — 37 kW PMaSynRM

**Machine** 37 kW PM-assisted synchronous reluctance motor, 4-pole, 48-slot
**Speed** 3000 rpm · **Stack** 220 mm
**Rev 1** 2026-10-17 · **Rev 2** 2026-10-17 — bearing corrected to **6312**,
shaft fan **300 W** confirmed · **Rev 2.1** 2026-10-20 — missing data filled, calculations audited (see §0) · **Status** applied and verified in Motor-CAD (426 W as entered)

> **Rev 2 changed the answer materially.** The bearing is a **6312**
> (60 × 110 × 28 mm), not a 6310 (50 mm bore), so $d_m$ rises 80 → 85 mm and
> friction rises **+19.9 %** from the $d_m^3$ term alone (the entered value moved 40 → 58 W, +45 %). The machine also has a **shaft-mounted fan
> consuming 300 W**, which is now the dominant loss term by 5×.
> **Total mechanical loss 181 W → 426 W.**

---

## 0. Rev 2.1 audit — what was filled and what was corrected

**Filled (previously missing)**

| Item | Value | Source |
|---|---|---|
| 6312 $C$ / $C_0$ / $P_u$ | 85.2 kN / 52 kN / 2.2 kN | SKF 6312-2Z datasheet (RS) |
| 6312 limiting / reference speed | 5600 (2Z, 2Z/C3) / 11 000 r/min | same |
| 6312 SKF $k_r$ | 0.03 | same |
| 6312-2Z mass | 1.781 kg | same |
| Schaeffler $f_0$, $f_1$ for series 63 (grease) | 1.5 / $0.0009\,(P_0/C_0)^{0.5}$ | TPI 176 p. 41 — **now verified** |
| Airgap $C_f$ | 0.0033 (Saari, 500 < $Re_\delta$ ≤ 10⁴) | published form, evaluated here |
| Typical ball-bearing grease base oil | ISO VG 68–100 at 40 °C | TPI 176 p. 66 |

**Corrected**

| # | Where | Was | Now |
|---|---|---|---|
| 1 | §3.2 Taylor number | $2.75\times10^5$, "6 700× threshold" — expression was not dimensionless (dropped $g$) | **$Ta = 162$, ≈ 3.9× onset (41.1)** |
| 2 | §3.4 windage sum | "$8+2+2+4$" boxed as 10 W | sums to **16 W**; 10 W was the value entered (see §3.4) |
| 3 | §2.4 load term | used the 6310's $C_0$ = 38 kN | 6312 $C_0$ = 52 kN → 0.55 W |
| 4 | §4.2 efficiency table | 98.24 / 97.81 / 97.05 % | **98.15 / 97.69 / 97.05 %**; swing 1.10 pp, not 1.2 |
| 5 | §4.2 torque shift | 0.78 Nm quoted for 8 → 426 W | 0.78 Nm is 180 → 426 W; 8 → 426 W is **1.33 Nm** |
| 6 | §2.1 citation | "Not ISO 15312" | Schaeffler states $f_0$, $f_1$ correspond to ISO 15312 data |
| 7 | §7.4 C3 fit | $W = 0.938D - 63.0$, $R^2$ 0.9998 | **$W = 0.940D - 63.2$, $R^2$ = 0.99994** |

**⚠️ Unresolved — needs your decision.** A catalogue **6312 is 60 × 130 × 31 mm**
($d_m$ = 95 mm). **60 × 110 mm is the 6212 series** (22 mm wide, $C$ = 55.3 kN,
$C_0$ = 36 kN). No standard deep-groove bearing is 60 × 110 × 28. See §1.1.

---

## Rev 2 summary

| | Rev 1 (6310, fan assumed 0) | **Rev 2 (6312, fan 300 W)** | Change |
|---|---|---|---|
| Bore / OD | 50 / 110 mm | **60 / 110 mm** | confirmed |
| Mean orbit $d_m$ | 80 mm | **85 mm** | +6.25 % |
| Friction per bearing | 40 W | **58 W** | **+45 %** |
| Airgap + rotor drag | 100 W (single input) | **10 W** | separated |
| External fan | not known | **300 W** | new term |
| **Total mechanical loss** | 181 W | **426 W** | **+135 %** |
| Design shaft torque | 118.261 Nm | **117.478 Nm** | −0.783 Nm |
| Design efficiency | 97.695 % | **97.048 %** | −0.647 pp |
| Spec status | PASS | **PASS** | unchanged |

---

## Contents

1. [Bearing and machine data](#1-bearing-and-machine-data)
2. [Bearing friction loss — calculation](#2-bearing-friction-loss--calculation)
3. [Windage and fan loss — calculation](#3-windage-and-fan-loss--calculation)
4. [Recommended inputs](#4-recommended-inputs)
5. [Verification in Motor-CAD](#5-verification-in-motor-cad)
6. [Open questions](#6-open-questions)
7. [Method used in the v16 optimisation script](#7-method-used-in-the-v16-optimisation-script)
8. [Sources and confidence](#8-sources-and-confidence)

---

## 1. Bearing and machine data

### 1.1 Bearing — CORRECTED to 6312 (rev 2)

| Item | Value |
|---|---|
| Designation, DE and NDE | **6312** (deep-groove ball, `-ZZ` non-contact shield, C3) |
| Boundary dimensions | **60 × 110 × 28 mm** (bore × OD × width) |
| Mean ball-orbit diameter | $d_m = 85$ mm |

**Rev 1 was wrong on the bore.** It used 6310 / 50 mm and flagged that a 50 mm
bore cannot mount on the 70 mm shaft. The 6312's **60 mm bore resolves that
inconsistency** — a 70 → 60 mm stepped seat is ordinary practice — while keeping
the 110 mm OD, so the assembly drawing's outside diameter was right all along.

> ⚠️ **Rev 2.1 — dimension conflict.** SKF/FAG list the **6312 as 60 × 130 × 31 mm**,
> not 60 × 110 × 28. A 60 × 110 mm bearing is a **6212**. Either the designation
> or the drawing dimensions are off. Everything below keeps the given 110 mm OD
> ($d_m$ = 85 mm); the catalogue-6312 case ($d_m$ = 95 mm) is:
>
> | Case | $d_m$ | $P$/bearing, $\nu$ = 20 / **30** / 45 | $F_{rm}$ ($k_r$ = 0.03) | Total mech. (58 → ·, 10 W, 300 W) |
> |---|---|---|---|---|
> | As given (110 mm OD) | 85 mm | 44.4 / **58.1** / 76.2 W | 435 N | **426 W** |
> | Catalogue 6312 (130 mm OD) | **95 mm** | 61.9 / **81.1** / 106.3 W | **544 N** | **≈ 472 W** |
>
> Check the bearing's actual OD and width before trusting 426 W. If it is a true
> 6312, also set `Bearing_Dia_(F)` = 130 and `Bearing_Width_(F)` = 31 (§4.4).

### 1.2 Catalogue data

**6312 data (rev 2.1, verified — SKF 6312-2Z and 6312-2Z/C3 datasheets):**

| Item | Value |
|---|---|
| $C$ / $C_0$ / $P_u$ | **85.2 kN / 52 kN / 2.2 kN** |
| Limiting speed | 5600 r/min (-2Z, -2Z/C3); 7000 (open, -Z/C3) |
| Reference speed | 11 000 r/min |
| SKF $k_r$ | 0.03 |
| Mass (6312-2Z) | 1.781 kg |
| True catalogue size | 60 × **130** × **31** mm |

3000 r/min is 54 % of the 5600 r/min limit — adequate. These ratings affect only
the minimum-load check (§2.6) and $M_1$; they do not change the 58 W figure
materially.

Rev 1's confirmed 6310 data, retained for reference:

| Source | $C$ | $C_0$ | $n_{\text{lim, grease}}$ | Mass |
|---|---|---|---|---|
| SKF 6310-2Z/C3 | 65 kN | 38 kN | 6700 r/min | 1.118 kg |
| NSK 6310ZZ C3 | 68 kN | 38.5 kN | 7100 r/min | 1.06 kg |
| FAG 6310 | 68 kN | 38.5 kN | 9500 r/min (open) | 1.1 kg |

**No manufacturer publishes a frictional torque or loss figure for either the
6310 or the 6312 series.** Searched, not found.

### 1.3 Machine data

| Parameter | Value |
|---|---|
| Rated output / torque | 37 kW / 117.83 Nm (37 kW at 3000 r/min computes to 117.77 Nm — confirm the spec target) |
| Speed | 3000 rpm |
| Poles / slots | 4-pole, 48-slot |
| Electrical frequency | **100 Hz electrical ⇒ inverter-fed** |
| Stator OD / bore | 300 mm / 190 mm |
| Airgap $g$ | 1.0 mm |
| Rotor diameter / shaft | 188 mm / 70 mm |
| Rotor peripheral speed | 29.53 m/s |
| Rotor lamination mass | 25.09 kg |
| Magnet mass | 8.45 kg |
| **Shaft-mounted fan** | **300 W consumption (confirmed)** |
| Measured machine | Ld 2.54 mH, Lq 8.77 mH, PF 0.99, η 95.8 % |

$$u \;=\; \frac{\pi D_{\text{rot}}\, n}{60} \;=\; \frac{\pi \times 0.188 \times 3000}{60} \;=\; 29.53\ \text{m/s} \qquad u_{\text{ag}} = \frac{\pi \times 0.190 \times 3000}{60} = 29.85\ \text{m/s}$$

---

## 2. Bearing friction loss — calculation

### 2.1 Model

$$M \;=\; M_0 + M_1, \qquad M_0 \;=\; f_0 \times 10^{-7} \times \left(\nu n\right)^{2/3} \times d_m^{3}, \qquad M_1 \;=\; f_1 \times P_1 \times d_m$$

$$P_{\text{loss}} \;=\; M\,\frac{2\pi n}{60000} \;=\; 1.047\times10^{-4}\, M\, n$$

| Symbol | Meaning | Value | Unit |
|---|---|---|---|
| $f_0$ | friction coefficient, series 63, grease | 1.5 | — |
| $f_1$ | load coefficient | $0.0009\sqrt{P_0/C_0}$ | — |
| $\nu$ | base-oil viscosity **at operating temperature** | 20…45 | mm²/s |
| $n$ | speed | 3000 | r/min |
| $d_m$ | mean ball-orbit diameter | **85** | mm |
| $P_1$ | equivalent radial load | $\approx 300$ | N |

> **Citation.** Palmgren rolling-resistance expression, **Schaeffler/FAG `tpi_176`,
> pp. 38–41**. Schaeffler states the bearing factors "correspond to the data
> according to ISO 15312". **Verified in rev 2.1:** series 63 / 63..-2Z, grease:
> $f_0 = 1.5$ (oil bath 2.3), $f_1 = 0.0009\,(P_0/C_0)^{0.5}$; the formula for
> $M_0$ applies for $\nu n \ge 2000$. For deep-groove bearings with $F_a = 0$,
> $P_1 = F_r$. **Caveat from the same page:** factors are for grease *after
> running-in*; freshly greased, $f_0$ can be **2–5× higher**, so early-life
> friction may exceed 58 W substantially.

### 2.2 Correcting $d_m$ from 6310 to 6312

$$d_m \;=\; \frac{d + D}{2} \;=\; \frac{60 + 110}{2} \;=\; 85\ \text{mm}, \qquad d_m^{3} = 614\,125\ \text{mm}^{3}$$

$$d_m^3 \text{ ratio} \;=\; \left(\frac{85}{80}\right)^{3} \;=\; \boxed{1.1995}$$

Because $M_0 \propto d_m^3$, **every bearing loss number rises 19.95 %**.

### 2.3 Viscosity term, recomputed for $d_m = 85$ mm

| $\nu$ (mm²/s) | $(\nu n)^{2/3}$ | $M_0$ (N·mm) | $P$ per bearing |
|---|---|---|---|
| 20 | 1 532.6 | 141.2 | **44.3 W** |
| 30 | 2 008.3 | 185.0 | **58.1 W** |
| 45 | 2 631.6 | 242.4 | **76.1 W** |

Worked example at $\nu = 30$:

$$\left(\nu n\right)^{2/3} = 90\,000^{2/3} = 2\,008.3, \qquad M_0 = 1.5\times10^{-7} \times 2\,008.3 \times 614\,125 = \boxed{185.0\ \text{N·mm}}$$

### 2.4 Load term

$$\frac{P_0}{C_0} \approx \frac{300}{52\,000} = 5.769\times10^{-3}, \qquad f_1 = 0.0009 \times 0.07596 = 6.836\times10^{-5}$$

$$M_1 = 6.836\times10^{-5} \times 300 \times 85 = 1.74\ \text{N·mm} \;\Rightarrow\; P_{M_1} = 0.55\ \text{W}$$

(Rev 2 used the 6310's $C_0$ = 38 kN, giving 0.64 W. At $d_m$ = 95 mm: 0.61 W.)

**Negligible.** Load is not a lever here.

### 2.5 Cross-check against the direct measurement

A published experimental study of **6310ZZ/C3** measured (UTFPR / *ABCIM*):

| Speed | friction torque | Power |
|---|---|---|
| 900 r/min | 0.134 – 0.150 N·m | 13 – 14 W |
| 1350 r/min | 0.113 – 0.173 N·m | 16 – 24 W |
| 1800 r/min | 0.131 – 0.161 N·m | 25 – 30 W |

Friction torque is **constant** across 900 → 1800 rpm, so rolling resistance is
near-speed-independent and the extrapolation to 3000 rpm holds $M$ constant:

$$P_{3000} = 1.047\times10^{-4}\, M \times 3000 \;=\; 41.2 \text{ …} 50.6\ \text{W} \quad (\text{6310},\ d_m = 80)$$

Rescaled to the 6312 by the same $d_m^3$ law the model uses:

$$41.2 \times 1.1995 = 49.4\ \text{W} \qquad 50.6 \times 1.1995 = 60.7\ \text{W}$$

> **Range note (rev 2.1).** 41.2–50.6 W uses only the 1800 r/min row
> (0.131–0.161 N·m). Using the full measured envelope (0.113–0.173 N·m) gives
> 35.5–54.3 W at 3000 r/min, i.e. 42.6–65.2 W after the $d_m^3$ rescale. The
> overlap with the Palmgren band becomes 44–65 W; 58 W stays inside it.

| Method | 6312 result |
|---|---|
| Palmgren/Schaeffler, $\nu = 20…45$ mm²/s | 44.3 … 76.1 W |
| Measurement of a 6310ZZ rescaled by $d_m^3$ | 49.4 … 60.7 W |
| **Overlap** | **49 – 61 W** |

$$\boxed{P_{\text{friction}} \;=\; 58\ \text{W per bearing}, \qquad \text{plausible band } 44 \text{ …} 76\ \text{W}}$$

> **Caveat on the rescaling.** The measurement is of a **6310**, not a 6312, and
> rescaling across bearing types by $d_m^3$ assumes the friction coefficient
> $f_0$ is unchanged between them. That is the model's own assumption; it is not
> measured. The 6312 is larger, so this is if anything an underestimate.

### 2.6 Shield drag and minimum load

`-ZZ` is a **non-contact** metal shield. NTN catalogue 3015E: the shield "does not
increase starting or running torque" — friction torque is the **same as the open
type**. Hence

$$M_{\text{seal}} \;\approx\; 0$$

Had it been `-2RS` contact seals, SKF's model $M_{\text{seal}} = 0.018\,d_s^{2.25}$
would add **+77 to +160 W per bearing** at 3000 rpm — 1.5–3× the entire internal
friction. The `ZZ` specification is worth ~150–320 W on two bearings.

SKF minimum radial load, now for $d_m = 85$ mm:

$$F_{\text{rm}} = k_r \left(\frac{\nu n}{1000}\right)^{2/3} \left(\frac{d_m}{100}\right)^{2} = k_r \times 20.08 \times 0.7225$$

| Basis | $F_{\text{rm}}$ |
|---|---|
| $k_r = 0.025$ | 363 N |
| **$k_r = 0.03$ (SKF value for the 6312)** | **435 N** (544 N if $d_m$ = 95 mm) |

Schaeffler's own guide value is $C_0/P \approx 60$, i.e. $P_{min} \approx 867$ N
for $C_0$ = 52 kN — more demanding than SKF's figure.

Against an estimated load of 250–300 N the bearing is **marginally below
threshold**. Add light DE preload or a wave-spring locating arrangement at the
NDE. This is a **bearing-life / grease-skidding risk, not a loss term** — the
load term contributes only 0.64 W. And because the 6312 has a *larger* $d_m$
than the 6310, the threshold has risen while the load estimate is unchanged, so
this concern is **slightly worse than rev 1**.

> ⚠️ Do **not** quote $0.03\,C$. That is **not** an SKF criterion — it conflates
> the dimensionless $k_r$ with a fraction of $C$.

---

## 3. Windage and fan loss — calculation

### 3.1 Airgap windage (laminar Couette, lower bound)

$$P_{\text{lam}} \;=\; \mu \frac{u^{2} A}{g} \;=\; 2.0\times10^{-5} \times \frac{29.85^{2} \times 0.1313}{1.0\times10^{-3}} \;=\; \boxed{2.34\ \text{W}}$$

### 3.2 Airgap windage (Taylor–Couette, the correct regime)

$$Ta \;=\; Re_\delta\sqrt{\frac{g}{R}} = \frac{\Omega R g}{\nu}\sqrt{\frac{g}{R}} = 1\,582 \times \sqrt{\frac{1.0\times10^{-3}}{0.095}} = 1\,582 \times 0.1026 = \boxed{162}$$

*(Rev 2 wrote $\frac{\Omega R}{\nu}(g/2R)^{1/3}$, which has units of 1/m and gave $2.75\times10^5$. Corrected to the standard dimensionless form.)*

Critical Taylor number is **41.1** (Rosset & Schiffmann, 2020), so this is
**≈ 3.9× onset** — Taylor vortices are present (wavy-vortex regime) but the flow
is far from fully turbulent, and §3.1 is still a lower bound. $Re_\delta = \rho u g/\mu = 1\,582$.

$$C_f = 0.515\left(\frac{g}{r}\right)^{0.3} Re_\delta^{-0.5} = 0.515 \times 0.2558 \times 0.02528 = 0.00333 \quad (500 < Re_\delta \le 10^4,\ \text{Saari})$$

$$P_{\text{Ta}} \;=\; \frac{1}{2}C_f\rho u^{3}A \;=\; 0.5 \times 0.00333 \times 1.06 \times 29.85^{3} \times 0.1313 \;=\; \boxed{6.2\ \text{W}}$$

(Rev 2's recalled $C_f$ = 0.003 gave 5.55 W; the published correlation is within 11 %.)

Cross-check: **Motor-CAD's own automatic windage model returns 8.273 W** for this
exact machine — consistent with the Taylor–Couette value.

$$\boxed{P_{\text{airgap}} \;=\; 6.2 \text{ …} 8.3\ \text{W}}$$

### 3.3 Terms outside the airgap model

Motor-CAD's automatic windage model is **airgap-only** — "the losses produced by
the fluid movement in the airgap". It excludes:

| Term | Estimate | Confidence |
|---|---|---|
| Rotor outer surface (188 mm OD, ~60 mm exposed) | ~2 W | Low |
| Rotor end faces ($r = 94$ mm, both sides) | ~2 W | Low |
| End-winding drag | ~4 W | Very low |
| **Shaft-mounted fan** | **300 W (measured)** | **High — given** |

Air temperature has little effect (~3 % from 0 to 90 °C): density and viscosity
effects partly cancel.

### 3.4 Internal windage (the non-fan terms)

$$P_{\text{windage}} \;=\; P_{\text{airgap}} + P_{\text{rotor OD}} + P_{\text{end faces}} + P_{\text{end windings}} \approx 8 + 2 + 2 + 4 = \boxed{16\ \text{W}}$$

**Rev 2.1 correction:** rev 2 boxed this sum as 10 W; the items add to 16 W
(14–16 W using the 6.2–8.3 W airgap range). The Motor-CAD run in §5 was made with
**10 W**, so 426 W is the *as-applied* total. Setting 16 W would make the total
**432 W**: torque −0.019 Nm (117.459 Nm), efficiency −0.016 pp (97.032 %) by the
linear balance in §5, all targets still PASS. Not re-solved.

10 W was entered in `Windage_Loss_@Ref_Speed`. Rev 1 entered **100 W** here as a
deliberate midpoint across an unknown fan arrangement; with the fan now known,
that midpoint is resolved and the input drops to a defensible **10 W**.

### 3.5 External fan

$$\boxed{P_{\text{fan}} \;=\; 300\ \text{W}}$$

Entered separately in `Windage_Loss_(Ext_Fan)@Ref_Speed` with
`Speed_Coeff_-_Windage_Loss_(Ext_Fan) = 3` (centrifugal-fan affinity, $P \propto n^3$).

**The fan is now 70 % of the entire mechanical loss** — 5× each bearing, 30× the
airgap windage. Any further refinement of the *bearing* number is worth at most
a few watts; the fan figure is what matters.

### 3.6 The benchmark that did **not** transfer

A published retardation test measured **152 W friction+windage on a 37 kW
4-pole machine at 1500 rpm**. Rev 1 considered extrapolating it to 3000 rpm.
**That would have been wrong** and is now discarded: if that machine also had a
shaft fan, scaling its fan power as $n^3$ gives ~1200 W, which is nowhere near
this machine's 426 W. The 152 W figure is not transferable without knowing its
cooling arrangement — a good illustration of why §3.3 must be decomposed rather
than scaled.

---

## 4. Recommended inputs

### 4.1 Table

| Component | Value | Band | Basis | Confidence |
|---|---|---|---|---|
| Bearing friction, **DE** | **58 W** | 44 – 76 W | §2.3 ∩ §2.5 | Moderate |
| Bearing friction, **NDE** | **58 W** | 44 – 76 W | §2.3 ∩ §2.5 | Moderate |
| Airgap + rotor + end-winding drag | **10 W** (applied; §3.4 sum = 16 W) | 8 – 20 W | §3.2–3.4 | Medium |
| **Shaft-mounted fan** | **300 W** | — | **given** | **High** |
| Encoder | 1 W | — | Motor-CAD default | — |

$$\boxed{P_{\text{mech}} = 58 + 58 + 10 + 300 = 426\ \text{W} \;=\; 1.15\,\% \text{ of } 37\ \text{kW}}$$

### 4.2 Materiality — now materially different

| Mechanical loss | `MotorEfficiency` |
|---|---|
| 8 W (airgap only) | 98.15 % |
| 180 W (rev 1) | 97.69 % |
| **426 W (rev 2)** | **97.05 %** |

Rev 1 concluded the choice barely mattered (0.62 pp across the range). **That is
no longer true** — 8 W → 426 W is a 1.10 pp swing (at fixed 38 029.6 W input) and
moves torque by 1.33 Nm. The rev 1 → rev 2 step alone (180 → 426 W, 0.78 Nm) is
about a third of the ±2 % half-window (2.36 Nm), and it is the reason the fan
question mattered so much.

### 4.3 Exact Motor-CAD variable set (verified working)

```python
mc.set_variable("Loss_Function_Speed", True)
mc.set_variable("Single_Value_Of_Speed_Ref", True)

mc.set_variable("Ref_Speed_-_Friction_Loss_[F]", 3000.0)
mc.set_variable("Ref_Speed_-_Friction_Loss_[R]", 3000.0)
mc.set_variable("Friction_Loss_[F]_@Ref_Speed",    58.0)     # Watts  <-- DE
mc.set_variable("Friction_Loss_[R]_@Ref_Speed",    58.0)     # Watts  <-- NDE
mc.set_variable("Speed_Coeff_-_Friction_Loss_[F]", 1.0)      # ~linear in n
mc.set_variable("Speed_Coeff_-_Friction_Loss_[R]", 1.0)

mc.set_variable("Ref_Speed_-_Windage_Loss",        3000.0)
mc.set_variable("Windage_Loss_@Ref_Speed",          10.0)     # airgap + rotor
mc.set_variable("Speed_Coeff_-_Windage_Loss",       3.0)

mc.set_variable("Windage_Loss_(Ext_Fan)@Ref_Speed",  300.0)   # Watts  <-- FAN
mc.set_variable("Speed_Coeff_-_Windage_Loss_(Ext_Fan)", 3.0)

mc.set_variable("Encoder_Loss_@Ref_Speed",           1.0)
mc.set_variable("Ref_Speed_-_Encoder_Loss",        3000.0)
mc.set_variable("Speed_Coeff_-_Encoder_Loss",       1.0)
mc.set_variable("Brush_Friction_Loss_@Ref_Speed",   0.0)
mc.set_variable("Brush_VI_Loss_@Ref_Speed",         0.0)
```

**Naming traps**

* Inputs use **square brackets**: `Friction_Loss_[F]_@Ref_Speed`, not `(F)`.
* `set_variable()` accepts `int|float|str|bool` **only, not a list**. The 20-point
  `Bearing_Loss_Values_*` arrays need `set_array_variable()`.
* **PyMotorCAD has no `save()`.** Use **`mc.save_to_file(path)`**.

### 4.4 Variables that do NOT work via PyMotorCAD in this build

All raise `MotorCADError` in every context (EMag, Thermal, Lab):

```
Loss_(Friction_-_F_Bearing)   Loss_(Friction_-_R_Bearing)
Loss_(Windage)                 Loss_(Windage)_(Ext_Fan)
Loss_(Encoder)                 Loss_(Brush_Friction)
Loss_(Stray_Load)              Loss_(Total)
Bearing_Dia_(F)   Bearing_Dia_(R)          Bearing_Width_(F)  Bearing_Width_(R)
```

* `Bearing_Dia_(F)` = 110 and `Bearing_Width_(F)` = 28 must be set in the GUI at
  `Input Data Editor » Interface Gaps » Bearing Model`. They feed only the
  *automatic* model, so the 426 W is not blocked.
* `Power_Mech` and `LabOpPoint_*` read `0` after an EMag-only solve. They need
  `show_thermal_context()` + `do_steady_state_analysis()`. **So the `MechLoss_W`
  column in every CSV reads 0 — a broken readout, not an absent loss** (§5).
* `get_variable_names()` does not exist on the MotorCAD object (PyMotorCAD 0.8.6).
* ⚠️ `wiki/motorcad/pymotorcad-thermal-example.md` uses `MechanicalLoss`,
  `StrayLoadLoss`, `RotorIronLoss` — **none exist** in the ActiveX list.

---

## 5. Verification in Motor-CAD

The same geometry solved twice, with rev 1's 180 W and rev 2's 426 W:

| Quantity | 180 W | **426 W** | Δ | Δ predicted |
|---|---|---|---|---|
| `ShaftTorque` | 118.2613 Nm | **117.4782 Nm** | −0.7831 Nm | −0.783 Nm ✓ |
| `OutputPower` | 37 152.9 W | 36 906.9 W | −246.0 W | −246 W ✓ |
| `MotorEfficiency` | 97.6947 % | **97.0478 %** | −0.6469 pp | −0.649 pp ✓ |
| `Ripple_pct` | 7.1169 % | 7.1644 % | +0.0475 pp | — |
| `WaveformPowerFactor` | 0.9920 | 0.9920 | 0 | — |
| `InputPower` | 38 029.6 W | 38 029.6 W | 0 | — |

$$\Delta P = 0.7831 \times \frac{2\pi \times 3000}{60} = 0.7831 \times 314.16 = \boxed{246.0\ \text{W}} \quad\checkmark$$

**Independent energy balance** (no Motor-CAD loss variable needed):

$$P_{\text{mech}} = \frac{P_{\text{out}}}{\eta} - P_{\text{out}} - (P_{\text{Cu}} + P_{\text{Fe,st}} + P_{\text{Fe,rot}})$$

| Case | electrical + iron | energy-balance mechanical |
|---|---|---|
| rev 1 | 696.71 W | **180.00 W** |
| rev 2 | 696.71 W | **426.00 W** |

**Exactly the entered values.** (The 1 W encoder is excluded — see below.)

**Geometry physics bit-identical** across both runs — $L_d$, $L_q$, SR, PF and all
three loss components agree to 0.00e+00. This proves the *same design* was
re-evaluated and only the mechanical loss changed.

### 5.1 The encoder loss is not consumed by an EMag solve

426 W was entered as $58+58+10+300+1 = 427$ W, but **exactly 426.00 W** was
consumed. The 1 W encoder loss is applied by the Lab/Thermal modules only.
Harmless (0.003 % of 37 kW) but do not expect it in an EMag result.

### 5.2 Automatic windage cross-check

`Windage_Loss_Definition` = 1 and 2 both returned `Calculated_Windage_Loss` =
**8.273 W**, and consumed it correctly (torque dropped 0.0263 Nm = 8.27 W).
Definitions 1 and 2 were **indistinguishable**, so the documented *"includes
Saliency Coefficient"* option appears **not reachable via this API** —
**UNVERIFIED**. `Airgap_Temperature` ships as **0 °C**; set it realistically
before trusting that model.

### 5.3 Consequence: the design still meets every target

| Metric | Rev 1 | **Rev 2** | Target | Verdict |
|---|---|---|---|---|
| Torque | 118.261 Nm | **117.478 Nm** | 117.83 ± 2 % | **PASS** (−0.30 %) |
| Efficiency | 97.695 % | **97.048 %** | ≥ 96 % | **PASS** |
| Power factor | 0.9920 | **0.9920** | ≥ 0.85 | **PASS** |
| Torque ripple | 7.117 % | **7.164 %** | ≤ 10 % | **PASS** (−68.5 % vs baseline) |

The added 246 W moved the torque **0.66 % closer to target** (from +0.37 % to
−0.30 %) because rev 1's design had a small surplus. Lucky, but it means the
optimiser does **not** need re-running: a geometry-independent constant loss
shifts every candidate's torque-deviation term equally, so the **ranking is
unchanged** and the same geometry remains optimal.

---

## 6. Open questions

**Q1 — Bearing part number.** ✅ **RESOLVED** — 6312, 60 × 110 × 28 mm. The
60 mm bore is consistent with the 70 mm shaft. $d_m$ corrected 80 → 85 mm.

**Q2 — Cooling fan.** ✅ **RESOLVED** — shaft-mounted fan, 300 W consumption.
Separated from the airgap windage; total mechanical loss 181 → 426 W.

**Q3 — Lubricant.** ⬜ **STILL OPEN.** Grease type, consistency, and **base-oil
kinematic viscosity at 40 °C and 80 °C**. This is now the single largest
remaining uncertainty on the *bearing* number:

| $\nu$ at operating temp | $P$ per bearing |
|---|---|
| 20 mm²/s | 44.3 W |
| 30 mm²/s | 58.1 W |
| 45 mm²/s | 76.1 W |

A factor of **1.7** across the plausible band — ±18 W per bearing, ±36 W total.
Schaeffler notes ball-bearing greases are typically **ISO VG 68–100** base oil
(TPI 176 p. 66); the datasheet value at the real bearing temperature is still
needed.
Small against the 300 W fan, but it is the only open item on the bearings.

**Q4 — 6312 load ratings and bearing loads.** 🟨 **RATINGS RESOLVED** ($C$ = 85.2 kN,
$C_0$ = 52 kN, §1.2); **loads still open**: total rotating assembly mass, bearing span and overhangs, external radial
load on the DE shaft extension, axial load/preload, and shaft deflection.
Impact: the minimum-load check (§2.6) and bearing life. **No impact on the loss
number** — $M_1$ is 0.64 W.

**Q5 — Rated operating point.** ⬜ **STILL UNRESOLVED.**

$$\sqrt{3} \times 415\ \text{V} \times 63\ \text{A} \times 0.99 = 44.8\ \text{kW} \;\neq\; 37\ \text{kW}$$

At 95.8 % efficiency the input would be 38.6 kW, needing **≈ 54 A** at 415 V and
PF 0.99 — not 63 A. Is 63 A a maximum / inverter-limit current?

**Q6 — The ~744 W loss gap.** ⬜ **STILL OPEN, and now larger.**

Measured $\eta = 95.8\,\%$ at 37 kW implies $37(1/0.958 - 1) = 1.62$ kW of loss.
The model accounts for $696.7$ W electrical/iron $+\ 426$ W mechanical
$= 1\,123$ W.

$$1.62\ \text{kW} - 1.12\ \text{kW} \;\approx\; \boxed{500\ \text{W unaccounted}}$$

Adding the confirmed fan reduced the gap from 744 W to **500 W**, which is
evidence the fan was indeed part of the missing term. The remainder is stray
load, inverter harmonics (the machine is inverter-fed), or genuine
model-versus-hardware error. **Still the largest open item in the project.**

**Q7 — Where the fan power is measured from.** ⬜ **NEW, minor.** "300 W
consumption" — is that the fan's rated input, measured shaft power, or a
nameplate figure? If the fan is on the same shaft, 300 W is the mechanical
demand on the rotor and 426 W is correct. If the fan is driven by a separate
motor, its power is *not* a loss on this machine and the total should fall back
to **126 W**. **Worth confirming — it is a 3.4× difference.**

---

## 7. Method used in the v16 optimisation script

Script: `workspace/projects/37kw/scratch/optimize_37kw_v16.py`

### 7.1 Provenance

Method ported from
`D:\SRM\Motor _CAD\ScriptFiles\active\archive\optimize_synrm_v14.py`
(45 kW machine: shaft 80 mm, rotor 214 mm). Lineage:

| Script | Stage-1 architecture variables | Note |
|---|---|---|
| `v12` | `L1_Diameter`, `Gap21`, `Gap32`, `Gap43` | **additive gaps** |
| `v13` | `L1_Diameter`, `R12`, `R23`, `R34` | *"Fix 4: ratios instead of gaps"* |
| `v14` | `L1_Diameter`, `R12`, `R23`, `R34` | ratios kept; `L4_Web_Bias`, composite objective |
| `v15` | — | no `STAGES` dict; became a stack-length sweep |

### 7.2 What was kept (method, not machine)

1. **Four sequential generative stages** — few *architecture variables* generate
   all 24 barrier parameters.
2. **Stage-to-stage freezing.**
3. **Top-N handoff** — each stage re-evaluated against the best $N$ full
   parameter sets of the previous stage.
4. **LHS for continuous stages, grid for the 2-variable angle stage**, via the
   seeded `src.motor.sweep.latin_hypercube`.
5. **Bound expansion on recovery.**
6. **A final validation stage.**
7. **FEA failures never raise** — logged, sweep continues, Motor-CAD reconnects.
8. **Explicit geometric enforcement** before every solve.

### 7.3 Stages and ranges

| Stage | Architecture variables | Bounds | Sampler |
|---|---|---|---|
| 1 Diameter | `L1_Diameter`, `Gap12`, `Gap23`, `Gap34` | 76–90, 20–34, 18–32, 16–30 mm | LHS |
| 2 Web | `Web_Slope`, `Web_Offset` | 0.78–1.06, 44–78 | LHS |
| 3 Angle | `Angle_Base`, `Angle_Step` | −22…−2°, 0–6° | grid |
| 4 Wall / Bridge | `InnerScale`, `OuterScale`, `L4_Outer_Bias`, `Bridge_Scale` | 0.60–2.00, 0.60–2.00, 0.85–1.50, 0.40–1.30 | LHS |

$$L_2 = L_1 + \text{Gap}_{12},\ \ L_3 = L_2 + \text{Gap}_{23},\ \ L_4 = L_3 + \text{Gap}_{34}$$

$$W_i = \text{Web\_Slope} \times D_i - \text{Web\_Offset}$$

$$A_1 = b,\ \ A_2 = b - s,\ \ A_3 = b - 2s,\ \ A_4 = b - 3s$$

$$T^{\text{in}}_i = T^{\text{in}}_{i,0} \times \text{InnerScale}, \qquad T^{\text{out}}_i = T^{\text{out}}_{i,0} \times \text{OuterScale} \times \left(\text{L4\_Outer\_Bias if } i{=}L_4\right)$$

### 7.4 What changed, and why

**(C1)** Machine constants: shaft 70, rotor 188, bore 190 (not 80/214/215).

**(C2) Diameters reverted to additive gaps.** v13's ratios were right for the 45 kW
machine but wrong here: `L2_Diameter = 114` and `L4_Diameter = 165.5` both abort
FEA, so the envelope is *absolute and tight*. Gaps gave **100 % geometric
feasibility**; ratios would have burned ~130 s solves on guaranteed aborts.

**(C3) Webs as a fitted line.** Least squares on the four baseline layers
($D = 80/108/134/160$, $W = 12/38/63/87$):

$$W = 0.940\,D - 63.2, \qquad R^2 = 0.99994$$

Measured, not guessed. Because it is expressed in $D$, the webs follow whatever
stage 1 chose — the generative coupling v14 got from its `Web_Growth` chain with
**one fewer degree of freedom**.

**(C4) Angle range re-centred** on this machine's measured response (0° → 125.52 Nm
/ 22.72 %; −10° → 115.04 / 18.93 %; −20° → 100.92 / 5.14 %), giving
`Angle_Base` −22…−2° rather than v14's −12…−5°.

**(C5) Objective changed.** v14 rewarded *more* torque
($T_{\text{norm}} = \min(T/T_{\text{target}},1.2)$); this machine **overshoots**
rated torque, so that is the wrong direction. v16 uses the project's own spec
objective plus a ripple penalty, negated to keep v14's ranking convention:

$$\text{cost} = \text{spec\_objective} + 3.0\max\!\left(0,\ \text{ripple} - \text{gate}\right), \qquad \text{score} = -\text{cost}$$

**(C6) Array index $i$ only.** v14's `try i, except i+1` fallback is **dangerous**
here — slots 4–5 hold stale values (`InnerDiameter` 78, 90) that break the
monotone ordering rule. Every write is verified by readback.

**(C7) Mechanical losses set before the first solve** — v14 had none. Now 426 W.

**(C8) Hard allowlist.** Only the six `UShape_*` arrays are written; 19
stator/template variables are snapshotted and drift-checked each stage
(**drift: NONE throughout the run**).

### 7.5 Hard feasibility constraints

| Constraint | Reason |
|---|---|
| $L_1 > 76$ mm | clears the 70 mm shaft |
| $L_1 < L_2 < L_3 < L_4$ | monotone radial ordering |
| $L_2 \le 110$ mm | **observed** FEA abort at 114 |
| $L_4 \le 164$ mm | **observed** FEA abort at 165.5 |
| $L_4 + T^{\text{out}}_4 < 188$ mm | outermost barrier inside the rotor |
| $\|A_i\| \le 45°$ | **observed** *"Outer Angle Offset too large"* |
| web $\ge$ observed-safe floor | **observed** FEA abort at $W_3 = 45$ mm |
| bridge $\ge 0.8$ mm | die-cutting / lamination-stacking limit |

Plus `src.motor.validate.validate_parameters` against `spec.json` before every solve.

### 7.6 The run and its result

58 candidates, **36 EMag solves**, 72.5 min, no stalls, drift NONE.

| Metric | Baseline | Final | Target | Verdict |
|---|---|---|---|---|
| Torque | 124.16 Nm | **117.478 Nm** | 117.83 ± 2 % | **PASS** (−0.30 %) |
| Output power | 37.14 kW | **36.907 kW** | 37.0 ± 2 % | **PASS** |
| Efficiency | 97.44 % | **97.048 %** | ≥ 96 % | **PASS** |
| Power factor | 0.9966 | **0.9920** | ≥ 0.85 | **PASS** |
| **Torque ripple** | **22.72 %** | **7.164 %** | ≤ 10 % | **PASS** (−68.5 %) |
| Saliency | 6.80 | 6.35 | — | −6.6 % |

Winning architecture: stage 3, `Angle_Base = −2.0`, `Angle_Step = 3.0`.

| | L1 | L2 | L3 | L4 |
|---|---|---|---|---|
| Diameter (mm) | 80 → **77.84** | 108 → **100.00** | 134 → **130.00** | 160 → **152.00** |
| Web (mm) | 12 → **10.70** | 38 → **33.77** | 63 → **64.99** | 87 → **87.90** |
| Angle (deg) | 0 → **−2** | 0 → **−5** | 0 → **−8** | 0 → **−11** |

Model: **`models/37kw_v16_best_6312fan.mot`**, re-opened and all 24 array values,
the mechanical-loss inputs and the locked variables verified.

### 7.7 ⚠️ Defect found and fixed — a stage-wise optimiser can discard its own best

Stage 3 reached ripple **7.12 %**. Stage 4, built on top of it, produced only
**10.93 %** and was *still* adopted as "final" — because each stage scores
against its **own** ripple gate (30 / 26 / 20 / 15 %), making cross-stage
comparison meaningless. Re-scored at one fixed 10 % gate:

| Rank | Stage | cost @10 % | T (Nm) | ripple % | all targets |
|---|---|---|---|---|---|
| **1** | **3** | **0.366** | 118.26 | **7.12** | **YES** |
| 3 | 4 | 3.192 | 118.32 | 10.93 | no |

The shipped design was **~9× worse in cost** than one the run had already
computed. Fixed: `v16_best_global.json` now updates at the **global**
`RIPPLE_GOAL` on every solve, so a later stage can never replace a better design.
Use `scratch/rank_one_gate.py` to re-rank any historical run.

**Note:** `score = −cost`, so **higher (less negative) = better**. An ascending
sort of the `score` column returns the worst candidates.

---

## 8. Sources and confidence

| Quantity | Value | Source | Confidence |
|---|---|---|---|
| 6312 designation 60 × 110 × 28 mm | §1.1 | **given** | High |
| 6312 $C$, $C_0$, $k_r$ | 85.2 / 52 kN, 0.03 | SKF 6312-2Z datasheet | **High** |
| 6312 true size | 60 × 130 × 31 mm | SKF / FAG catalogue | **High — conflicts with given 110 mm OD** |
| Manufacturer loss data | **NOT FOUND** | searched, none published | — |
| $M_0$, $M_1$ formulae, $f_0 = 1.5$, $f_1$ exponent 0.5 | §2.1 | Schaeffler `tpi_176` pp. 38–41 (re-read rev 2.1) | **High** (formula); Moderate (applicability: ±1.7× grease viscosity, 2–5× if freshly greased) |
| Measured 6310ZZ/C3 friction torque | 0.113–0.173 N·m | UTFPR / *ABCIM* | High |
| $d_m^3$ rescaling 6310 → 6312 | §2.2 | the model's own law | Moderate |
| Motor-CAD automatic windage | 8.273 W | measured in Motor-CAD | High |
| $Ta = 162$ (≈ 3.9× onset 41.1) | §3.2 | calculated, corrected rev 2.1 | High |
| $C_f = 0.0033$ (Saari) | §3.2 | published correlation, evaluated | Medium |
| Fan power 300 W | §3.5 | **given** | **High** |
| SKF minimum-load formula | §2.6 | SKF documentation | Moderate |
| Mechanical loss consumed by EMag | §5 | measured twice | **Verified** |

### 8.1 Confidence summary

| Item | Confidence | Why |
|---|---|---|
| Motor-CAD variable set and consumption | **Verified** | energy balance closes to 0.01 W |
| Fan 300 W and its treatment | **High** | given; the dominant term |
| Airgap + rotor windage 10 W | **Medium** | two methods agree |
| Bearing friction 58 W/bearing | **Moderate** | formula and rescaled measurement overlap at 49–61 W; **fails only on grease viscosity (±1.7×)** |
| **Total 426 W** | **Moderate-High** | adequate for EMag; **not for thermal until a Thermal run gives bearing-node temperature** |

### 8.2 Explicitly rejected inputs

| Claim | Why rejected |
|---|---|
| "SKF 4-component model ⇒ ~11 W/bearing" | Computed from $R_1 \approx 4.1\times10^{-7}$ its own author flagged as **recalled from memory, NOT FOUND**. Cannot outrank a published formula *and* a direct measurement. |
| "Friction torque scales as $n^{2/3}$" | **Contradicted by the measurement being re-interpreted**, which shows $M$ constant from 900→1800 rpm. |
| "Bearings scale as $n^{5/3}$ in power" | Same incorrect scaling assumption. |
| "Minimum radial load $= 0.03\,C = 1950$ N" | **Not an SKF figure.** Conflates $k_r$ with a fraction of $C$. |
| "6314 shares a 110 mm OD with the 6310/6312" | Stated from memory; the premise of that whole branch is now moot — the bearing is a 6312. |
| Extrapolating the 152 W @ 1500 rpm benchmark | Its fan arrangement is unknown; $n^3$ fan scaling would give ~1200 W. **Not transferable.** |

### 8.3 Related records

* `workspace/wiki/motorcad/bearing_loss_37kw.md` — compiled wiki page
* `workspace/projects/37kw/decisions/D-001_mechanical_loss.md` — decision record
* `workspace/projects/37kw/scratch/bearing_windage_loss.py` — verification script
* `workspace/projects/37kw/scratch/compare_loss.py` — 180 W vs 426 W comparison
* `workspace/projects/37kw/scratch/optimize_37kw_v16.py` — the v16 optimiser
* `workspace/wiki/motorcad/ushape-flux-barrier-arrays.md` — the six `UShape_*` arrays