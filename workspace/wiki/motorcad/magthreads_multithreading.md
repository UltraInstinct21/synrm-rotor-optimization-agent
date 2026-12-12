---
type: motorcad_reference
title: Multithreading in Motor-CAD (MagThreads_Option and friends)
aliases: [MagThreads_Option, magthreads, motorcad-multithreading, multithreaded-fea]
tags: [motorcad, pymotorcad, performance, threading, magnetics]
motor_types: [synrm, pmasynrm, ipmsm]
topics: [solver-performance, mag-threads, batch-runs]
related_pages: [ushape-flux-barrier-arrays, bearing_loss_37kw]
source_files:
  - D:/SRM/Agent/workspace/wiki/raw/ActiveXParameters.xlsx
  - D:/SRM/Agent/workspace/projects/37kw/scratch/probe_v17.py
  - D:/SRM/Agent/workspace/projects/37kw/scratch/probe_v17c.py
  - D:/SRM/Agent/workspace/projects/37kw/scratch/probe_v17d.py
related_projects: [37kw]
confidence: verified
verified_on: "2026-10-20, Ansys Motor-CAD 2025.1.1, PyMotorCAD"
---

# Multithreading in Motor-CAD

## Summary

There is **no general "use N cores for the 2D FEA solve" switch** exposed through
the ActiveX parameter interface. The word "thread" appears in exactly five
parameters, and they cover four different things:

| Parameter | Category | Type | Default | What it actually controls |
|---|---|---|---|---|
| `MagThreads_Option` | Magnetics | integer | 0 | "When selected BPM calculations operate simultaneously" — parallel **load points**, not the solver |
| `MagThreads_AutoNumber` | Magnetics | boolean | True | "Motor-CAD chooses maximum simultaneous threads based on available system resources" |
| `MagThreads_Number` | Magnetics | integer | 8 | "Override automatic simultaneous threads for user selectable number of cores" |
| `Lab_Threads_Enabled` | ModelParameters_MotorLAB | boolean | — | Lab (duty-cycle / drive-cycle) build parallelism |
| `Multimodel_Threads_MaxNumber` | Magnetics | integer | — | "Maximum number of threads used in multithreaded Lab/Romax calculations" |
| `MultiForceThreading` | Magnetics | integer | 0 | Multi-threaded **force** calculation only (`pymotorcad-force-extraction.md`) |

## `MagThreads_Option = 1` does not work on the 37 kW PMaSynRM — VERIFIED

Every configuration tested cancels the calculation with:

```
Q axis current only Point Calculation
Load Point Calculation
Back EMF waveform is required for calculating currents.
Do you wish to recalculate the Back EMF waveform?
Multistatic Back EMF Calculation
Multistatic Inductance Calculation
Multithreading not valid for calculated currents.
Solving cancelled
```

Test matrix (`scratch/probe_v17c.py`, `probe_v17d.py`, model
`37kw_v17_base.mot`, 3000 rpm, PhaseAdvance 65°, 30 points/cycle):

| # | session | `QAxisCurrentCalculation` | `MagThreads_Number` | result |
|---|---|---|---|---|
| 1 | cold | True | auto (15) | cancelled after 36 s |
| 2 | cold | False | auto (15) | cancelled after 36 s |
| 3 | cold | False | 4 | cancelled after 34 s |
| 4 | **warm** (a full `Option=0` solve had already run) | True | auto (15) | cancelled after 35 s |
| 5 | real optimiser run (`optimize_37kw_v17.py`) | True | auto (15) | **HUNG** — 9 min, 22 s CPU, no exception |

A normal `Option = 0` solve in the same session takes **126–170 s**.

### ⚠ It does not only cancel — it can HANG

This is the finding that matters operationally. In four scripted probes the refusal
came back in ~35 s, which looks like a cheap failed attempt. In the first *real*
optimiser run it never came back at all: the `s1.1` solve sat for **9 minutes** with
the Motor-CAD process at **22 s of CPU**, no CSV row written, and no exception for
the caller to catch. `do_magnetic_calculation()` was simply blocked — almost
certainly on the modal *"Do you wish to recalculate the Back EMF waveform?"* prompt
that PyMotorCAD auto-answers on the lucky path and does not on the unlucky one.

A `try/except` cannot protect against this, because there is nothing to catch. So:

* the optimiser defaults to `--threads off`;
* `auto` / `on` are opt-in experiments only, and must be run under
  `watch_run.py --kill`, not unattended;
* if you do hit the hang, kill the optimiser **and** its Motor-CAD instance — the
  instance stays wedged and will not serve the next call.

### Why

`MagThreads_Option = 1` routes `do_magnetic_calculation()` through the **load
point** calculation, which has to derive the currents from a back-EMF /
inductance sweep. Deriving currents is precisely the thing Motor-CAD will not
multithread — hence the hard refusal, in every configuration.

It is a **load-point parallelisation** (useful when several load points are
solved at once, e.g. a Lab/duty-cycle set), not an FEA solver thread switch. A
single operating point has nothing to parallelise.

## ⚠ Do not "fix" the refusal by clearing `QAxisCurrentCalculation`

That was the first hypothesis and it is **wrong**, and worse, it silently changes
the answer:

```
QAxisCurrentCalculation = True   ->  T = 124.19645 Nm  (model default)
QAxisCurrentCalculation = False  ->  T = 123.47215 Nm  (-0.724 Nm, -228 W)
```

`scratch/probe_v17c.py` case A. The flag is part of the operating-point
definition, not a threading switch. Leave it alone.

## What to do instead

`do_magnetic_calculation()` is single-threaded per instance, so the throughput
lever is **process-level parallelism**: run several Motor-CAD instances, one
candidate each, and collect the JSON lines. A 15-core machine can host 3–4
instances comfortably given ~2 GB each; measure the per-solve time before
committing, because FEA scaling is not linear. If you run instances side by side,
give each one its own `FeaSys_Suffix` so they do not collide over the shared FEA
working folder.

Do **not** leave `MagThreads_Option = 1` in a model that has to solve in the
background: the failure is a hard block, not an error return.

If threading is attempted anyway, make the fallback automatic: on an exception
whose text contains "multithread", set `MagThreads_Option = 0` and re-solve. The
fallback re-solve returns the warm-up torque **exactly** (`dT = 0.0 Nm`,
`probe_v17d.py`), so nothing is lost but the ~35 s cancelled attempt.

## Provenance

- Parameter names, types, defaults and descriptions:
  `workspace/wiki/motorcad/parameter_database/parameters/MagThreads_*.md`,
  generated from `workspace/wiki/raw/ActiveXParameters.xlsx`.
- Behaviour: `scratch/probe_v17.py` (§E), `probe_v17c.py`, `probe_v17d.py`.
- `MultiForceThreading`: `workspace/wiki/motorcad/pymotorcad-force-extraction.md`.
