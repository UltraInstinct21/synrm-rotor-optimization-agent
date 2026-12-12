# bldc

Machine type: **BPM — BLDC permanent-magnet outrunner (BPMOR)**

## The machine (bldc2.mot) — verified against a live Motor-CAD session

| | |
|---|---|
| Poles / slots | **14 P / 12 S**, q = 12/(14·3) = 2/7 FSCW, 3-phase star |
| Rating | 100 W class, **24 V DC bus**, 3000 rpm, 5 A rms phase (7.07 A pk) |
| Airgap | Ø44 mm (`Armature_Diameter`), 0.6 mm |
| Stack | 20 mm (`Motor_Length` 32 mm) |
| Slots | parallel-tooth, tooth 4.8 mm, depth 10.5 mm, opening 2.2 mm, tip angle 15° |
| Rotor | 14 × N52, 2 mm × 20 mm, pole-arc/pole-pitch 0.794 |
| Winding | single layer, 6 coils, 2 parallel paths, 40 turns/coil (Nph = 40), 1 × AWG22, kw = 0.966 |
| Steel | stator + rotor M350-50A (0.5 mm), stacking 0.97 |

> **`Magnet_Arc_[ED]` is half-electrical-degrees out of 180, i.e.
> α = Magnet_Arc_[ED] / 180.** 143 EDeg = α 0.794. Do not divide by 360.

## Documents

- **`bldc2_electrical_calculations.tex`** / **`.pdf`** — the design validation
  document (25 pages). Every parameter is either read from the model or derived
  in closed form and then compared against Motor-CAD. Section 17 is a
  verification matrix of 40 checks; **11 independent results reproduce
  Motor-CAD to better than 0.05 %**. Rebuild with
  `pdflatex bldc2_electrical_calculations.tex` (MiKTeX), or re-derive the
  numbers with `python scratch/90_verify_calculations.py`.

  Two findings worth reading before touching the model:
  - `Magnet_Arc_[ED]` is **half-electrical-degrees out of 180**, i.e.
    `alpha = Magnet_Arc_[ED] / 180`, and the arc is referenced to the **magnet
    mid-radius**. Both proved exactly by reproducing the magnet mass (35.34 g).
  - Motor-CAD's reported `Ke` is `E_LL,peak / omega_mech`, **not** the SI
    `Ke = Kt`. The SI pair is `Ke = psi_1/sqrt(2) = 3.985 mV.s/rad` and
    `Kt = 0.0582 Nm/A`, which agree as theory requires.

## Files

- `spec.json` — targets, param bounds, constraints, locked list, operating point.
  **Rewritten 2026-10-14** to describe bldc2. The previous spec (18N16P, 48 V,
  550 W, 2200 rpm) described a different, abandoned machine.
- `ledger.jsonl` — scored candidate log. **The 8 entries currently in it belong
  to the old 550 W machine** (2.47 Nm @ 2200 rpm) and must not be used to rank
  bldc2 candidates.
- `models/bldc2.mot` — the design.
- `models/bldc2_pre_tier0_backup.mot` — state before the model-correctness pass.
- `models/bldc2_results.csv` — original results (Tier −1, before any fix).
- `models/bldc2_t1a_skew.mot`, `models/bldc2_t1b_skew_slotopening.mot` — Tier 1 candidates.
- `models/*_results.json` — machine-readable result sets for each pass.

### Do not mix these with bldc2

`bldc.mot`, `best_so_far.mot`, `paper_hub_350w.mot`, everything in
`models/3d_models/`, and `Stator_Lamination.stl` / `Rotor_Lamination.stl` /
`Rotor_Magnet.stl` are from the **old 100 mm-OD machine** (measured from the
STLs: stator OD 80 mm, rotor OD 96 mm, 40 mm long). They are not bldc2.

## Audit / change scripts (`scratch/`)

| Script | Purpose |
|---|---|
| `70_audit_bldc2.py` | dump all design variables from the live model |
| `71_stl_bounds.py` | measure the exported STLs (proved they are stale) |
| `72_audit_geom.py` | dump geometry-derived outputs (weights, slot areas) |
| `73_winding_check.py` | independent LCM / cogging-period / skew-angle maths |
| `80_tier0_fix.py` | **Tier 0** model-correctness fixes + solve |
| `81_probe_names.py` | resolve exact Motor-CAD variable names |
| `82_tier1_cogging.py` | **Tier 1** rotor skew, then skew + slot closure |
| `85_pole_sweep.py` | Tier 2 pole-count candidates (14 / 12 / 10) |
| `86_compare.py` | tabulate every result set side by side |
| `90_verify_calculations.py` | independent closed-form re-derivation of every checked quantity (no Motor-CAD code); source of the document's verification matrix |

## Change log

- **2026-10-14 Tier 0 — model correctness.** Rotor back iron `Mild Steel` →
  `M350-50A` with `RotorLaminations = 1` (it was solid with zero loss
  coefficients, so all rotor iron loss reported as 0 W);
  `DCBusVoltage` 48 → 24 V to match `SupplyVoltage`; cogging solution refined
  10 → 60 points/cycle and 2 → 3 cycles; 27 `Losses_At_RPM_Ref` measured-loss
  placeholders cleared to zero.
- **2026-10-14 spec.json rewritten** for 14P/12S, 24 V, 3000 rpm, 100 W.
- **2026-10-14 Tier 1 sensitivity.** `Slot_Opening` 2.2 → 1.5 mm (no skew was
  actually applied — the array write failed, see below). Effect: airgap mean
  flux +1.1 %, tooth-tip peak 2.141 → 2.136 T (essentially unchanged), cogging
  unchanged, efficiency 85.38 → 85.65 %. **Conclusion: the 2.145 T tooth tip is
  not caused by slot leakage, so `Tooth_Width` / `Tooth_Tip_Angle`, not
  `Slot_Opening`, is the lever.**
- **2026-10-14 Validation document** `bldc2_electrical_calculations.tex/.pdf`.

## Two defects found in this work — do not repeat them

1. **The cogging result is only valid at `CoggingPointsPerCycle = 10`.**
   `AirgapMeshPoints_mesh = 840` gives an airgap step of 0.428571°, and
   4.285714° / 10 = 0.428571° exactly. Ten is the finest sampling the mesh
   supports, and that is why it is the default. Raising it to 60 without
   raising the mesh triggered `Warning: Cogging angle = 0.0714286 MDeg is
   smaller than airgap mesh angle = 0.428571 MDeg` and produced an invalid
   1.63 Nm figure. Raise `AirgapMeshPoints_mesh` and `CoggingPointsPerCycle`
   together (e.g. 1680 / 20).

2. **`RotorSkewAngle_Array` must be written element-by-element with 1-based
   bracket indexing.** Whole-array assignment is silently discarded:
   list → `MotorCADError: VarType 8192 is not supported`; `';'` and `','`
   strings → accepted, logged, but read back as zeros; index `[0]` does not
   exist. The working form is:

   ```python
   mc.set_variable("RotorSkewSlices", 4)
   mc.set_variable("RotorSkewAngle_Array[1]", 0.0)        # slice 1
   mc.set_variable("RotorSkewAngle_Array[2]", 1.428571)  # slice 2
   mc.set_variable("RotorSkewAngle_Array[3]", 2.857143)  # slice 3
   mc.set_variable("RotorSkewAngle_Array[4]", 4.285714)  # slice 4
   ```

   Verified by `scratch/84_probe_skew.py`. **T1a and T1b contain no skew** —
   their cogging numbers are identical to the unskewed baseline for this reason.
   `StatorSkew` (scalar) also round-trips and is kept as a fallback.