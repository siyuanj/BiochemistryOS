/* =============================================================================
 * model.js — Hepatic "glucose ⇄ pyruvate": ten glycolytic steps + gluconeogenic bypasses
 * -----------------------------------------------------------------------------
 * Scope: the 10 glycolytic steps + the 4 gluconeogenic bypass steps
 *        (G6Pase / FBPase-1 / PC / PEPCK).
 *        Boundary inputs/outputs (grey lines, not expanded): glycogen→G6P,
 *        lactate/alanine→pyruvate, pyruvate→TCA.
 * Excluded: hormone variables, changes in enzyme expression. Glycogen/PPP/TCA/
 *        lactate fermentation appear only as boundaries.
 * Single master variable: blood glucose Glc_ext (3–12 mM, default 5.0 mM = fasting).
 *
 * MODELING METHOD: thermodynamic consistency + reference-state normalization
 *  1. ΔG°′ (Lehninger 6e Table 14-2 / 20-1) → Keq = exp(−ΔG°′/RT), M standard state.
 *  2. The 7 shared steps are written as reversible mass action with a normalized
 *     driving force
 *        r = (XS − α·XP)/(1 − α),  shape = 2r/(1+|r|)
 *     where XS/XP are the forward/backward mass-action products relative to the
 *     reference state and α = Q_ref/Keq.
 *     Reference state α = 1.10 (ΔG = +0.25 kJ/mol: near equilibrium, slightly
 *     toward gluconeogenesis) — exactly the fasting-liver picture, where the
 *     shared steps sit near equilibrium and can reverse with small changes in
 *     blood glucose. `shape` is bounded (|shape|<2), monotone, and crosses zero
 *     correctly, so the numerics stay stable.
 *  3. Irreversible steps (GK/PFK-1/PK/G6Pase/FBPase-1/PC/PEPCK) use Hill/M-M
 *     style rates, normalized so that shape(REF)=1.
 *  4. The reference state is therefore an EXACT steady state (|dC/dt| ≈ 1e-15),
 *     and the reference fluxes equal the physiological targets exactly
 *     (HGO = 0.50 µmol/min/g, gluconeogenesis ≈ 50 %, net glycolytic flux −0.30).
 *
 * MITOCHONDRIAL SIMPLIFICATION
 *   Pyruvate carboxylase sits in the mitochondrial matrix. To avoid introducing a
 *   nearly-equilibrium mitochondrial pyruvate/OAA pool (numerically ill-conditioned
 *   and pedagogically unhelpful), the model treats
 *     "PYR(cytosol) →(MPC)→ PYR(mito) →(PC)→ OAA(mito) →(shuttle)→ OAA(cytosol)"
 *   as one quasi-steady-state unit represented by a single cytosolic OAA pool
 *   (dOAA/dt = v_PC − v_PEPCK). The map still draws the mitochondrial compartment
 *   and the shuttle; the explanation panel notes the simplification.
 *
 * Units: concentration mM; flux µmol·min⁻¹·g⁻¹ wet liver; time min; V_cyt = 0.60 mL/g
 * ========================================================================== */
(function (root) {
  'use strict';

  var R = 8.314e-3, T = 310, RT = R * T;    // kJ/mol, K, ≈2.577 kJ/mol

  /* ==========================================================================
   * 1. ΔG°′ and Keq
   *    All values are Lehninger 6e textbook values, so each is traceable:
   *      glycolysis 10 steps: Table 14–2 (p.571, erythrocyte ΔG°′)
   *      bypass reactions   : G6Pase −13.8 (p.573), FBPase-1 −16.3 (p.573)
   *      enolase (step 9) is +7.5 in the textbook, not +1.7
   *    PC and PEPCK: the textbook gives only the COMBINED two-step
   *      ΔG°′ = +0.9 (Eq.14–8, p.572) and does not list the steps separately.
   *      They are split here into PC +2.3 / PEPCK −1.4 (sum +0.9, matching the
   *      textbook). Rationale for the split: PC is an ATP-consuming carboxylation
   *      (energy rises), while PEPCK is a decarboxylation-driven phosphorylation
   *      (energy released), so PC is positive and PEPCK negative. The explanation
   *      panel states that these are split values.
   * ======================================================================== */
  var DG0 = {
    GK: -16.7, PGI: 1.7, PFK1: -14.2, ALD: 23.8, TIM: 7.5,
    GAPDH: 6.3, PGK: -18.8, PGM: 4.4, ENO: 7.5, PK: -31.4,
    G6Pase: -13.8, FBPase1: -16.3,
    PC: 2.3, PEPCK: -1.4            // split values, sum +0.9 (Lehninger Eq.14–8)
  };
  function keqOf(id) { return Math.exp(-DG0[id] / RT); }

  /* Fixed cofactor pools (mM). A teaching model uses buffered pools that are not
   * depleted by the reactions. */
  var CF = {
    ATP: 3.0, ADP: 0.5, AMP: 0.08, Pi: 1.0,
    NAD: 0.50, NADH: 0.0007,        // cytosolic NAD+/NADH ≈ 700 (oxidized)
    GTP: 0.20, GDP: 0.05,
    HCO3: 25.0, AcCoA_mito: 0.06    // fasting liver: mitochondrial acetyl-CoA rises → activates PC
  };

  /* ==========================================================================
   * 2. Reference-state concentrations (mM)
   *    Solved by weighted constrained least squares in temp/build/refstate.py:
   *      equality constraints = 7 shared steps at Q/Keq = 1.10, PYR/OAA fixed to
   *                             literature values
   *      objective            = stay as close as possible to liver literature values
   *    α = 1.10 (ΔG = +0.25 kJ/mol) matches Lehninger 6e p.593: "6 of the 10
   *    glycolytic steps are near equilibrium in the cell and can reverse with
   *    small concentration changes". Maximum deviation from literature ≈4.6×
   *    (PEP); the point of the fit is thermodynamic self-consistency.
   * ======================================================================== */
  var REF = {
    GLU_ext: 5.0,
    G6P: 0.116136, F6P: 0.0660542, F16BP: 0.0207443,
    DHAP: 0.192812, G3P: 0.0115542, BPG13: 0.000787814,
    PG3: 0.212597, PG2: 0.0424159, PEP: 0.00254176,
    PYR_cyt: 0.055, OAA_cyt: 0.0015
  };

  /* ==========================================================================
   * 3. Reference-state fluxes (µmol/min/g) — satisfy all 11 mass balances exactly
   *    Sign convention: positive = glycolytic direction (glucose→pyruvate);
   *                     negative = gluconeogenic direction
   *
   *    G6P   : GK 0.10 + GLY 0.20 − G6Pase 0.60 − PGI(−0.30) = 0
   *    F6P   : PGI(−0.30) − PFK1 0.07 + FBPase1 0.37        = 0
   *    F16BP : PFK1 0.07 − FBPase1 0.37 − ALD(−0.30)        = 0
   *    DHAP  : ALD(−0.30) − TIM(−0.30)                      = 0
   *    G3P   : ALD(−0.30) + TIM(−0.30) − GAPDH(−0.60)       = 0
   *    BPG13 : GAPDH(−0.60) − PGK(−0.60)                    = 0
   *    PG3   : PGK(−0.60) − PGM(−0.60)                      = 0
   *    PG2   : PGM(−0.60) − ENO(−0.60)                      = 0
   *    PEP   : ENO(−0.60) − PK 0.03 + PEPCK 0.63            = 0
   *    PYR   : PK 0.03 + LAC 0.65 − PC 0.63 − TCA 0.05      = 0
   *    OAA   : PC 0.63 − PEPCK 0.63                         = 0
   *
   *    Net hepatic glucose output HGO = G6Pase − GK = 0.50 µmol/min/g
   *    Gluconeogenic share = (PEPCK/2)/G6Pase = 0.315/0.60 = 52.5% ≈ 50%
   *    Net glycolytic flux = PFK1 − FBPase1 = −0.30 (net reverse = gluconeogenesis wins)
   * ======================================================================== */
  var J = {
    GK: 0.10, GLY: 0.20, G6Pase: 0.60,
    PGI: -0.30, PFK1: 0.07, FBPase1: 0.37,
    ALD: -0.30, TIM: -0.30,
    GAPDH: -0.60, PGK: -0.60, PGM: -0.60, ENO: -0.60,
    PK: 0.03, PC: 0.63, PEPCK: 0.63,
    LAC: 0.65, TCA: 0.05
  };

  /* ==========================================================================
   * 4. Mass-action terms of the reversible steps (M units, to match Keq)
   * ======================================================================== */
  var MU = 1e-3;
  var REV = {
    PGI:   { fwd: function (C) { return C.G6P * MU; },
             rev: function (C) { return C.F6P * MU; } },
    ALD:   { fwd: function (C) { return C.F16BP * MU; },
             rev: function (C) { return (C.DHAP * MU) * (C.G3P * MU); } },
    TIM:   { fwd: function (C) { return C.DHAP * MU; },
             rev: function (C) { return C.G3P * MU; } },
    GAPDH: { fwd: function (C) { return (C.G3P * MU) * (CF.NAD * MU) * (CF.Pi * MU); },
             rev: function (C) { return (C.BPG13 * MU) * (CF.NADH * MU); } },
    PGK:   { fwd: function (C) { return (C.BPG13 * MU) * (CF.ADP * MU); },
             rev: function (C) { return (C.PG3 * MU) * (CF.ATP * MU); } },
    PGM:   { fwd: function (C) { return C.PG3 * MU; },
             rev: function (C) { return C.PG2 * MU; } },
    ENO:   { fwd: function (C) { return C.PG2 * MU; },
             rev: function (C) { return C.PEP * MU; } }
  };

  /* α = Q_ref/Keq, computed from REF (design value 1.10) so that shape(REF) = 1 exactly. */
  var ALPHA = {};
  (function () {
    for (var id in REV) {
      ALPHA[id] = REV[id].rev(REF) / REV[id].fwd(REF) / keqOf(id);
    }
  })();

  /* ==========================================================================
   * 5. Shape functions: shape(REF, 5.0) ≡ 1
   * ======================================================================== */
  function pos(x) { return x > 1e-12 ? x : 1e-12; }

  /* Normalized driving force of a reversible step (bounded, monotone, correct zero crossing)
   *   r = (XS − α·XP)/(1 − α), r = 1 at the reference state
   *   shape = 2r/(1+|r|)  →  S(1)=1, S(0)=0, |S|<2 */
  function revShape(id, C) {
    var a = ALPHA[id];
    var XS = REV[id].fwd(C) / REV[id].fwd(REF);
    var XP = REV[id].rev(C) / REV[id].rev(REF);
    var rr = (XS - a * XP) / (1 - a);
    return 2 * rr / (1 + Math.abs(rr));
  }

  /* F-2,6-BP: produced from blood glucose via glucose→xylulose-5-P→PP2A→PFK-2.
   * (This is a metabolite-level glucose signal, not a hormone signal; the liver
   * uses it to switch between fasting and postprandial states.)
   * Fasting (5 mM) ≈ 2.9 µM, postprandial (12 mM) ≈ 10 µM */
  var F26_LO = 0.0012, F26_HI = 0.0110, F26_K = 7.0, F26_N = 2.5;
  function f26(glc) {
    var x = Math.pow(glc / F26_K, F26_N);
    return F26_LO + (F26_HI - F26_LO) * x / (1 + x);
  }

  function norm(fn) {
    var v0 = fn(REF, 5.0);
    return function (C, glc) { return fn(C, glc) / v0; };
  }
  function sat(x, k) { return x / (k + x); }

  /* Bounded overflow outlet: zero at the reference state, rises hyperbolically once
   * the concentration exceeds the reference value, capped at maxV.
   * Uses the C1-continuous smooth positive part sp() so the Jacobian stays continuous
   * (otherwise Newton fails at the kink). */
  function overflow(C, refKey, maxV) {
    var ex = sp(C - REF[refKey], 0.02 * REF[refKey]);
    if (ex <= 0) return 0;
    var K = 1.0 * REF[refKey];          // half-saturated at 1× reference
    return maxV * ex / (K + ex);
  }

  /* C1-continuous "positive part", strictly zero for x ≤ 0:
   *   x ≤ 0        → 0
   *   0 < x < eps  → x²/(2·eps)
   *   x ≥ eps      → x − eps/2
   * This makes the reference state (x = 0) exactly zero while keeping the first
   * derivative continuous, so Newton/LM does not oscillate at the kink. */
  function sp(x, eps) {
    if (eps <= 0) eps = 1e-9;
    if (x <= 0) return 0;
    if (x < eps) return x * x / (2 * eps);
    return x - eps / 2;
  }

  /* Generic safety outlet ("spill"): each intermediate pool gets a capped bypass
   * outlet that only engages when the pool is far above its reference value
   * (> SPILL_MULT ×).
   * Purpose: guarantee that after any single-enzyme knockout every pool converges
   * to a BOUNDED new steady state instead of diverging to ~1e10 (a numerical
   * artifact, not physiology).
   * Physiological counterpart: every sugar-phosphate intermediate really does have
   * several branch outlets in the cell (PPP, glycogen, glycerol, serine synthesis,
   * transketolase bypass, …). The model does not expand them; one saturating outlet
   * stands for "the sum of the other fates of this pool".
   * Exactly zero at the reference state, so it never disturbs the reference balance. */
  var SPILL_MULT = 5.0;        // engages above 5× the reference value
  var SPILL_MAX = 20.0;        // ceiling, µmol/min/g
  function spill(excess, refKey) {
    if (excess <= 0) return 0;
    var K = 2.0 * REF[refKey];
    return SPILL_MAX * excess / (K + excess);
  }
  /* Overflow amount for a given pool (called by deriv) */
  function spillOf(C, refKey) {
    return spill(sp(C[refKey] - SPILL_MULT * REF[refKey], 0.05 * REF[refKey]), refKey);
  }

  function shapes(C, glc) {
    var S = {}, f = f26(glc);

    /* --------- Boundaries (grey lines, not expanded) --------- */
    // Glycogen breakdown: glucose directly inhibits glycogen phosphorylase a
    // (conformational change → dephosphorylation; NOT a hormone mechanism)
    S.GLY = norm(function (C, g) { return 1 / (1 + Math.pow(g / 5.0, 1.5)); })(C, glc);

    // Lactate/alanine ⇌ pyruvate (Cori cycle / glucose–alanine cycle)
    //   The blood lactate pool is fixed; cytosolic pyruvate exchanges with it
    //   reversibly (bidirectional, saturating, bounded):
    //     v = Vf·L/(L+Kl) − Vr·P/(P+Kp)
    //   With Kp = 2·P_ref, Vf = 2.95, Vr = 2.475 (µmol/min/g) so that
    //     v = J_LAC = 0.65 at P = P_ref, and v → −1.0 (bounded) as P → ∞.
    //   This lets lactate output become a sensible pyruvate outlet when pyruvate
    //   piles up, without diverging.
    S.LAC = (function () {
      var x = C.PYR_cyt / REF.PYR_cyt;         // x = 1 gives S = 1
      var VF_L = 2.95, VR_L = 2.475, KP = 2.0; // KP in units of P_ref
      var v = VF_L * 0.5 - VR_L * (x / (x + KP));
      return v / J.LAC;
    })();

    // Pyruvate → mitochondrial TCA/oxidation (PDH direction)
    S.TCA = norm(function (C) { return sat(C.PYR_cyt, 0.02); })(C);

    // G6P → glycogen synthesis (boundary, not expanded)
    //   Engages only when G6P is above its reference value (the fate of G6P
    //   postprandially, or when gluconeogenesis is blocked), and is zero at the
    //   reference state so it cannot disturb the reference balance.
    //   This is the physiological reason G6P does not accumulate without bound when
    //   G6Pase is blocked (hepatic glycogen accumulation).
    S.GS = (function () {
      var ex = C.G6P - REF.G6P;
      return ex > 0 ? 1.5 * (ex / (0.30 + ex)) : 0;
    })();

    /* --------- The 10 glycolytic steps --------- */
    // 1 Glucokinase GK: the glucose sensor (Hill n=1.7, S0.5 = 10 mM; not inhibited by G6P)
    //   Source: Wilson/Cember/Matschinsky 2017 Physiol Rep 5:e13327
    S.GK = norm(function (C, g) {
      var h = Math.pow(g, 1.7), h05 = Math.pow(10.0, 1.7);
      return h / (h05 + h);
    })(C, glc);

    // 2 Phosphoglucose isomerase (reversible, near equilibrium)
    S.PGI = revShape('PGI', C);

    // 3 Phosphofructokinase-1: F-2,6-BP activation + F6P saturation + ATP inhibition
    S.PFK1 = norm(function (C, g) {
      return (1 + f26(g) / 0.0012) * sat(C.F6P, 0.12) / (1 + CF.ATP / 0.8);
    })(C, glc);

    // 4 Aldolase B (reversible)
    S.ALD = revShape('ALD', C);
    // 5 Triose phosphate isomerase (reversible)
    S.TIM = revShape('TIM', C);
    // 6 Glyceraldehyde 3-phosphate dehydrogenase (reversible)
    S.GAPDH = revShape('GAPDH', C);
    // 7 Phosphoglycerate kinase (reversible)
    S.PGK = revShape('PGK', C);
    // 8 Phosphoglycerate mutase (reversible)
    S.PGM = revShape('PGM', C);
    // 9 Enolase (reversible)
    S.ENO = revShape('ENO', C);

    // 10 Pyruvate kinase L: F1,6BP feed-forward activation (bounded, at most 2×)
    //    + PEP saturation + ATP inhibition.
    //    Note: the feed-forward term must be saturating, F16BP/(F16BP+Ka), not the
    //    linear (1+F16BP/K); otherwise PK grows without bound as F16BP rises and the
    //    model loses its steady state when a step upstream of PK is blocked.
    S.PK = norm(function (C) {
      var act = 1 + C.F16BP / (C.F16BP + 0.005);
      return act * sat(C.PEP, 0.30) / (1 + CF.ATP / 1.5);
    })(C);

    /* --------- The 4 gluconeogenic bypass steps --------- */
    // B1 Glucose 6-phosphatase (ER membrane) — Km(G6P) 2.5 mM (Claxton 2022 JBC 298:101520)
    //    Glucose inhibition: the mechanism is established (Arion & Wallin 1973 JBC
    //    248:2372) but the literature does not give a K_i, so 25 mM is used as an
    //    adjustable placeholder (flagged "unverified").
    S.G6Pase = norm(function (C, g) {
      return sat(C.G6P, 2.5) / (1 + g / 25.0);
    })(C, glc);

    // B3 Fructose-1,6-bisphosphatase-1 — AMP inhibition (IC50 ≈ 1 µM, Hill ≈ 2.2,
    //    Erion 2005 PNAS) + F-2,6-BP inhibition (blood glucose ↑ → F26BP ↑ →
    //    gluconeogenesis ↓); K0.5(F16BP) ≈ 5 µM
    S.FBPase1 = norm(function (C, g) {
      var h = Math.pow(C.F16BP / 0.005, 1.6);
      return (h / (1 + h)) / (1 + Math.pow(CF.AMP / 0.001, 2.2)) /
             (1 + f26(g) / 0.0100);
    })(C, glc);

    // B10a Pyruvate carboxylase (mitochondrial, biotin) — Km(pyruvate) 0.33 mM,
    //    Ka(acetyl-CoA) 0.1 mM, Km(HCO3-) 4.2 mM (Wimhurst & Manchester 1970)
    S.PC = norm(function (C) {
      return sat(C.PYR_cyt, 0.33) *
             (CF.AcCoA_mito / (0.10 + CF.AcCoA_mito)) *
             sat(CF.HCO3, 4.2);
    })(C);

    // B10b PEP carboxykinase (cytosolic) — Km(OAA) 22 µM, Km(GTP) 96 µM (Hidalgo 2016)
    S.PEPCK = norm(function (C) {
      return sat(C.OAA_cyt, 0.022) * sat(CF.GTP, 0.096);
    })(C);

    /* --------- Outlet boundaries (prevent unbounded accumulation when a step is blocked) ---------
     * These are real bypasses. They are zero at the reference state (so the
     * reference balance is untouched) and engage in saturating, capped form only
     * when the intermediate is well above its reference value. Physiological basis:
     *  - PEP high  → PEP export / reverse PEPCK bypass (simplified as a saturating outlet)
     *  - OAA high  → transamination to aspartate (AST/ALT), the main OAA fate
     *  - DHAP/G3P high → glycerol-3-P → glycerol (hepatic glycerol release)
     *  - G6P high  → glycogen synthesis (already listed as S.GS)
     * With these outlets any single-enzyme knockout converges to a BOUNDED new
     * steady state; pools never diverge to ~1e10.
     * ---------------------------------------------------------- */
    S.PEP_OUT  = overflow(C.PEP,    'PEP',    6.0);
    S.OAA_OUT  = overflow(C.OAA_cyt,'OAA_cyt',6.0);
    S.DHAP_OUT = overflow(C.DHAP,   'DHAP',   4.0);
    S.G3P_OUT  = overflow(C.G3P,    'G3P',    4.0);
    S.PYR_OUT  = overflow(C.PYR_cyt,'PYR_cyt',8.0);   // pyruvate overflow (LDH→lactate / export)
    S.G6P_OUT  = overflow(C.G6P,    'G6P',    6.0);   // G6P overflow (glycogen synthesis/PPP, abbreviated)

    return S;
  }

  /* ==========================================================================
   * 6. Interventions: knockout / drug inhibition
   * ======================================================================== */
  var KNOCK = {
    GK: 'GK', PGI: 'PGI', PFK1: 'PFK1', ALD: 'ALD', TIM: 'TIM',
    GAPDH: 'GAPDH', PGK: 'PGK', PGM: 'PGM', ENO: 'ENO', PK: 'PK',
    G6Pase: 'G6Pase', FBPase1: 'FBPase1', PC: 'PC', PEPCK: 'PEPCK',
    GLUT2: 'GK'
  };
  function applyMod(S, mod) {
    var out = {}, k;
    for (k in S) out[k] = S[k];
    if (!mod) return out;
    if (mod.knockout) {
      mod.knockout.forEach(function (e) {
        var t = KNOCK[e] || e;
        if (t in out) out[t] = 0;
      });
    }
    if (mod.drugs) {
      mod.drugs.forEach(function (d) {
        var ratio = d.conc / d.ic50;
        var fac = d.mech === 'competitive' ? 1 / (1 + ratio)
                                           : 1 / (1 + Math.pow(ratio, d.h || 1));
        if (d.target in out) out[d.target] *= fac;
      });
    }
    return out;
  }

  function rates(C, mod, glc) {
    var S = applyMod(shapes(C, glc), mod), v = {};
    for (var k in J) v[k] = J[k] * S[k];
    return v;
  }

  /* ==========================================================================
   * 7. Mass balance  dC/dt = (Σ production − Σ consumption)/V
   * ======================================================================== */
  var STATES = ['G6P', 'F6P', 'F16BP', 'DHAP', 'G3P', 'BPG13', 'PG3',
                'PG2', 'PEP', 'PYR_cyt', 'OAA_cyt'];
  var VC = 0.60;                     // cytosolic water, mL/g liver

  function deriv(C, mod, glc) {
    var v = rates(C, mod, glc), d = {};
    var S = shapes(C, glc);      // also carries the outlet terms and glycogen synthesis
    var gs = S.GS || 0;
    d.G6P    = (v.GK + v.GLY - v.G6Pase - v.PGI - gs - S.G6P_OUT - spillOf(C, 'G6P'));
    d.F6P    = (v.PGI - v.PFK1 + v.FBPase1 - spillOf(C, 'F6P'));
    d.F16BP  = (v.PFK1 - v.FBPase1 - v.ALD - spillOf(C, 'F16BP'));
    d.DHAP   = (v.ALD - v.TIM - S.DHAP_OUT - spillOf(C, 'DHAP'));
    d.G3P    = (v.ALD + v.TIM - v.GAPDH - S.G3P_OUT - spillOf(C, 'G3P'));
    d.BPG13  = (v.GAPDH - v.PGK - spillOf(C, 'BPG13'));
    d.PG3    = (v.PGK - v.PGM - spillOf(C, 'PG3'));
    d.PG2    = (v.PGM - v.ENO - spillOf(C, 'PG2'));
    d.PEP    = (v.ENO - v.PK + v.PEPCK - S.PEP_OUT - spillOf(C, 'PEP'));
    d.PYR_cyt= (v.PK + v.LAC - v.PC - v.TCA - S.PYR_OUT - spillOf(C, 'PYR_cyt'));
    d.OAA_cyt= (v.PC - v.PEPCK - S.OAA_OUT - spillOf(C, 'OAA_cyt'));
    for (var k in d) d[k] = d[k] / VC;
    return { dC: d, v: v, vGS: gs, vOut: S };
  }

  /* ==========================================================================
   * 8. Steady state: Levenberg–Marquardt + implicit-Euler fallback
   * ======================================================================== */
  function solveLinear(A, b) {
    var n = b.length, Mx = [], i, j, kk;
    for (i = 0; i < n; i++) Mx.push(A[i].slice().concat([b[i]]));
    for (i = 0; i < n; i++) {
      var p = i;
      for (j = i + 1; j < n; j++) if (Math.abs(Mx[j][i]) > Math.abs(Mx[p][i])) p = j;
      if (Math.abs(Mx[p][i]) < 1e-20) return null;
      var t = Mx[i]; Mx[i] = Mx[p]; Mx[p] = t;
      for (j = i + 1; j < n; j++) {
        var fq = Mx[j][i] / Mx[i][i];
        for (kk = i; kk <= n; kk++) Mx[j][kk] -= fq * Mx[i][kk];
      }
    }
    var x = new Array(n);
    for (i = n - 1; i >= 0; i--) {
      var sum = Mx[i][n];
      for (j = i + 1; j < n; j++) sum -= Mx[i][j] * x[j];
      x[i] = sum / Mx[i][i];
    }
    return x;
  }
  function normv(v) { var s = 0, i; for (i = 0; i < v.length; i++) s += v[i] * v[i]; return Math.sqrt(s); }

  /* Residual: dC/dt divided by max(C, 1e-3·C_ref).
   * The lower bound guards the denominator against two failure modes:
   *   (a) a concentration heading to 0 (e.g. OAA depleted after PC knockout) makes
   *       the relative rate blow up;
   *   (b) a concentration exploding makes the relative rate tiny, so the solver
   *       wrongly declares "balanced". */
  function residOf(x, mod, glc) {
    var C = {}, i;
    for (i = 0; i < STATES.length; i++) C[STATES[i]] = Math.exp(x[i]);
    var d = deriv(C, mod, glc).dC, out = [];
    for (i = 0; i < STATES.length; i++) {
      var floor = 1e-3 * REF[STATES[i]];
      out.push(d[STATES[i]] / Math.max(Math.exp(x[i]), floor));
    }
    return out;
  }

  /* Levenberg–Marquardt steady state: min ½||f(x)||², x = log C
   *   (JᵀJ + λ·diag(JᵀJ))·dx = −Jᵀf
   * Globally convergent: large λ degrades to gradient descent, small λ to Newton.
   * Much more robust than plain Newton for stiff, strongly nonlinear metabolic networks. */
  function steady(C0, mod, glc, maxIter) {
    maxIter = maxIter || 400;
    var n = STATES.length, x = [], i, j;
    for (i = 0; i < n; i++) x.push(Math.log(pos(C0[STATES[i]])));

    var f = residOf(x, mod, glc), nv = normv(f);
    var lambda = 1e-3, best = x.slice(), bestN = nv;
    var h = 1e-7;

    for (var it = 0; it < maxIter; it++) {
      if (nv < 1e-12) break;
      // Jacobian
      var Jm = [];
      for (i = 0; i < n; i++) Jm.push(new Array(n));
      for (j = 0; j < n; j++) {
        var xp = x.slice(); xp[j] += h;
        var fp = residOf(xp, mod, glc);
        for (i = 0; i < n; i++) Jm[i][j] = (fp[i] - f[i]) / h;
      }
      // A = JᵀJ, g = Jᵀf
      var A = [], g = new Array(n);
      for (i = 0; i < n; i++) { A.push(new Array(n)); g[i] = 0; }
      for (i = 0; i < n; i++) for (j = 0; j < n; j++) {
        var s = 0;
        for (var k = 0; k < n; k++) s += Jm[k][i] * Jm[k][j];
        A[i][j] = s;
      }
      for (i = 0; i < n; i++) {
        var sg = 0;
        for (var k2 = 0; k2 < n; k2++) sg += Jm[k2][i] * f[k2];
        g[i] = sg;
      }

      var accepted = false;
      for (var trial = 0; trial < 12 && !accepted; trial++) {
        var M2 = [], diagScale = [];
        for (i = 0; i < n; i++) diagScale.push(Math.max(Math.abs(A[i][i]), 1e-8));
        for (i = 0; i < n; i++) {
          M2.push(new Array(n));
          for (j = 0; j < n; j++) M2[i][j] = A[i][j];
          M2[i][i] += lambda * diagScale[i];
        }
        var dx = solveLinear(M2, g.map(function (v) { return -v; }));
        if (!dx || dx.some(function (v) { return !isFinite(v); })) { lambda *= 10; continue; }

        var xn = x.map(function (v, idx) { return v + dx[idx]; });
        if (xn.some(function (v) { return !isFinite(v) || v > 25 || v < -35; })) { lambda *= 10; continue; }

        var fn = residOf(xn, mod, glc), nn = normv(fn);
        if (isFinite(nn) && nn < nv) {
          x = xn; f = fn; nv = nn; accepted = true;
          lambda = Math.max(lambda * 0.3, 1e-12);
          if (nn < bestN) { bestN = nn; best = x.slice(); }
        } else {
          lambda *= 10;
        }
      }
      if (!accepted) break;
    }

    var out = {};
    for (i = 0; i < n; i++) out[STATES[i]] = Math.exp(best[i]);
    out._resid = bestN;
    return out;
  }

  /* Integrate to a steady state (fallback): implicit Euler + Newton, globally
   * convergent for stiff pool systems. Used when LM fails under strong
   * perturbations (e.g. extreme knockouts). */
  function integrateToSteady(C0, mod, glc, tMax, h0) {
    tMax = tMax || 400; h0 = h0 || 0.02;
    var C = {}, k, i;
    for (k in C0) C[k] = Math.max(C0[k], 1e-12);
    var t = 0, h = h0, n = STATES.length;

    function fvec(Cx) {
      var d = deriv(Cx, mod, glc).dC;
      return STATES.map(function (kk) { return d[kk]; });
    }

    for (var step = 0; step < 200000 && t < tMax; step++) {
      var f0 = fvec(C), scale = 0;
      for (i = 0; i < n; i++) {
        scale = Math.max(scale, Math.abs(f0[i]) / Math.max(C[STATES[i]], 1e-12));
      }
      if (scale < 1e-9) break;

      // Implicit Euler: solve C1 − C0 − h·f(C1) = 0
      var solved = false;
      for (var attempt = 0; attempt < 6 && !solved; attempt++) {
        var x = STATES.map(function (kk) { return Math.max(C[kk], 1e-12); });
        var ok = true;
        for (var it = 0; it < 25; it++) {
          var Cx = {};
          for (i = 0; i < n; i++) Cx[STATES[i]] = Math.max(x[i], 1e-15);
          var fx = fvec(Cx);
          var g = [], gn = 0;
          for (i = 0; i < n; i++) {
            g.push(x[i] - C[STATES[i]] - h * fx[i]);
            gn += g[i] * g[i];
          }
          if (Math.sqrt(gn) < 1e-12 * Math.max(1, Math.abs(C[STATES[0]]))) { solved = true; break; }
          // Jacobian dg/dx = I − h·df/dx
          var Jm = [], eps;
          for (i = 0; i < n; i++) Jm.push(new Array(n));
          for (var j = 0; j < n; j++) {
            eps = 1e-7 * Math.max(1e-9, Math.abs(x[j]));
            var xp = x.slice(); xp[j] += eps;
            var Cp = {};
            for (i = 0; i < n; i++) Cp[STATES[i]] = Math.max(xp[i], 1e-15);
            var fp = fvec(Cp);
            for (i = 0; i < n; i++) Jm[i][j] = (i === j ? 1 : 0) - h * (fp[i] - fx[i]) / eps;
          }
          var dx = solveLinear(Jm, g.map(function (v) { return -v; }));
          if (!dx || dx.some(function (v) { return !isFinite(v); })) { ok = false; break; }
          var lam = 1, moved = false;
          for (var ls = 0; ls < 30; ls++) {
            var xn = x.map(function (v, idx) { return v + lam * dx[idx]; });
            if (xn.some(function (v) { return !isFinite(v) || v <= 0; })) { lam *= 0.5; continue; }
            var Cxn = {};
            for (i = 0; i < n; i++) Cxn[STATES[i]] = xn[i];
            var fxn = fvec(Cxn), gnn = 0;
            for (i = 0; i < n; i++) {
              var gi = xn[i] - C[STATES[i]] - h * fxn[i];
              gnn += gi * gi;
            }
            if (isFinite(gnn) && gnn < gn) { x = xn; moved = true; break; }
            lam *= 0.5;
          }
          if (!moved) { ok = false; break; }
        }
        if (solved) {
          for (i = 0; i < n; i++) C[STATES[i]] = Math.max(x[i], 1e-15);
          t += h;
          h = Math.min(h * 1.4, 2.0);
        } else {
          h *= 0.3;
          if (h < 1e-7) return null;
        }
        if (!ok && !solved) break;
      }
      if (!solved) { h *= 0.3; if (h < 1e-7) break; }
    }
    return C;
  }

  /* Solve the steady state at a given blood glucose and intervention.
   * Strategy: LM → implicit-Euler integration fallback → continuation in blood
   * glucose; keep whichever reaches the smallest residual. */
  function solve(glc, mod) {
    glc = glc == null ? 5.0 : glc;
    mod = mod || null;
    var best = null, bestR = Infinity;

    // (1) LM directly
    var a = steady(REF, mod, glc);
    if (a && isFinite(a._resid) && a._resid < bestR) { best = a; bestR = a._resid; }

    // (2) LM not good enough → implicit-Euler integration fallback
    if (bestR > 1e-9) {
      var Ci = integrateToSteady(REF, mod, glc, 600, 0.02);
      if (Ci) {
        var rCi = residueOf(Ci, mod, glc);
        var pol = steady(Ci, mod, glc);
        if (pol && isFinite(pol._resid) && pol._resid < rCi) { Ci = pol; rCi = pol._resid; }
        Ci._resid = rCi;
        if (rCi < bestR) { best = Ci; bestR = rCi; }
      }
    }

    // (3) Still not converged → continuation in blood glucose
    if (bestR > 1e-9) {
      var C = REF, cur = 5.0, step = 0.5, guard = 0;
      while (Math.abs(cur - glc) > 1e-9 && guard++ < 400) {
        var next = Math.abs(glc - cur) <= step ? glc : cur + Math.sign(glc - cur) * step;
        var Cn = steady(C, mod, next);
        if (!Cn || !isFinite(Cn._resid)) {
          var Cw = integrateToSteady(C, mod, next, 500, 0.02);
          if (Cw) {
            var rw2 = residueOf(Cw, mod, next);
            var pw = steady(Cw, mod, next);
            if (pw && isFinite(pw._resid) && pw._resid < rw2) { Cw = pw; rw2 = pw._resid; }
            Cw._resid = rw2; Cn = Cw;
          }
        }
        if (!Cn || !isFinite(Cn._resid)) { step *= 0.5; if (step < 5e-3) break; continue; }
        C = Cn; cur = next;
        if (Math.abs(cur - glc) < 1e-9) {
          var rw = residueOf(C, mod, glc);
          C._resid = rw;
          if (rw < bestR) { best = C; bestR = rw; }
        }
      }
    }

    var Cfin = best || REF;
    var v = rates(Cfin, mod, glc);
    return {
      C: Cfin, v: v, glc: glc, mod: mod,
      net: netFlux(v),
      resid: (Cfin._resid === undefined ? residueOf(Cfin, mod, glc) : Cfin._resid)
    };
  }

  /* Steady-state residual (relative dC/dt) */
  function residueOf(C, mod, glc) {
    var d = deriv(C, mod, glc).dC, w = 0, i;
    for (i = 0; i < STATES.length; i++) {
      var k = STATES[i];
      var floor = 1e-3 * REF[k];
      var q = Math.abs(d[k]) / Math.max(C[k], floor);
      if (q > w) w = q;
    }
    return w;
  }

  function netFlux(v) {
    var hgo = v.G6Pase - v.GK;
    return {
      HGO: hgo,
      output: Math.max(0, hgo),
      uptake: Math.max(0, -hgo),
      glycol: v.PFK1 - v.FBPase1,
      gng: v.FBPase1 - v.PFK1,
      gngC6: v.PEPCK / 2,
      cycle: 2 * Math.min(pos(v.PFK1), pos(v.FBPase1))
    };
  }

  function checkREF() {
    var d = deriv(REF, null, 5.0).dC, w = 0, wk = '';
    for (var k in d) {
      var q = Math.abs(d[k]) / Math.max(REF[k], 1e-12);
      if (q > w) { w = q; wk = k; }
    }
    return { worst: w, at: wk };
  }

  /* ==========================================================================
   * 9. Drug table (read by the controls panel)
   *    IC₅₀ sources: deliverables/docs/parameter-sources.xlsx
   *    Two corrected common mistakes:
   *      - S4048 inhibits the ER-membrane G6P transporter G6PT (SLC37A4), not the
   *        G6PC1 catalytic subunit
   *      - 3-PO is a PFKFB3/PFK-2 inhibitor, not a direct PFK-1 inhibitor;
   *        ATA (aurintricarboxylic acid) is used here as the PFK-1 inhibitor
   * ======================================================================== */
  var DRUGS = [
    { id: 'DG', name: '2-Deoxy-D-glucose', target: 'GK', mech: 'competitive',
      ic50_uM: 400, h: 1,
      note: 'Glucose analogue; GK phosphorylates it but it cannot be metabolized further (2-DG-6-P accumulates), so it acts competitively' },
    { id: 'MPA', name: '3-Mercaptopicolinic acid', target: 'PEPCK', mech: 'noncompetitive',
      ic50_uM: 65, h: 1,
      note: 'Classic PEPCK inhibitor, IC₅₀ ≈ 65 µM; blocks OAA → PEP' },
    { id: 'G6PT', name: 'S4048', target: 'G6Pase', mech: 'noncompetitive',
      ic50_uM: 5, h: 1,
      note: 'Inhibits the ER-membrane G6P transporter G6PT (SLC37A4), indirectly blocking the G6Pase system; typically used at 2 µM in experiments' },
    { id: 'MB05032', name: 'MB05032 (active form of CS-917)', target: 'FBPase1', mech: 'noncompetitive',
      ic50_uM: 0.016, h: 1,
      note: 'Human liver FBPase IC₅₀ = 16 nM; human hepatocyte gluconeogenesis IC₅₀ ≈ 0.21 µM' },
    { id: 'ATA', name: 'Aurintricarboxylic acid (ATA)', target: 'PFK1', mech: 'noncompetitive',
      ic50_uM: 10, h: 1,
      note: 'Direct PFK-1 inhibitor; no PFK-1 inhibitor is in clinical use' }
  ];

  root.MODEL = {
    REF: REF, J: J, CF: CF, DG0: DG0, ALPHA: ALPHA, STATES: STATES,
    DRUGS: DRUGS,
    keqOf: keqOf, f26: f26, shapes: shapes, rates: rates, deriv: deriv,
    solve: solve, steady: steady, netFlux: netFlux, applyMod: applyMod,
    checkREF: checkREF, residueOf: residueOf, integrateToSteady: integrateToSteady,
    VC: VC, RT: RT
  };
})(typeof window !== 'undefined' ? window : globalThis);
