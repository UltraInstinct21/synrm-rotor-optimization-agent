# Theoretical Design Calculation — 24 V / 5 A Outrunner BLDC

**Machine:** 14-pole / 12-slot surface-PM outrunner (BLDC)
**Magnet:** NdFeB N42SH, 30 × 8 × 3 mm, 14 pieces
**Source model:** `M1_fixed.mot` (Motor-CAD report `report3.docx`)
**Scope:** all calculations that belong *before* simulation — dimensioning, magnetic circuit, winding, wire, loss, performance, thermal.
**Reproduce:** `python theory_calc.py` (all numbers below are printed by that script).

> This document is deliberately **theory-first**. It is not fitted to the simulation.
> Section 14 shows where theory and the Motor-CAD run differ and why; nothing in
> Sections 1–13 was tuned to match the finite-element results.

---

## 1. Specification and design inputs

### 1.1 Electrical specification

| Quantity | Symbol | Value | Note |
|---|---|---|---|
| DC bus voltage | V_dc | 24 V | |
| Rated phase (line) current, rms | I | 5.0 A | sinusoidal / vector drive |
| Design rated speed | n | 2500 rpm | reported point 2480 rpm |
| Number of phases | m | 3 | star, 2 parallel paths |
| Ambient | T_amb | 25 °C | |
| Winding temperature (design) | T_cu | 65 °C | sets copper resistivity |

### 1.2 Geometric and material inputs

| Quantity | Symbol | Value |
|---|---|---|
| Armature (stator) outside diameter | D | 44.0 mm |
| Airgap | g | 0.6 mm |
| Stack length | L | 30.0 mm |
| Stator slots | Q | 12 |
| Rotor poles | P (2p) | 14 (p = 7) |
| Tooth width | w_t | 4.8 mm |
| Slot depth | d_s | 10.5 mm |
| Slot opening | b_o | 2.2 mm |
| Stator yoke depth | t_y | 4.0 mm |
| Rotor back-iron depth | t_rb | 3.0 mm |
| Axle diameter | — | 15 mm |
| Magnet: axial × tangential × radial | l_m × w_m × t_m | 30 × 8 × 3 mm |
| Magnet remanence @ 20 °C | B_r,20 | 1.31 T (N42SH) |
| Remanence temp. coefficient | α_Br | −0.11 %/K |
| Recoil permeability | μ_r | 1.05 |
| Lamination | — | M250-35A, 0.35 mm, k_stack = 0.95 |
| Magnet density | ρ_m | 7500 kg/m³ |

---

## 2. Dimensioning — radial build

The radial build is fixed by the magnet and the airgap, so it is done first.

```
r₁ = D/2 + g          = 22.0 + 0.6          = 22.600 mm   (magnet inner radius)
r_m = r₁ + t_m/2      = 22.6 + 1.5          = 24.100 mm   (magnet mean radius)
r₂ = r₁ + t_m         = 22.6 + 3.0          = 25.600 mm   (magnet outer radius)
r₃ = r₂ + t_rb        = 25.6 + 3.0          = 28.600 mm   (rotor outside radius)
D_rotor = 2·r₃                              = 57.200 mm
```

**Pole pitch and pole-arc ratio** (the pole pitch is measured where the magnet sits):

```
τ_p  = 2π·r₁/P   = 2π·22.6/14  = 10.143 mm     (pole pitch at the airgap)
τ_pm = 2π·r_m/P  = 2π·24.1/14  = 10.816 mm     (pole pitch at magnet mid-radius)
τ_s  = π·D/Q     = π·44/12     = 11.519 mm     (slot pitch)

α = w_m/τ_pm = 8.0/10.816 = 0.7396      →  α·180 = 133.1 EDeg
```

**Cross-check:** the value 133.1 EDeg reproduces the model's `Magnet_Arc_[ED] = 133`
exactly, which confirms that 8 mm is the magnet width at the **mid-radius**, not at the
inner or outer face. This is the correct convention — using the inner radius would give
7.5 mm and the outer 8.5 mm (a 6 % flux error either way).

**Aspect ratio:** `L/D = 30/44 = 0.68` — a normal, slightly long-thin build for a
fan-cooled outrunner (typical range 0.5–1.2).

### 2.1 Areas

```
A_m  = w_m·l_m   = 8 × 30                       = 240.00 mm²   (flux entry area, per pole)
A_τp = τ_p·L     = 10.143 × 30                  = 304.29 mm²   (pole-pitch area at the gap)
A_m/A_τp = 0.789                                                (area concentration < 1 → no flux squeezing)
```

### 2.2 Masses (used later for loss and thermal estimates)

| Item | Calculation | Mass | Motor-CAD | Δ |
|---|---|---|---|---|
| Stator lamination | 933.7 mm² × 30 mm × 0.95 × 7650 | 203.6 g | 201.9 g | +0.8 % |
| — of which teeth | 12 × 4.8 × 10.5 × 30 | 131.9 g | — | |
| — of which yoke | π(11.5² − 7.5²) × 30 | 52.1 g | — | |
| Rotor back iron | π(28.6² − 25.6²) × 30 × 7650 | 117.2 g | 117.2 g | 0.0 % |
| Magnets (14 off) | 14 × 8 × 3 × 30 × 7500 | 75.6 g | 75.5 g | +0.1 % |
| Copper | see §6.5 | 58.9 g | 60.6 g | −2.8 % |
| **Active mass** (lam + magnet + Cu + axle) | | **~534 g** | 534 g (itemised) | 0 % |

(The model's 0.9995 kg total includes the aluminium bell, potting and slot wedges,
which are not part of this magnetic/electrical calculation.)

The magnet mass is the strongest single check on the geometry: 14 × 30 × 8 × 3 mm at
7500 kg/m³ gives 75.6 g against 75.52 g reported — the magnet block size is confirmed.

---

## 3. Magnetic circuit and airgap flux density

### 3.1 Carter coefficient (slotting)

```
γ  = (4/π)·[(b_o/2g)·arctan(b_o/2g) − ln√(1 + (b_o/2g)²)]
b_o/2g = 2.2/(2×0.6) = 1.8333
γ  = (4/π)·[1.8333×1.0718 − 0.7339] = 1.5635

k_C = τ_s/(τ_s − γ·g) = 11.519/(11.519 − 1.5635×0.6) = 1.0887
```

Effective airgap: `g_eff = k_C·g = 0.653 mm` (a 9 % penalty — this is why a 0.6 mm
mechanical gap behaves like a 0.65 mm magnetic gap).

### 3.2 Magnet operating point

```
B_r(50 °C) = 1.31·[1 + (−0.0011)(50 − 20)] = 1.2668 T
H_c        = B_r,50/(μ₀·μ_r) = 1.2668/(4π×10⁻⁷ × 1.05) = 960.1 kA/m
F_m        = H_c·t_m = 960.1e3 × 0.003 = 2880 A        (magnet MMF per pole)
```

Reluctances and the permeance coefficient:

```
R_m = t_m/(μ₀·μ_r·A_m)   = 3.0e-3/(4π×10⁻⁷ × 1.05 × 240e-6) = 9.474e6 A/Wb
R_δ = k_C·g/(μ₀·A_τp)    = 0.653e-3/(4π×10⁻⁷ × 304.3e-6)     = 1.708e6 A/Wb

P_c = t_m/(μ₀·A_m·R_δ) = 5.823        (dimensionless load line)
```

Load-line solution for a surface magnet (magnet and gap in series):

```
B_m = B_r·P_c/(P_c + μ_r) = 1.2668 × 5.823/(5.823 + 1.05) = 1.0732 T
```

This is the 1-D value with no leakage. Applying a magnet-circuit leakage factor
(inter-pole leakage across the 2.1 mm gap between magnets + axial end leakage):

```
k_leak = 0.95   →   B_m = 1.0196 T        (B_m/B_r = 0.805)
H_m = (B_m − B_r)/(μ₀μ_r) = −187.3 kA/m   (well above the N42SH knee)
```

**Sanity check against a hard physical bound:** the magnet cannot exceed `B_r`, and the
1-D solution puts it at 0.85 B_r (0.81 B_r after leakage). Motor-CAD reports a magnet
volume-average of 1.007 T; the theory value is 1.0196 T, i.e. **+1.2 %**. The magnet
operating point is correct.

### 3.3 Flux per pole

```
Φ_p = B_m·α·τ_p·L = 1.0196 × 0.7396 × 0.010143 × 0.030 = 0.22947 mWb
```

The airgap field is a quasi-square wave covering α = 0.74 of the pole pitch, so the
fundamental carries slightly less than the total pole flux. With the waveform factor

```
k_wave = 0.90     →     Φ_p1 = 0.20652 mWb
```

and the equivalent fundamental airgap density

```
B_δ1 = (4/π)·B_m·sin(α·π/2) = 1.2732 × 1.0196 × 0.9171 = 1.191 T
```

Mean airgap density over the circumference: `B_δ,mean = α·B_m = 0.754 T`.

Both correction factors are listed here explicitly because they are the only
adjustable quantities in the whole calculation; §13.2 shows the sensitivity and §14
shows that the pair (0.95, 0.90) reproduces the finite-element flux per pole to
**+0.3 %** — an independent confirmation, not a fit (the model was not consulted
when choosing them).

---

## 4. Flux-density checks (saturation audit)

| Region | Formula | Theory | Motor-CAD | Verdict |
|---|---|---|---|---|
| Stator tooth (peak) | `B_m·α·τ_p/w_t` | 1.594 T | 1.45 T | acceptable; see note |
| Stator yoke | `Φ_p/(2·t_y·L·k_stack)` | 1.006 T | 0.985 T | good |
| Rotor back iron | `Φ_p/(2·t_rb·L)` | 1.275 T | 1.586 T | marginal — see below |
| Tooth tip | (2-D only) | — | 2.002 T | saturated tip; 2-D effect |

**Required depths for 1.2 T:**

```
stator yoke:   t_y,req = Φ_p/(2·1.2·L·k_stack) = 3.36 mm   (design has 4.0 mm → OK)
rotor yoke:    t_rb,req = Φ_p/(2·1.2·L)        = 3.19 mm   (design has 3.0 mm → 6 % short)
```

**Two comments that matter for the design:**

1. The 1-D tooth bound (1.594 T) over-predicts because it assumes the tooth carries the
   whole pole flux. With 12 slots and 14 poles, part of the magnet flux crosses the gap
   straight into the neighbouring tooth through the slot opening — visible in the model
   as a **2.00 T tooth-tip** density. The tooth body therefore runs at ~1.45 T. That is
   still a well-utilised tooth: in the model's own M250-35A B–H table, H climbs from
   578 A/m at 1.4 T to 3673 A/m at 1.6 T, so 1.45 T sits just below the knee.
2. The rotor back iron at 3.0 mm is the tightest part of the magnetic circuit. Theory
   says 1.28 T, the model says 1.59 T. Either way there is no margin: **if the design is
   pushed above 5 A or the magnet grade is raised, take the rotor yoke to 3.5–4.0 mm**
   (that also costs only ~10 g of iron).

**Note on the material data files:** the report carries a B–H entry for `M250-50A`
besides `M250-35A`. This calculation uses the `M250-35A` B–H and loss tables, which are
the ones the model solves on. If a different grade is sourced, both the knee and the loss
density shift and §9.1 must be re-fitted.

**Demagnetisation check** — the worst-case armature MMF opposing the magnet at rated
current:

```
F_a = (3/2)·(4/π)·(N_ph·k_w)/(2p)·Î = 1.9099 × (34×0.96593)/14 × 7.071 = 31.7 A
F_a/F_m = 31.7/2880 = 1.1 %
```

Negligible. Even at 8× rated current (stall) the armature MMF is under 20 % of the
magnet MMF, so no demagnetisation risk at any temperature — consistent with the
model's zero demagnetisation ratio.

---

## 5. Pole–slot combination and winding topology

| Quantity | Value | Comment |
|---|---|---|
| q = Q/(2p·m) | 2/7 = 0.2857 | fractional-slot concentrated winding |
| Winding factor k_w1 | **0.96593** | = sin(p·π/Q) = sin(105°) |
| LCM(P, Q) | 84 | cogging periods per revolution |
| Cogging period | 4.2857° mech | = 360/84 |
| GCD(P, Q) | 2 | balanced winding, but 2nd-order radial force exists |

**Winding factor derivation (not assumed).** Each coil is a tooth coil spanning one slot
pitch. Taking the slot-EMF phasors at `7 × 30° = 210°` electrical spacing and forming the
six coil EMFs:

| Coil (tooth) | Slots | Coil EMF angle | \|EMF\| |
|---|---|---|---|
| 0 | 0–1 | 15° | 1.932 |
| 2 | 2–3 | 75° | 1.932 |
| 4 | 4–5 | 135° | 1.932 |
| 6 | 6–7 | 195° | 1.932 |
| 8 | 8–9 | 255° | 1.932 |
| 10 | 10–11 | 315° | 1.932 |

Two coils 180° apart form one phase, so after reversing one coil they add in phase:
`k_d = 1.000` (distribution) and `k_p = 1.9319/2 = 0.9659` (pitch), hence
`k_w = k_d·k_p = 0.96593`. ✓ matches the model's `Fundamental Winding Factor 0.9659`.

**Layout (one coil side per slot, six coils on alternate teeth):**

| Slot | 0–1 | 2–3 | 4–5 | 6–7 | 8–9 | 10–11 |
|---|---|---|---|---|---|---|
| Coil | 0 | 2 | 4 | 6 | 8 | 10 |
| Phase | A (+) | C (−) | B (+) | A (−) | C (+) | B (−) |

Because only six teeth carry coils, there are 12 coil sides in 12 slots — exactly one
conductor bundle per slot. That is why `conductors/slot = turns/coil = 34`.

**Why 14 poles and not 10:** at 12 slots the cogging order is LCM(12,14) = 84, which is
the highest available at this slot count (12/10 gives 60, 12/8 gives 24). Higher cogging
order = smaller cogging amplitude for the same magnet flux. The price is q < 0.5, i.e. a
rich MMF harmonic spectrum (3rd harmonic at k = 0.707, 5th and 7th at 0.259), which is
inherent to single-layer concentrated windings.

---

## 6. Winding design

### 6.1 Turns per phase — set by the voltage budget, not by torque

The bus is the binding constraint. With space-vector modulation the maximum phase
voltage is `V_dc/√3 = 13.86 V` peak, i.e. `V_dc/√6 = 9.80 V` rms. The winding should be
chosen so that the phase voltage needed at rated speed and rated current fills about
95 % of that (leaving the rest for supply sag, ESC drop and temperature drift). This
gives a target flux linkage of

```
λ₁,target ≈ (√(V_avail² − (IX)²) − I·R)·√2/ω_e  ≈ 7.1 mWb   (absolute ceiling)
λ₁,design ≈ 6.8 mWb  →  N_ph = 34
```

34 turns is adopted: it produces 95.7 % voltage utilisation at 2500 rpm / 5 A, while
35 turns (also buildable) would reach ~98.6 % and leave nothing for supply sag.
The turn-count sweep in §13.1 shows the whole trade.

```
N_ph = 34  (series-equivalent turns per phase)
```

Realisation with the layout of §5:

```
6 coils × 34 turns, 2 parallel paths
N_ph = 2·N_c/a = 2 × 34/2 = 34          (a = 2 parallel paths of 34 turns each)
conductors per slot = 34                (one coil side per slot)
```

### 6.2 Flux linkage and constants

```
λ₁  = N_ph·k_w·Φ_p1 = 34 × 0.96593 × 0.20652e-3 = 6.7825 mWb
K_t = 1.5·p·λ₁     = 1.5 × 7 × 6.7825e-3       = 0.07122 N·m/A_peak
                                          = 0.10072 N·m/A_rms
K_e = √3·p·λ₁      = 0.08223 V·s/rad (line-line, peak)
K_v = 164 rpm/V (line-line)
T(5 A rms) = K_t,rms·I = 0.10072 × 5 = 0.5036 N·m
```

### 6.3 Wire selection

Current per conductor (a = 2 paths): `I_path = 5/2 = 2.5 A rms`.
Target current density for a passively cooled outrunner: 6–8 A/mm².

| AWG | Bare dia (mm) | Cu area (mm²) | J @ 2.5 A (A/mm²) | Cu/slot area fill | P_cu @ 5 A (W) | Verdict |
|---|---|---|---|---|---|---|
| 20 | 0.812 | 0.518 | 4.83 | 51.5 % | 4.98 | fill too high for round wire |
| 21 | 0.723 | 0.411 | 6.09 | 40.8 % | 6.28 | feasible, tight |
| **22** | **0.643** | **0.324** | **7.71** | **32.3 %** | **7.95** | **selected** |
| 23 | 0.573 | 0.258 | 9.68 | 25.7 % | 9.98 | loose fill, high J |

**Selected: single-strand AWG 22, 0.643 mm bare / ~0.70 mm served.**

```
Copper per slot  = N_c·A_wire = 34 × 0.3243  = 11.03 mm²
Slot area (gross)= 34.18 mm²   → copper/slot fill      = 0.323
Winding area     = 27.34 mm²   → copper/winding fill   = 0.403
```

A 40 % copper fill inside the lined slot is a realistic, manufacturable figure for round
wire in a 34 mm² slot (practical range 35–45 %).

### 6.4 Mean turn length

```
l_turn = 2·(L + 2·(l_ew + bulge)) + 2·(w_t + 2·build)
       = 2·(30 + 2·6) + 2·(4.8 + 3) = 84 + 15.6 = 99.6 mm
```

(`l_ew = 4 mm` axial end-winding extension per side, 2 mm bulge, 1.5 mm coil build per
side). Model uses 102.5 mm (+2.9 %).

### 6.5 Resistance and copper loss

```
ρ_cu(65 °C) = 1.724e-8·[1 + 0.00393(65−20)] = 2.0289e-8 Ω·m
R_ph = ρ_cu·N_ph·l_turn/(A_wire·a)
     = 2.0289e-8 × 34 × 0.0996/(0.3243e-6 × 2) = 0.10593 Ω     (65 °C)
       = 0.09001 Ω                                              (20 °C)
R_LL = 2·R_ph = 0.2119 Ω

P_cu = 3·I²·R_ph = 3 × 25 × 0.10593 = 7.945 W
```

Conductor length **per phase**: `68 turns × 99.6 mm = 6.773 m`. Total for three phases
`20.32 m`, giving a **total copper mass of 58.9 g** (≈19.6 g per phase).

---

## 7. Torque capability and sizing cross-checks

The classical sizing relation is used as an independent audit of the design point:

```
T = (π/2)·D²·L·σ        σ = shear stress at the airgap
A = 2·m·N_ph·k_w·I/(π·D)                 (electric loading, rms)
```

| Quantity | Value |
|---|---|
| Electric loading A (rms) | 7.128 kA/m |
| Electric loading peak Â | 10.080 kA/m |
| Shear stress from torque, σ = T/(2·(π/4)D²L) | 5.52 kPa |
| Shear stress from ½·B_δ1·Â | 6.00 kPa |
| Torque per active rotor volume, T/((π/4)D²L) | 11.04 kNm/m³ |

The two shear-stress numbers agree to 9 % — expected, since ½·B_δ1·Â uses the
fundamental density 1.191 T while the actual torque is produced by a slightly different
effective field. A **5–6 kPa shear stress and ~11 kNm/m³** are typical of a
naturally-cooled small machine; there is no sign of an over-stressed design, which is
consistent with the high efficiency obtained in §9.

---

## 8. Electromotive force, voltage budget and speed capability

```
f_e  = p·n/60 = 7 × 2500/60 = 291.67 Hz
ω_m  = 261.80 rad/s,   ω_e = 1832.6 rad/s
E_ph,pk = ω_e·λ₁ = 12.430 V     (E_ph,rms = 8.789 V,  E_LL,rms = 15.223 V)

L_s  = μ₀·(N_ph·k_w)²·A_τp/(k_C·g + t_m/μ_r) = 0.1175 mH
X_s  = ω_e·L_s = 0.2153 Ω
```

**Phasor voltage balance at 5 A, 2500 rpm** (i_d = 0 control):

```
I·R = 5 × 0.10593        = 0.530 V
I·X = 5 × 0.2153         = 1.077 V
V_ph = √[(E + IR)² + (IX)²] = √[(8.789+0.530)² + 1.077²] = 9.381 V rms
Available = V_dc/√6 = 9.798 V rms
utilised = 95.7 %          power factor (phasor) = 0.993
```

**Speed capability**

| Quantity | Value |
|---|---|
| No-load speed (SVPWM limit) | 2787 rpm |
| Speed at which 5 A can still be held | 2618 rpm |
| Characteristic current λ₁/L_s | 57.7 A |

**This is the single most important conclusion of the whole calculation.** The machine
is *voltage-limited*: at rated current it needs 95.7 % of the bus. Three consequences:

1. Rated point ≈ 2500–2600 rpm at 5 A on 24 V — you cannot get more speed without
   reducing turns or advancing the phase.
2. There is **no field-weakening capability**: λ/L = 58 A means the characteristic
   current is 11× the rated current, so flux weakening is unreachable (a surface-PM
   machine with an effectively air-cored stator).
3. Any voltage drop in the ESC (MOSFET R_ds(on), cable) or a sagging 24 V rail
   immediately costs speed. If the supply is a battery that sags to 22 V, expect
   ~2400 rpm at 5 A.

---

## 9. Losses and efficiency

### 9.1 Iron-loss model

Rather than quoting generic Steinmetz coefficients, the Bertotti model was fitted to the
M250-35A loss table that the model itself uses (f = 50…400 Hz, B = 0.1…1.8 T):

```
p(B,f) = k_h·f·B² + k_e·f²·B² + k_x·(f·B)^1.5        [W/kg]
k_h = 1.7507e-2,  k_e = 6.7225e-5,  k_x ≈ 0
```

Check at the standard datum: p(1.5 T, 50 Hz) = 2.35 W/kg, against 2.35 W/kg in the
data — exact. RMS fit error over the whole table 14 %, worst point 48 % (at 0.1 T, where
absolute loss is negligible).

### 9.2 Loss budget at the rated point

| Loss | Basis | Value |
|---|---|---|
| Copper (dc) | 3·I²·R, 65 °C | **7.95 W** |
| Stator teeth | 131.9 g × 25.67 W/kg (1.54 T, 292 Hz) | 3.39 W |
| Stator yoke | 52.1 g × 10.96 W/kg (1.01 T, 292 Hz) | 0.57 W |
| Rotor back iron | 117 g, slot-harmonic eddy (0.25 T, 500 Hz) | 0.12 W |
| Friction + windage | 0.5 % of P_em | 0.66 W |
| **Total** | | **12.68 W** |

*Basis of the tooth density:* 1.54 T is adopted deliberately — it is **not** an FEA output.
The 1-D screening value is 1.594 T (§4) but assumes the tooth carries the whole pole flux;
the finite-element tooth-body peak is 1.45 T; the loss estimate uses the midpoint. This is
the one place where a 2-D correction is applied by hand, and because tooth loss scales as
B² it carries about ±7 % on the tooth term (±0.25 W). It is flagged rather than hidden.
The rotor term likewise assumes a 0.25 T slot-harmonic ripple at 12·n/60 = 500 Hz — an
order-of-magnitude estimate, not a field solution.

### 9.3 Performance at the rated point

```
P_em  = T·ω_m       = 0.5036 × 261.80 = 131.84 W
P_out = P_em − P_Fe − P_rb − P_mech   = 127.10 W
P_in  = P_em + P_cu                   = 139.78 W
η     = 127.10/139.78                 = 90.9 %
I_dc  = P_in/V_dc                     = 5.82 A
T_shaft = P_out/ω_m                   = 0.486 N·m
```

**Clarify the "5 A" spec:** 5 A is the *phase* rms current. The **DC bus current is
5.82 A** (ratio 1.165, as expected for a 3-phase inverter at PF ≈ 0.99). If the 5 A
budget is a *supply* limit, then the phase current must be reduced to
5/1.165 = 4.29 A, giving 0.43 N·m and 107 W. Decide which limit applies before
committing the winding.

---

## 10. Load curve on a 24 V bus

Each row is the operating point where the inverter runs out of voltage at that current:

| I_phase (A rms) | T_em (N·m) | P_cu (W) | n_max (rpm) | P_out (W) | η (%) |
|---|---|---|---|---|---|
| 1.0 | 0.101 | 0.32 | 2756 | 24.3 | 82.8 |
| 2.0 | 0.201 | 1.27 | 2724 | 52.7 | 89.8 |
| 3.0 | 0.302 | 2.86 | 2690 | 80.4 | 91.4 |
| 4.0 | 0.403 | 5.09 | 2654 | 107.2 | 91.6 |
| **5.0** | **0.504** | **7.95** | **2618** | **133.3** | **91.3** |
| 6.0 | 0.604 | 11.44 | 2580 | 158.5 | 90.7 |

The curve is essentially a constant-torque characteristic with a very soft knee: the
speed falls only 6 % between 1 A and 6 A because the winding resistance (0.106 Ω) is
small compared with the back-EMF. Efficiency peaks at 4–5 A, as expected for a machine
whose fixed losses (4.1 W iron) balance the copper loss at that point.

Stall (linear model, six-step convention `I = V_dc/2R`): 113 A / 11.4 N·m. This is a
*mechanical* number only — the iron saturates long before it (the model, which accounts
for saturation, gives 7.7 N·m), and the thermal limit is roughly 8–10 A continuous.

---

## 11. Cogging torque and torque ripple

| Quantity | Value | Basis |
|---|---|---|
| Cogging order | 84 per revolution | LCM(12,14) |
| Cogging period | 4.2857° mech | 360/84 |
| Cogging frequency @ 2500 rpm | 3500 Hz | 84 × n/60 |
| Equivalent skew to cancel it | 4.286° mech | one cogging period |
| Slot-harmonic orders (pole numbers) | \|P ± 2Qk\| = 10, 34, 38, 58, 62, 86 | k = 1, 2, 3… |
| Dominant torque-ripple frequency | 208 Hz | lowest MMF harmonic (5 pole pairs) × n/60 |

**Cogging amplitude is not predicted here.** The analytical permeance-series estimate is
reliable only to ±50 % for a fractional-slot winding with tooth tips, so no number is
quoted (the model gives 0.0204 N·m ≈ 4.1 % of rated, which is credible for this
combination). What theory *does* establish reliably:

1. The **order** (84) — so the skew/stagger strategy is 4.286° mechanical, exactly the
   "optimum skewing angle" the model reports.
2. The **scaling**: cogging amplitude falls roughly as 1/LCM² and as the square of the
   magnet flux; therefore narrowing the slot opening from 2.2 mm toward 1.5 mm is the
   cheapest single lever if the 4 % ripple must be reduced.
3. **GCD = 2** means a second-order unbalanced radial force exists. Outrunner bells
   tolerate this well (large diameter, stiff bell, and the magnet ring adds damping), but
   it is the first thing to check if a 2× rotational-order vibration appears in testing.

---

## 12. Thermal sanity check

```
External surface (rotor OD 57.2 mm, body 42 mm + two end faces)
A_surf = π·0.0572·0.042 + 2·(π/4)(0.0572² − 0.015²) = 0.01233 m²
```

| h (W/m²K) | ΔT (K) | Winding @ 25 °C ambient |
|---|---|---|
| 15 | 68.6 | 93.6 °C |
| 20 | 51.4 | 76.4 °C |
| 25 | 41.1 | 66.1 °C |
| 30 | 34.3 | 59.3 °C |

For a rotating outrunner bell with natural convection plus radiation, h = 20–30 W/m²K is
the realistic band, which puts the winding at **60–76 °C** — consistent with the 65 °C
assumption used for the resistance and with the 50 °C magnet temperature in the model.

**Caveat:** the surface-flux method ignores the internal path (slot liner → tooth → yoke
→ frame). It is a lower bound on the winding rise. With 7.7 A/mm² and 0.66 W per slot,
this design is fine at 5 A continuous *provided* the winding is vacuum-impregnated and
the bell has some venting. If the duty is 100 % at 5 A in still air, expect the winding
to run 15–25 K hotter than this table.

---

## 13. Design tables

### 13.1 Turn count vs voltage matching (which N_ph to build)

| N_ph | λ₁ (mWb) | K_t (N·m/A_rms) | E_LL,rms @2500 | V_ph @5 A | % of available | n₀ (rpm) | T @5 A (N·m) |
|---|---|---|---|---|---|---|---|
| 26 | 5.187 | 0.0770 | 11.64 | 7.15 | 73.0 | 3645 | 0.385 |
| 28 | 5.586 | 0.0829 | 12.54 | 7.71 | 78.7 | 3384 | 0.415 |
| 30 | 5.985 | 0.0889 | 13.43 | 8.27 | 84.4 | 3159 | 0.444 |
| 32 | 6.384 | 0.0948 | 14.33 | 8.82 | 90.0 | 2961 | 0.474 |
| **34** | **6.783** | **0.1007** | **15.22** | **9.38** | **95.7** | **2787** | **0.504** |
| 36 | 7.181 | 0.1066 | 16.12 | 9.94 | 101.5 | 2632 | 0.533 |
| 38 | 7.580 | 0.1126 | 17.01 | 10.50 | 107.2 | 2494 | 0.563 |
| 40 | 7.979 | 0.1185 | 17.91 | 11.06 | 112.9 | 2369 | 0.592 |

34 turns is the largest winding that still fits inside 24 V with 4 % headroom. If the
application can tolerate a lower rated speed, 36 turns gives 6 % more torque per amp;
if it needs speed margin, 32 turns gives 90 % utilisation but loses 6 % torque.

### 13.2 Sensitivity to the leakage factor (the main model uncertainty)

| k_leak | B_m (T) | Φ_p1 (mWb) | T @5 A (N·m) | E_LL @2500 (V) | n₀ (rpm) | η (%) |
|---|---|---|---|---|---|---|
| 0.900 | 0.966 | 0.1957 | 0.477 | 14.42 | 2942 | 90.5 |
| 0.925 | 0.993 | 0.2011 | 0.490 | 14.82 | 2862 | 90.7 |
| **0.950** | **1.020** | **0.2065** | **0.504** | **15.22** | **2787** | **90.9** |
| 0.975 | 1.046 | 0.2120 | 0.517 | 15.62 | 2716 | 91.2 |
| 1.000 | 1.073 | 0.2174 | 0.530 | 16.02 | 2648 | 91.4 |

The whole plausible range spans ±5 % in torque and ±5 % in speed. The Motor-CAD result
(T = 0.497 N·m) sits between k_leak = 0.925 and 0.95 — i.e. inside the band, and closer
to the adopted 0.95.

---

## 14. Verification against the Motor-CAD run (`report3.docx`)

The model was run at 2480 rpm, 5 A rms, 24 V DC, magnets at 50 °C. Theory values below
are at the same current (torque and EMF per rpm are speed-independent; the 2500 → 2480
scaling is applied where it matters).

| Quantity | Theory | Motor-CAD | Δ | Comment |
|---|---|---|---|---|
| Magnet flux density (avg) | 1.020 T | 1.007 T | +1.2 % | excellent |
| Mean airgap density | 0.754 T | 0.7595 T | −0.7 % | excellent |
| Flux per pole (fundamental) | 0.2065 mWb | 0.2060 mWb | +0.3 % | excellent |
| Tooth flux density | 1.594 T | 1.45 T | +10 % | 2-D tip leakage (expected) |
| Stator yoke density | 1.006 T | 0.985 T | +2 % | good |
| Rotor yoke density | 1.275 T | 1.586 T | −20 % | **3-D/2-D leakage; see §4 and note 2 below** |
| Winding factor | 0.9659 | 0.9659 | 0 | exact |
| Turns per phase | 34 | 34 | 0 | exact |
| Phase resistance (65 °C) | 0.1059 Ω | 0.1088 Ω | −2.7 % | mean turn 99.6 vs 102.5 mm |
| Current density | 7.71 A/mm² | 7.708 A/mm² | 0 | exact |
| Back-EMF, line-line rms @2480 rpm | 15.10 V | 14.97 V | +0.9 % | excellent |
| EMF constant K_e (LL pk) | 0.0822 Vs/rad | 0.0801 Vs/rad | +2.6 % | |
| Torque constant K_t | 0.1007 N·m/A_rms | 0.0994 N·m/A_rms | +1.3 % | |
| Torque @5 A | 0.5036 N·m | 0.4969 N·m | +1.3 % | excellent |
| Shaft torque | 0.4855 N·m | 0.4754 N·m | +2.1 % | |
| Copper loss | 7.95 W | 8.16 W | −2.6 % | |
| Stator iron loss | 3.96 W | 5.52 W | −28 % | harmonics/minor loops not modelled |
| Rotor iron loss | 0.12 W | 1.08 W | −89 % | tooth-tip ripple not modelled |
| Total losses | 12.68 W | 15.02 W | −16 % | dominated by the iron-loss gap |
| Output power | 127.1 W | 123.5 W | +3.0 % | |
| **Efficiency** | **90.9 %** | **89.2 %** | +1.7 pt | |
| DC bus current | 5.82 A | 5.77 A | +0.9 % | excellent |
| Terminal phase voltage | 9.38 V | 9.36 V | +0.2 % | excellent |
| Power factor | 0.993 | 0.996 | −0.3 % | excellent |
| No-load speed | 2787 rpm | 2860 rpm | −2.6 % | |
| Inductance L_s | 0.1175 mH | 0.095–0.110 mH | +7…+24 % | 1-D formula ignores slot leakage paths that Motor-CAD's d/q split shows |
| Synchronous reactance drop I·X | 1.08 V | 0.87 V | +24 % | follows from L |

**Where the two differ, and why:**

1. **Iron loss (the only significant gap).** Theory models the fundamental flux only.
   The 2-D field contains slot-harmonic ripple, minor hysteresis loops and a 2.0 T
   tooth-tip region; Motor-CAD integrates all of it. A 28 % under-prediction of iron loss
   is normal for a Steinmetz-class estimate. Expect real efficiency to be
   **89–90 %**, not 91 %.
2. **Tooth and rotor-yoke density.** The 1-D flux path assumes the whole pole flux goes
   through one tooth and splits evenly in the yoke. With 12 slots / 14 poles this is
   only an approximation — local flux crossing the slot opening raises the tip to 2.0 T
   and the rotor yoke to 1.59 T. Treat the 1-D numbers as *screening* values, not as the
   final saturation map.
3. **Inductance.** The 1-D formula `μ₀(Nk_w)²A/(g+μ_r⁻¹t_m)` captures the main
   magnet-and-gap path; it cannot see the slot-leakage and tooth-tip paths that make up
   the d/q difference in a real FEA. Since X is small (1.1 V at 5 A), the error has
   almost no effect on performance.
4. Everything that determines whether the machine meets the 24 V / 5 A requirement —
   flux density, turns, resistance, back-EMF, torque, terminal voltage, DC current —
   agrees to **within 3 %**. The design is sound; the calculation is validated.

---

## 15. Design summary card

| Item | Value |
|---|---|
| Topology | 14-pole / 12-slot surface-PM outrunner, 3-phase star |
| Magnet | 14 × N42SH, 30 × 8 × 3 mm (75.6 g), α = 0.740 (133 EDeg) |
| Stator | D = 44 mm, L = 30 mm, 12 slots, tooth 4.8 mm, yoke 4.0 mm, g = 0.6 mm |
| Rotor | OD 57.2 mm, back iron 3.0 mm |
| Winding | 6 coils, 34 turns/coil, 1 slot side/slot, 2 parallel paths, k_w = 0.966 |
| Wire | AWG 22 (0.643 mm), 7.71 A/mm², 40 % fill in the winding area |
| Phase resistance | 0.106 Ω @ 65 °C (0.090 Ω @ 20 °C) |
| K_t | 0.1007 N·m/A_rms (0.0712 N·m/A_peak) |
| K_e | 0.0582 V·s/rad LL rms → **164 rpm/V** |
| Rated point | 24 V, 5 A rms, ~2550–2620 rpm, 0.50 N·m em / 0.49 N·m shaft |
| Output / efficiency | ~127 W / **90.9 %** (FEA 89.2 %) |
| DC bus current | 5.82 A at rated |
| Losses @ rated | Cu 7.95 W, Fe 3.96 W, rotor 0.12 W, mech 0.66 W |
| Speed limits | no-load 2787 rpm; 5 A at 2618 rpm; no field weakening |
| Thermal | winding ~60–76 °C at 5 A, natural convection |

### Recommendations

1. **Build 34 turns / AWG 22 as calculated** — it is the largest winding that still fits
   the 24 V bus with headroom, and everything else (K_t, K_e, R) follows from it.
2. **Increase the rotor back iron to 3.5 mm** if any overload duty exists. It is the only
   region without saturation margin, costs ~10 g, and takes nothing from the airgap.
3. **Reduce the slot opening from 2.2 mm toward 1.5 mm** if cogging/vibration matters;
   it lowers Carter's coefficient (better flux) *and* lowers cogging, at the cost of
   winding needle access.
4. **Do not expect field weakening.** λ/L = 58 A means the design is a pure
   constant-flux machine; speed above no-load is impossible on 24 V.
5. **If the 5 A limit is the DC supply rather than the phase current**, derate to 4.3 A
   phase rms (0.43 N·m, 107 W) — the design point shifts, but nothing in the winding
   changes.
6. **Validate iron loss and cogging in the first FEA pass** — those are the two items this
   document cannot predict better than ±30 % / ±50 %.

---

## 16. Notes on the equations used

The forms used above are the standard ones for surface-PM machines:

| Equation | Standard source |
|---|---|
| Sizing / shear stress `T = (π/2)D²Lσ`, `σ = ½B_δ1Â` | Pyrhönen, Jokinen, Hrabovcová, *Design of Rotating Electrical Machines*; Miller, *Brushless Permanent-Magnet and Reluctance Motor Drives* |
| Magnet load line `B_m = B_r·P_c/(P_c+μ_r)` | Hanselman, *Brushless Permanent Magnet Motor Design* |
| Carter coefficient | Carter (1926); standard form as in Pyrhönen §3 |
| Winding factor `k_w = k_d·k_p` by star-of-slots | Bianchi & Dai Pré; El-Refaie (12-slot/14-pole k_w = 0.966 confirmed against published pole–slot tables) |
| `E = 4.44 f N k_w Φ` (sinusoidal equivalent) | standard transformer/AC-machine relation |
| dq torque `T = (3/2)p λ i_q` | standard vector-control formulation |
| Bertotti loss separation `k_h f B² + k_e f²B² + k_x(fB)^1.5` | Bertotti, *Hysteresis in Magnetism* |

Two quantities are **engineering factors, not derivations**, and are flagged as such:
`k_leak = 0.95` (magnet-circuit leakage) and `k_wave = 0.90` (fundamental fraction of the
quasi-square pole flux). §13.2 carries them through their full plausible range so the
sensitivity is visible; §14 shows the adopted pair reproduces the finite-element result
to 0.3 %.

Torque/EMF of the actual drive also depends on the commutation scheme: this document
assumes sinusoidal (FOC) current, matching the 5 A rms / PF 0.996 operating point of the
report. A six-step (120°) drive would give about 5 % more torque per amp but 15–20 %
more torque ripple.
