# 37 kW PMaSynRM — saliency-ratio maximisation

Branch of [`../37kw`](../37kw/CHECKPOINT.md). **Objective: maximise the
saliency ratio Lq/Ld** of the rotor flux barriers. The stator, winding, airgap,
shaft, poles and magnet template stay locked; only the six `UShape_*` barrier
arrays vary.

Base model: `models/saliency_base.mot` — a byte copy of the parent's
`37kw_with_holes.mot`, so the starting geometry is exactly the parent's
baseline (L1…L4 diameters 80/108/134/160 mm, thicknesses 6.1/5.1/5.1/5.1 mm,
all angle offsets 0°).

---

## What the parent project already measured

| | Baseline | Best found in parent |
|---|---|---|
| saliency ratio | **6.80** | **6.99** (`L2_Inner_Thickness` 5.1→7.0) |
| torque | 125.52 Nm | 127.05 Nm |
| ripple | 22.72 % | 21.46 % |
| efficiency | 98.26 % | 98.25 % |

Across 13 parent candidates, saliency correlates with torque ripple at
**Pearson r = +0.89** — saliency up, ripple up. So this search is explicitly a
*trade*, and `spec.json` carries a `guardrails` block to bound how far.

**The one axis where they agreed:** thickening the q-axis barriers
(`UShape_Thickness_Inner/Outer` 5.1 → 7.0 mm) raised saliency 6.80 → 6.99 *and*
lowered ripple 22.72 → 21.46 %. `--phase thicken` walks that axis first.

### A warning worth reading before believing any result

The **real machine measures Lq/Ld = 8.77 / 2.54 = 3.45**. The model sits at
**6.80**. Any saliency above about **7.5** is a paper result rather than
hardware, and the optimiser prints a warning when the best candidate crosses
that line.

---

## Objective

```jsonc
"targets": [
  { "key": "saliency_ratio", "target": 8.0, "tol_pct": 5.0 },  // maximise
  { "key": "torque",         "target": 117.83, "tol_pct": 25.0 }, // deliberately loose
  { "key": "efficiency_pct", "min": 95.0 },
  { "key": "power_factor",   "min": 0.85 }
],
"guardrails": { "torque_ripple_pct_max": 30.0, "sr_warn_above": 7.5 }
```

Two deliberate choices:

* **Torque is loose (±25 %).** The machine already over-produces torque by
  6.5 %, and in this design space saliency and torque move together. A tight
  band would block the search for no benefit.
* **Ripple is a guardrail, not a target.** `score_candidate` supports only a
  band (`tol_pct`) or a **floor** (`min`) — there is no way to state a maximum.
  Worse, `min: 30` on ripple *penalises a good value*: `(30 − 21.46)/30·100 =
  28.5` would be charged against a 21.46 % design. So the ceiling is enforced
  by the optimiser's own cost function instead.

The optimiser's cost is penalty-first with a **symmetric** saliency band:

```
cost = 2.0 · |SR − 8.0|/8.0 · 100          saliency deviation, both directions
     + 20.0  · max(0, ripple% − 30)        ripple guardrail
     + 2.0   · max(0, 95 − η)
     + 2.0   · max(0, (0.85 − PF)/0.85·100)
     + 0.5   · max(0, 0.65·117.83 − T)
     − 1.0   · SR                          raw-saliency tie-break
```

The first version penalised only SR *below* target and added an unbounded
`−SR` reward. `test_saliency_opt.py` caught that a design at **SR 9.0 with
32.78 % ripple** (cost 4.90) beat **SR 7.5 at 21.46 %** (cost 11.25) — the
search would have bought saliency with unusable ripple. Both the symmetry and
the ripple weight were fixed in response.

---

## Run it

```powershell
cd D:\SRM\Agent\workspace\projects\37kw_saliency\scratch
python test_saliency_opt.py                      # 30 assertions, no Motor-CAD
python run_saliency_opt.py --phase baseline      # 1 solve
python run_saliency_opt.py --phase thicken       # the known-good axis, ~7 solves
python run_saliency_opt.py --phase screen        # 25 solves, OAT sensitivity
python run_saliency_opt.py --phase full --n 14 --top 4 --seed 7 --save-best
```

Results → `scratch/runs/saliency_<phase>.csv` and `ledger.jsonl`, one
`CANDIDATE_RESULT:` line per solve. Tabulate with the parent's
`../37kw/scratch/show_runs.py`. Resume is automatic — candidates already in the
run CSV are skipped.

### Phases

| Phase | What | Solves |
|---|---|---|
| `thicken` | scale all barrier thicknesses together 6→11 mm, then an inner/outer taper | ~9 |
| `screen` | one-at-a-time sensitivity, 25 % of range, ranked by ΔSR | 25 |
| `lhs` | seeded Latin-hypercube over the `--top` most saliency-sensitive params | `--n` |
| `refine` | pattern search, 10 % steps, until no coordinate improves | ≤ ~24 |
| `full` | thicken → screen → lhs → refine → save | ~60 (≈ 2.5 h) |

The taper in `thicken` follows the PoliTo thesis finding that **inner ribs must
be thicker than outer ones** (their 4-barrier rotor went 2.5 → 0.8 mm
tangentially across four layers).

### Safety

Inherited from the parent's proven session:

* hard allowlist — only the six `UShape_*` arrays are ever written
* **array index *i* → `.mot` slot *i***, no `i+1` fallback (slots 4–5 hold stale
  values that break ordering)
* every write read back and compared before solving
* `validate_parameters` before each solve, `score_candidate` after
* FEA failures logged, sweep continues, session reconnects
* base `.mot` never written; best saved to a new file only on `--save-best`

---

## Caveats carried over from the parent

* **All results are for a hole-free rotor.** The adaptive template does not
  execute on a headless load — `Weight_Total_Rotor_Lam = 25.0944 kg` proves the
  8 cooling holes are absent from every solve.
* **FEA aborts are partly numerical.** The message logs also contain
  `Execution error/CG4:(P.AP) norm negative`, an iterative-solver breakdown
  *after* the drive-point current iteration converged. A 3-second abort is a
  real feasibility rejection; a late abort (~30 s) is noise worth a retry.
* **Results are not fixed-current.** The drive walks line current down from
  `Imax = 89.095 A` to meet the voltage limit, and the converged value depends
  on the geometry.
* `UShape_OuterAngleOffset_Array` is **degrees**, not MDeg (proved: 0/360/720/
  1800/3600 give bit-identical results). Bounds here are narrow (±15°) because
  saliency falls steeply with angle offset — parent data: SR 6.80 at 0°, 6.09
  at −10°, 5.70 at −20°, 3.43 at −45°.
* **PhaseAdvance is an operating point, not a design variable**, but it changes
  the *measured* Ld/Lq substantially — the model runs at 65° while Motor-CAD
  reports max torque at 38.96°. Fix it for geometry comparisons; a separate
  sweep is warranted before trusting any absolute saliency figure.
* `UShape_WebThickness_Array` geometry is still **undecodeable**; its bounds are
  engineering guesses.
* No Motor-CAD Mechanical stress run. Rotational hoop stress at 3000 rpm is
  ~2 MPa against a 320–460 MPa yield, so the real limit on bridge thickness is
  manufacturability, not stress.