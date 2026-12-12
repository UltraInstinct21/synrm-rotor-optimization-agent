---
title: Wiki Index
created: 2026-07-05
---

# Wiki Index

## Core pages

- [[project_overview]] — Project goals, structure, phases
- [[codebase_map]] — Module layout and data flow
- [[known_issues]] — Open and resolved issues
- [[active_tasks]] — Current work items

## Architecture

- [[architecture/orchestrator]] — Orchestrator design

## Motor-CAD

- [[motorcad/index]] — Motor-CAD Knowledge Base Index
- [[motorcad/parameter_database/index]] — Complete Parameter Database (13,004 Parameters)
- [[motorcad/workflow]] — Standard Motor-CAD workflow
- [[motorcad/parameters]] — Key design parameters
- [[motorcad/result_fields]] — Output metrics
- [[motorcad/ushape-flux-barrier-arrays]] — **Verified** mapping of rotor flux-barrier geometry to Motor-CAD `UShape_*` array variables (the `L1_Diameter`-style names do NOT exist), the proven array-index convention, the verified result variable names, and the **PM length ↔ barrier coupling** (envelope slope, abort messages, inert ratio variables)
- [[motorcad/magthreads_multithreading]] — **Verified**: which thread parameters exist, why `MagThreads_Option = 1` cancels every solve on this model ("Multithreading not valid for calculated currents"), and that clearing `QAxisCurrentCalculation` changes the answer
- [[motorcad/bearing_loss_37kw]] — **Verified** (rev 2): bearing-friction and windage loss inputs for the 37 kW PMaSynRM (**6312-ZZ/C3, 58 W per bearing**, 10 W airgap windage, 300 W shaft fan = 426 W), the exact variable set that works, and the list of `Loss_(...)` variables that are NOT readable through PyMotorCAD in this build

## Research

### Topic surveys
- [[research/topic_surveys/37kw_barrier_optimization]] — **37 kW PMaSynRM flux-barrier optimisation**: verified hard limits, three Motor-CAD failure modes that silently corrupt a naive sweep, literature-normalised design space, and the end-to-end optimiser method

### Ingested papers (`papers/`)
- [[papers/aghazadeh-2019-external-rotor-synrm]] · [[papers/alkhafaji-2024-synrm-matlab-simulink]] · [[papers/allahyari-bridgeless-rotor-synrm]] · [[papers/ban-2025-srm-torque-ripple]] · [[papers/bao-xia-2025-pmasynrm-ferrite]]
- [[papers/bianchi-2016-fast-synthesis-pmarel]] · [[papers/ee6703-synrm-unit1]] · [[papers/hausmann-2020-high-speed-synrm]] · [[papers/jania-jamnani-2021-pmasyrm-ferrite]] · [[papers/korman-2020-topology-optimization-synrm]]
- [[papers/li-2024-overview-high-efficiency-synrm]] · [[papers/lopez-2018-reliable-pmasynrm]] · [[papers/miller-2004-synrm-drive]] · [[papers/mohammadi-2020-pmasynrm-traction]] · [[papers/nagarkar-optimized-rotor-synrm]]
- [[papers/orlova-2014-rotor-srm-analytical]] · [[papers/orlova-2015-metamodel-synrm]] · [[papers/rezk-2018-optimal-rotor-srm]] · [[papers/saxena-2022-synrm-iit-madras]] · [[papers/suli-2025-synrm-pmasynrm-common-stator]]

## Project memory (`projects/<slug>/`)

Durable project decisions, run notes, and failure records are stored per project under `projects/<slug>/` via `record_project_note` and retrieved via `recall_project_notes`. Current targets/bounds live in `workspace/projects/<slug>/spec.json` and scores in `ledger.jsonl`.

## Topology

- [[topologies/synrm-topology]] · [[topologies/pmasynrm-topology]] · [[topologies/ipmsm-topology]] · [[topologies/srm-topology]]

## Concepts

- [[concepts/flux-barriers]] · [[concepts/saliency-ratio]] · [[concepts/torque-ripple]] · [[concepts/power-factor]] · [[concepts/mtpa-control]]

## Design guidelines

- [[design_guidelines/rotor-barrier-design]] · [[design_guidelines/rotor-bridge-design]] · [[design_guidelines/current-angle-optimization]] · [[design_guidelines/airgap-guidelines]] · [[design_guidelines/stack-length-guidelines]]
