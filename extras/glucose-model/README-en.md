# Hepatic Glycolysis ⇄ Gluconeogenesis — Glucose ⇄ Pyruvate, Ten Steps

Biochemistry (II) course project · interactive local program with a pathway map,
an explanation panel, and a controls panel.
Double-click `index.html` to run it — **no server, no network, no installation**.

---

## 1. What this program is

Following sections 4 and 5 of `idea-revised2.docx`, this program takes one slice of the
proposed "hepatocyte main map" and refines it: it draws **only the glucose ⇄ pyruvate
segment**, namely

- the 10 glycolytic steps (cytosol)
- the **4 gluconeogenic bypass steps** (G6Pase / FBPase-1 / PC / PEPCK)

and makes it interactive, so blood glucose can be varied and the flux response seen.

**Not drawn** (shown only as grey boundary labels to indicate carbon flow): glycogen, the PPP,
lactate fermentation, the TCA cycle, fatty acids, amino acid metabolism.

---

## 2. Three hard constraints (per the brief)

| Constraint | How it is implemented |
|---|---|
| **No hormones** | There is no hormone variable in the model. Insulin and glucagon appear only as fixed background values of the "fasting reference state" in the parameter table, and **enter no rate equation** |
| **Enzyme expression constant** | Each enzyme's Vmax is fixed; transcriptional regulation, enzyme degradation and the time course of covalent modification are not modelled |
| **Only the ten glucose↔pyruvate steps** | 12 backbone metabolites + 14 reactions (10 glycolytic + 4 bypass). Glycogen/lactate/TCA appear only as grey boundary ports |

**Single master variable: blood glucose (3.0–12.0 mM, default 5.0 mM fasting).
Default state = hepatic glucose output (net output +0.50 µmol·min⁻¹·g⁻¹ liver).**

---

## 3. File structure

```
deliverables-en/
├── index.html                    three-column entry point (double-click to run)
├── css/style.css                 grid layout, colours, responsive, print
├── js/
│   ├── model.js                  kinetic model (thermodynamic consistency + reference-state
│   │                             normalization + LM / implicit-Euler solvers)
│   ├── content.js                explanation copy (12 metabolites / 17 reactions /
│   │                             17 enzymes·transporters / 2 pathways / 12 terms)
│   ├── diagram.js                pathway map SVG (compartments, nodes, edges, flux widths, legend)
│   └── app.js                    state management, explanation rendering, search, knockout, drugs, curve
├── assets/
│   ├── map_fasting_glucose_5.0mM.png          static export (2000×1440)
│   ├── map_hypoglycemia_glucose_3.0mM.png
│   ├── map_postprandial_glucose_8.0mM.png
│   ├── map_hyperglycemia_glucose_12.0mM.png
│   └── map_static_default.svg                 vector version of the default state
└── docs/
    ├── design-notes.docx                     design rationale, model construction, visual grammar, limits
    └── parameter-sources.xlsx                per-parameter value/source/confidence + reference state + data gaps
```

---

## 4. How to use it

1. Double-click `deliverables-en/index.html` (Chrome / Edge / Firefox, recent version).
2. **Left panel (map)**: click a metabolite node, a reaction arrow, or an enzyme name →
   the middle panel shows the corresponding entry.
3. **Middle panel (explanation)**: four tabs (Metabolites / Reactions / Enzymes·transporters /
   Pathways); the search box at the top accepts names, abbreviations and IDs.
4. **Right panel (controls)**:
   - **Blood glucose slider**: drag across 3–12 mM; arrow widths and directions, the flux
     readout and the energy balance update together.
   - **Plot glucose–flux curve**: draws net hepatic glucose output against blood glucose and
     marks the current point.
   - **Enzyme knockout**: tick any enzyme → Vmax set to 0 → steady state re-solved, showing
     upstream accumulation / downstream depletion and the likely compensating bypass.
   - **Drug inhibition**: five drugs with a logarithmic dose slider showing "dose/IC₅₀";
     inhibition strength is computed from the mechanism.
   - **Energy balance**: net hepatic glucose output, net glycolytic flux, gluconeogenic share,
     futile cycling.
   - **Reset**: return to the fasting default state.

---

## 5. How to read the map

- **Colour**: blue = the 10 glycolytic steps; orange = the 4 gluconeogenic bypasses;
  grey dotted = boundary (not expanded).
- **Arrow direction = net flux direction.** ⚠ The key point: in the fasting state the net flow
  through the 7 "shared steps" (②④⑤⑥⑦⑧⑨) is **toward gluconeogenesis**, so their arrows are
  reversed. This is exactly what the map is meant to teach: glycolysis and gluconeogenesis share
  7 steps, and the direction is decided by blood glucose and F-2,6-BP.
- **Line width ∝ flux.** In the fasting state the orange (gluconeogenic) arrows are thicker than
  the blue ones.
- **⇄** marks a reversible (near-equilibrium) step; a single arrowhead marks a
  physiologically irreversible step.
- Each arrow is labelled with step number + enzyme abbreviation + current flux value.

---

## 6. How the model is built (one paragraph)

1. Equilibrium constants Keq are computed from the Lehninger 6e ΔG°′ values.
2. The 7 shared steps are written as reversible mass action, with the reference state set at
   a departure-from-equilibrium ratio α = 1.10 (ΔG = +0.25 kJ/mol — near equilibrium, slightly
   toward gluconeogenesis), matching the textbook statement that 6 of the 10 glycolytic steps
   are near equilibrium in the cell.
3. Irreversible steps use Hill / Michaelis–Menten style rates, normalized against the
   reference state.
4. The reference state is therefore an **exact steady state** (|dC/dt| ≈ 1e-15), and the reference
   fluxes equal the physiological targets exactly (HGO = 0.50, gluconeogenesis 52.5%, net
   glycolytic flux −0.30).
5. Changing blood glucose changes GK and F-2,6-BP, hence each step's shape, hence the
   concentration distribution, hence the sign of the net flux.

**Verification: 41 model tests + 53 map-structure tests + 12 layout-collision tests +
24 interface integration tests + click-target mapping + 28 translation-parity tests — 158 checks,
all passing.**

---

## 7. Known simplifications and limitations (**please read**)

1. **The mitochondrion is treated as quasi-steady state**: the sequence
   "PYR(cytosol) → MPC → PYR(mito) → PC → OAA(mito) → shuttle → OAA(cytosol)" is collapsed into a
   single cytosolic OAA pool. The map still draws the mitochondrial compartment and PC, but the
   kinetics do not carry a separate mitochondrial pool (which would introduce a nearly-equilibrium
   pool — ill-conditioned and pedagogically unhelpful).
2. **Cofactors are fixed buffered pools** (ATP/ADP, NAD⁺/NADH, etc. are not depleted by the
   reactions). This is standard practice for a teaching model.
3. **Every intermediate has an "overflow outlet"**, standing for the sum of PPP, glycogen,
   glycerol and similar branches. It is zero at the reference state and engages only when the
   intermediate accumulates. Its purpose is to let the model converge to a *bounded* steady state
   after a knockout instead of diverging to ~1e10 (which would be a numerical artifact).
4. **Most Km / kcat values are literature magnitudes**, not single measured values; see the
   "Data gaps" sheet of `docs/parameter-sources.xlsx`.
5. **PC and PEPCK ΔG°′**: the textbook gives only the two-step total of +0.9 kJ/mol; the model
   splits it into PC +2.3 / PEPCK −1.4.
6. **Only the 4 bypass steps are drawn** for gluconeogenesis; the 7 steps shared with glycolysis
   are not duplicated, and are shown by reversed arrows.
7. The model is a **teaching tool with rough quantification**. Parameters are calibrated so that
   the reference state is self-consistent, but it is **not a physiological predictor and not a
   clinical basis**.

---

## 8. Data sources

- **ΔG°′**: Lehninger, *Principles of Biochemistry* 6e, Table 14–2 (p.571), p.572–573; consistent
  with lecture slides Ch14 / Ch20.
- **Physiological reference values**: fasting blood glucose 5.0 mM, hepatic glucose output
  ≈0.52 µmol·min⁻¹·g⁻¹ liver, gluconeogenic share ≈50% (DeFronzo & Ferrannini, Endotext Ch.10).
- **Enzyme kinetics**: GK (Wilson 2017), G6Pase (Claxton 2022), FBPase-1 (Erion 2005),
  PFK-1 (Lehninger Fig.15–18a), PC (Wimhurst 1970), PEPCK (Hidalgo 2016),
  GLUT2 (Lehninger Table 11–3), MPC (Halestrap 1975).
- Per-item sources and confidence levels are in [`parameter-sources.xlsx`](docs/parameter-sources.xlsx).

**Two corrected common mistakes** (also flagged in the parameter workbook):
- S4048 inhibits the ER-membrane **G6P transporter G6PT (SLC37A4)**, not the G6PC1 catalytic subunit.
- **3-PO is a PFKFB3/PFK-2 inhibitor**, not a direct PFK-1 inhibitor; this program uses ATA as the
  PFK-1 inhibitor example instead.

---

## 9. Reproducing and self-checking (optional)

The test scripts live in `temp/qa/` (outside the deliverable set, kept for reference):

```bash
node temp/qa/test_model_en.js      # 41: thermodynamics, reference state, glucose sweep, knockouts, drugs
node temp/qa/check_diagram_en.js   # 53: map structure, geometry bounds, determinism
node temp/qa/check_layout_en.js    # 12: layout collisions (edge cross-through, text overlap, label drift)
node temp/qa/check_app_en.js       # 24: init, rendering all entries, slider, knockout, drugs, reset
node temp/qa/check_clickmap_en.js  # click-target mapping: every data-id resolves to an entry
node temp/qa/check_content_en.js   # 28: translation parity with the Chinese edition
```

`temp/build/refstate.py` solves the thermodynamically consistent reference concentrations by
constrained least squares (7 shared steps at Q/Keq = 1.10, PYR/OAA fixed to literature values,
everything else as close to liver literature values as possible).

The Chinese edition remains at `deliverables/`; this English edition is self-contained and
independent of it.
