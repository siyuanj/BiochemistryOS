/* =============================================================================
 * content.js — explanation-panel copy for the English edition.
 * -----------------------------------------------------------------------------
 * Single assignment; no imports, no DOM access, no network.
 * Sections: metabolites (12) / reactions (17) / enzymes+transporters (17) /
 *           pathways (2) / glossary (12) / kinetic notes (4)
 * All values traceable to Lehninger 6e or the cited papers; see
 * deliverables/docs/parameter-sources.xlsx for the per-parameter source table.
 * ========================================================================== */
window.CONTENT = {
  "meta": {
    "version": "1.0",
    "scope": "Scope: the glucose ⇄ pyruvate segment inside the hepatocyte — the 10 steps of glycolysis (cytosol) plus the 4 bypass steps of gluconeogenesis (pyruvate carboxylase PC in the mitochondrial matrix, PEP carboxykinase PEPCK in the cytosol, fructose 1,6-bisphosphatase-1 FBPase-1 in the cytosol, and glucose 6-phosphatase G6Pase on the luminal face of the ER membrane). Glycogen breakdown→G6P, lactate/alanine→pyruvate, and pyruvate→mitochondrial TCA are indicated only as gray boundary labels to account for material flow and are not developed within this model; the PPP, lactate fermentation, and fatty acid and amino acid metabolism are likewise not developed.",
    "disclaimer": "All numerical values on this page come from Lehninger 6e (Ch14/Ch15, partly Ch11/Ch20) and the course lecture slides. Kinetic constants such as Km and kcat are given as literature orders of magnitude or ranges rather than single measured values, and they differ between textbook editions. This tool is intended for understanding pathway topology and qualitative/semi-quantitative trends and must not be used as a basis for clinical judgment, drug dosing, or quantitative laboratory work.",
    "model_note": "This model contains no hormone variables: insulin and glucagon appear only as textual background for the fasting reference state and enter no rate equation. Enzyme expression is constant (each Vmax is fixed); transcriptional regulation, enzyme degradation, and the time course of covalent modification are not modeled. The single master input, blood glucose (3.0–12.0 mM, default 5.0 mM), changes flux through two metabolite-level signals, GLUT2/GK and F-2,6-BP. This model is therefore a rough quantitative model for teaching (reference-state normalization plus near-equilibrium assumptions) that guarantees only plausible directions and orders of magnitude; it is not intended for clinical prediction or drug dose estimation."
  },
  "metabolites": {
    "GLU": {
      "name": "Glucose",
      "abbr": "Glc",
      "formula": "C6H12O6",
      "charge_pH74": "0 (neutral at pH 7.4)",
      "structure": "Aldohexose: in open chain a 6-carbon aldose (aldehyde at C1, primary alcohol at C6); in aqueous solution almost all of it is the six-membered pyranose ring, with a hemiacetal hydroxyl at C1 and both α and β anomers, which can reopen to expose the aldehyde; no phosphate group, no charge.",
      "function": "Fuel substrate and export product of the hepatocyte. It crosses the plasma membrane in either direction down its concentration gradient through GLUT2, and on entering the cytosol is phosphorylated to G6P by glucokinase (GK), which commits it to glycolysis. In the fasting state G6P is hydrolyzed by G6Pase to free glucose, which leaves through GLUT2 to the blood and maintains blood glucose. Glucose is also the starting point for glycogen synthesis and for the pentose phosphate pathway (PPP), but in this model those two are only boundary labels.",
      "location": "Blood/extracellular fluid + cytosol (the two sides of GLUT2, modeled as two instances of the same ID)",
      "pathways": [
        "PW-GLY",
        "PW-GNG"
      ],
      "inLiver": true,
      "notes": "The intrahepatic glucose concentration is almost equal to blood glucose (GLUT2 has a high Kt and exchanges rapidly), so the hepatic phosphorylation rate is set directly by blood glucose — the basis for treating blood glucose as the single master input variable. Note that glucose released by glycogen breakdown bypasses GK: glycogen→G1P→G6P, then G6Pase hydrolyzes G6P to free glucose. When blood glucose rises the liver takes up glucose net; in the fasting state it releases glucose net (the default state of this model, NET ≈ +0.50 µmol·min⁻¹·g⁻¹ liver).",
      "refs": [
        "Lehninger 6e Ch14 p.548–549 (hexokinase/glucokinase catalyze glucose→G6P)",
        "Lehninger 6e Ch11 Table 11–3 p.407 (GLUT2: liver/pancreatic islets/small intestine, Kt ≈ 17 mM)",
        "Lehninger 6e Ch15 p.603–604 (hepatic glucokinase is regulated directly by blood glucose)",
        "lecture slides Ch14 §2, Ch20 §5 (G6Pase generates free glucose)"
      ]
    },
    "G6P": {
      "name": "Glucose 6-phosphate",
      "abbr": "G6P",
      "formula": "C6H13O9P",
      "charge_pH74": "-2 (two negative charges at pH 7.4)",
      "structure": "The C6 hydroxyl of glucose is esterified with phosphate (a low-energy phosphate ester, pKa₂ about 6.1–6.5, so 2 negative charges at physiological pH); C1 still carries the hemiacetal hydroxyl and can open to an aldehyde, which is why PGI can isomerize it to the ketose F6P.",
      "function": "The first intermediate of glycolysis and the most important metabolic branch point (hub) in the hepatocyte: (1) isomerized by PGI to F6P to continue glycolysis; (2) hydrolyzed by G6Pase to glucose, which is exported to the blood; (3) into the PPP to generate NADPH and ribose 5-phosphate; (4) via G1P into glycogen synthesis. The G6P concentration is itself a regulatory signal for GKRP, PFK-1 and glycogen phosphorylase, so it is both a consumed substrate and a readout of the carbohydrate status of the cell.",
      "location": "Cytosol (the G6Pase reaction first requires transport into the ER lumen via the T1 transporter)",
      "pathways": [
        "PW-GLY",
        "PW-GNG"
      ],
      "inLiver": true,
      "notes": "The phosphate group is negatively charged and G6P cannot diffuse freely across membranes, so the cell can lock glucose inside without spending energy — an important physiological rationale for phosphorylated intermediates. Hepatic G6P is about 0.1–0.3 mM. Key difference: hepatic GK is not inhibited by G6P, whereas muscle HK I–III are strongly inhibited by G6P — the former takes up glucose according to blood glucose, the latter according to its own energy needs, and this is the molecular basis of the division of labor between liver and muscle.",
      "refs": [
        "Lehninger 6e Ch14 p.548 (product of step 1), Table 15–1 p.593 (K′eq of PGI ≈ 0.4)",
        "Lehninger 6e Ch15 p.603–604 (HK IV is not inhibited by G6P; HK I–III are)",
        "lecture slides Ch14 §2–§8 (phosphorylated intermediates, differences between hexokinase isozymes)"
      ]
    },
    "F6P": {
      "name": "Fructose 6-phosphate",
      "abbr": "F6P",
      "formula": "C6H13O9P",
      "charge_pH74": "-2 (two negative charges at pH 7.4)",
      "structure": "Ketohexose: in open chain C2 is a carbonyl (keto) group and C6 is a phosphate ester; after cyclization it is the five-membered furanose hemiketal (hemiketal hydroxyl at C2, which can reopen); at physiological pH the phosphate carries 2 negative charges.",
      "function": "Substrate of PFK-1 (step 3) and product of FBPase-1 in the gluconeogenic direction; it sits at the junction between PGI and FBPase-1. In liver, F6P is also interconverted with F-2,6-BP by the bifunctional PFK-2/FBPase-2 (phosphorylation at C2), making it the regulatory hub of the glycolysis/gluconeogenesis switch; F6P is in addition the binding ligand of GKRP, which retains glucokinase in the nucleus.",
      "location": "Cytosol",
      "pathways": [
        "PW-GLY",
        "PW-GNG"
      ],
      "inLiver": true,
      "notes": "The PGI reaction is near equilibrium (ΔG°′ = +1.7 kJ/mol, K′eq ≈ 0.4); at equilibrium [F6P]/[G6P] favors the G6P side, but continuous consumption of F6P by PFK-1 keeps the flux moving forward. The apparent affinity of PFK-1 for F6P is strongly affected by F-2,6-BP: K0.5 ≈ 2 mM without F-2,6-BP, falling to 0.08 mM on adding 0.13 µM F-2,6-BP (Lehninger 6e Fig. 15–18a). This is the quantitative basis for the statement that F-2,6-BP is the most potent PFK-1 activator.",
      "refs": [
        "Lehninger 6e Ch14 p.549–550 (PGI step), Table 14–2 p.570 (+1.7 kJ/mol)",
        "Lehninger 6e Ch15 Fig. 15–18 p.604–605 (F-2,6-BP changes the K0.5 for F6P)",
        "lecture slides Ch14 §3, Ch20 §9 (synthesis and degradation of F-2,6-BP)"
      ]
    },
    "F16BP": {
      "name": "Fructose 1,6-bisphosphate",
      "abbr": "F1,6BP",
      "formula": "C6H14O12P2",
      "charge_pH74": "-4 (four negative charges at pH 7.4)",
      "structure": "Bisphosphate ester of a ketohexose: phosphate groups at both C1 and C6 (both low-energy phosphate esters, not acyl phosphates), C2 is a carbonyl; at physiological pH it carries 4 negative charges, making it one of the most highly charged intermediates of glycolysis.",
      "function": "Product of PFK-1 and substrate of aldolase B (step 4, cleavage at C3–C4 to give DHAP and G3P); in the gluconeogenic direction it is hydrolyzed back to F6P by FBPase-1, the second bypass step. It is also a feed-forward allosteric activator of pyruvate kinase L (PK-L): once PFK-1 fires, F1,6BP immediately tells downstream PK to speed up, preventing accumulation of intermediates.",
      "location": "Cytosol",
      "pathways": [
        "PW-GLY",
        "PW-GNG"
      ],
      "inLiver": true,
      "notes": "The PFK-1 step (F6P + ATP → F1,6BP + ADP) consumes 1 ATP and is the commitment step of glycolysis: once F1,6BP has been made the carbon skeleton can only go through glycolysis (unless FBPase-1 hydrolyzes it back, which would waste an ATP — exactly the futile cycle that must be avoided). Hepatic F1,6BP is very low (order of 2–10 µM), so the aldolase step is close to equilibrium in the cell (apparent ΔG ≈ −6~0 kJ/mol).",
      "refs": [
        "Lehninger 6e Ch14 p.550–551 (steps 3 and 4), Table 14–2 p.570 (PFK-1 −14.2; aldolase +23.8)",
        "Lehninger 6e Ch15 Fig. 15–21 p.607 (F1,6BP activates PK feed-forward)",
        "lecture slides Ch14 §3–§4, Ch20 §4 (FBPase-1 bypasses step 3)"
      ]
    },
    "DHAP": {
      "name": "Dihydroxyacetone phosphate",
      "abbr": "DHAP",
      "formula": "C3H7O6P",
      "charge_pH74": "-2 (two negative charges at pH 7.4)",
      "structure": "Triose phosphate (ketose type): phosphate ester at C1, carbonyl at C2, hydroxymethyl at C3; no chiral center (the difference from G3P is simply the position of the functional groups at C1/C2); at physiological pH the phosphate carries 2 negative charges.",
      "function": "One of the two trioses released when aldolase B cleaves F1,6BP. It is not itself a substrate for the next step of glycolysis and must be isomerized to G3P by triose phosphate isomerase (TIM) before it can continue to oxidative energy production; in the gluconeogenic direction G3P and DHAP condense to F1,6BP. DHAP is also the interface with glycerol metabolism and phospholipid synthesis: glycerol→glycerol kinase→DHAP can then enter gluconeogenesis (liver), or enter glycolysis via G3P.",
      "location": "Cytosol",
      "pathways": [
        "PW-GLY",
        "PW-GNG"
      ],
      "inLiver": true,
      "notes": "The TIM reaction has ΔG°′ = +7.5 kJ/mol and K′eq ≈ 0.05, so equilibrium clearly favors DHAP, but because G3P is continuously consumed by GAPDH (low [G3P]) the actual flux still runs from DHAP to G3P. Thus after one molecule of hexose is cleaved, both trioses end up as G3P entering the payoff phase, and this is the key to the doubling of glycolytic output. The same chemistry is the basis for glycerol being glucogenic: DHAP is the only intermediate that can feed the glycerol carbon skeleton into the gluconeogenic main chain.",
      "refs": [
        "Lehninger 6e Ch14 p.550–551 (aldolase and TIM), Table 14–2 p.570 (TIM +7.5)",
        "lecture slides Ch14 §4–§5 (cleavage step and triose isomerization)"
      ]
    },
    "G3P": {
      "name": "Glyceraldehyde 3-phosphate",
      "abbr": "G3P",
      "formula": "C3H7O6P",
      "charge_pH74": "-2 (two negative charges at pH 7.4)",
      "structure": "Triose phosphate (aldose type, D configuration): aldehyde at C1, hydroxyl at C2 (chiral center), phosphate ester at C3; at physiological pH the phosphate carries 2 negative charges, and the C1 aldehyde is the site of GAPDH oxidation and of acyl-phosphate formation.",
      "function": "Entry to the payoff phase: the only triose that can enter the oxidative energy-yielding steps directly. GAPDH oxidizes and phosphorylates it to 1,3-bisphosphoglycerate (1,3-BPG), conserving the free energy released by aldehyde oxidation in an acyl-phosphate bond. In the gluconeogenic direction GAPDH catalyzes the reverse reaction (1,3-BPG→G3P) and consumes 1 NADH; in the plant Calvin cycle G3P is also the first three-carbon product after CO₂ fixation and can be exported to the cytosol for sucrose synthesis.",
      "location": "Cytosol",
      "pathways": [
        "PW-GLY",
        "PW-GNG"
      ],
      "inLiver": true,
      "notes": "G3P and DHAP are rapidly interconverted by TIM, so the aldolase plus isomerization steps can be regarded in the model as a single triose pool. The G3P concentration is very low (µM range), which keeps the GAPDH step close to equilibrium in the cell (ΔG°′ = +6.3 kJ/mol, actual ΔG ≈ −2~+2). Note that G3P is not the same substance as glyceraldehyde: the latter lacks the C3 phosphate and cannot enter glycolysis.",
      "refs": [
        "Lehninger 6e Ch14 p.551–552 (GAPDH step), Table 14–2 p.570 (GAPDH +6.3)",
        "lecture slides Ch14 §6 (oxidation and phosphorylation reaction), Ch20 §20 (formation of G3P in the Calvin cycle)"
      ]
    },
    "BPG13": {
      "name": "1,3-Bisphosphoglycerate",
      "abbr": "1,3BPG",
      "formula": "C3H8O10P2",
      "charge_pH74": "-4 (four negative charges at pH 7.4)",
      "structure": "The C1 carboxyl group and phosphate form a mixed anhydride (an acyl phosphate, a high-energy bond, hydrolysis ΔG°′ ≈ −49 kJ/mol); C3 carries a separate ordinary phosphate ester (low-energy). The two phosphate groups are chemically quite different: the C1 one is used for transfer to ADP, the C3 one is only a metabolic recognition tag; at physiological pH the molecule carries 4 negative charges.",
      "function": "Product of GAPDH and substrate of phosphoglycerate kinase (PGK). The phosphate of its C1 acyl phosphate is transferred directly to ADP to make ATP — the first substrate-level phosphorylation of glycolysis (step 7); in the gluconeogenic direction PGK runs in reverse and consumes 1 ATP to phosphorylate 3PG to 1,3-BPG. It can also act as a phosphate carrier in the 2,3-BPG metabolism catalyzed by phosphoglycerate mutase.",
      "location": "Cytosol",
      "pathways": [
        "PW-GLY",
        "PW-GNG"
      ],
      "inLiver": true,
      "notes": "1,3-BPG is a high-energy phosphate compound: hydrolysis of its C1 acyl phosphate has ΔG°′ ≈ −49 kJ/mol, more negative than the −30.5 kJ/mol for ATP, enough to phosphorylate ADP to ATP. It is extremely unstable and its intracellular concentration is extremely low (below µM), which makes steps 6+7, taken together as a pair of energy-coupled reactions, sum to ΔG°′ ≈ −12.2 kJ/mol, strongly exergonic overall — this is the energy-coupling chain of oxidation releasing energy, conserved as acyl phosphate, then transferred to ADP.",
      "refs": [
        "Lehninger 6e Ch14 p.552–553 (energy coupling of steps 6 and 7), Table 14–2 p.570 (PGK −18.8)",
        "Lehninger 6e Ch13 p.521 (Table 13–6, hydrolysis of 1,3-BPG releases about 49 kJ/mol)",
        "lecture slides Ch14 §6–§7 (substrate-level phosphorylation)"
      ]
    },
    "PG3": {
      "name": "3-Phosphoglycerate",
      "abbr": "3PG",
      "formula": "C3H7O7P",
      "charge_pH74": "-3 (carboxyl −1 plus phosphate −2 at pH 7.4)",
      "structure": "Free carboxyl at C1 (−1 at physiological pH), hydroxyl at C2, phosphate ester at C3; the phosphate has a low group-transfer potential (hydrolysis ΔG°′ about −17.6 kJ/mol, a low-energy phosphate ester), in sharp contrast to the high-energy enol phosphate of PEP in the next step.",
      "function": "Product of PGK and substrate of phosphoglycerate mutase (PGM); in the gluconeogenic direction PGK uses 3PG + ATP to make 1,3-BPG (consuming 1 high-energy phosphate). It is also the starting point for serine/glycine synthesis (the 3-phosphohydroxypyruvate route), and in plants and bacteria it is the first stable product after CO₂ fixation in the Calvin cycle.",
      "location": "Cytosol",
      "pathways": [
        "PW-GLY",
        "PW-GNG"
      ],
      "inLiver": true,
      "notes": "The phosphate ester of 3PG is low-energy, and in the next step enolase converts it into the high-energy enol phosphate of PEP (hydrolysis rising from about −17.6 to −61.9 kJ/mol); this upgrade in potential is the chemical basis for net ATP production in the final step of glycolysis. The PGM reaction has ΔG°′ = +4.4 kJ/mol, near equilibrium.",
      "refs": [
        "Lehninger 6e Ch14 p.553–554 (PGM, enolase), Table 14–2 p.570 (PGM +4.4)",
        "lecture slides Ch14 §8–§9 (group transfer and dehydration)"
      ]
    },
    "PG2": {
      "name": "2-Phosphoglycerate",
      "abbr": "2PG",
      "formula": "C3H7O7P",
      "charge_pH74": "-3 (carboxyl −1 plus phosphate −2 at pH 7.4)",
      "structure": "The phosphate sits on the C2 hydroxyl (differing from 3PG only in the position of the phosphate), C1 is a carboxyl group; still a low-energy phosphate ester, carrying 3 negative charges at physiological pH (carboxyl −1 plus phosphate −2).",
      "function": "Product of PGM and substrate of enolase (step 9, dehydration to PEP). PGM moves the phosphate from C3 to C2, preparing for the dehydration in the next step that forms the enol phosphate; in the gluconeogenic direction enolase adds water to convert PEP to 2PG. It is one of the 7 shared steps of glycolysis and is used by both pathways.",
      "location": "Cytosol",
      "pathways": [
        "PW-GLY",
        "PW-GNG"
      ],
      "inLiver": true,
      "notes": "PGM is a phospho-intermediate type of mutase: an active-site His is first phosphorylated, and the phosphate is transferred between C3 and C2 via a 2,3-bisphosphoglycerate (2,3-BPG) intermediate — the lecture slides stress that 2,3-BPG is both a cofactor and an intermediate. This step has ΔG°′ = +4.4 kJ/mol, close to equilibrium, and is not a control point.",
      "refs": [
        "Lehninger 6e Ch14 p.553–554 (PGM mechanism, Fig. 14–9)",
        "lecture slides Ch14 §8 (2,3-BPG as both coenzyme and intermediate)"
      ]
    },
    "PEP": {
      "name": "Phosphoenolpyruvate",
      "abbr": "PEP",
      "formula": "C3H5O6P",
      "charge_pH74": "-3 (carboxyl −1 plus phosphate −2 at pH 7.4)",
      "structure": "C1 carboxyl, C2 forms an enol phosphate with the phosphate group (P—O—C=C, a high-energy bond, hydrolysis ΔG°′ ≈ −61.9 kJ/mol), C3 is CH₂; the enol form is unstable and after hydrolysis tautomerizes to the keto form of pyruvate, and this spontaneous tautomerization contributes most of the free energy released.",
      "function": "Phosphate donor for the second substrate-level phosphorylation of glycolysis (the substrate of PK); it is also the product of the PC + PEPCK two-step bypass of step 10 in gluconeogenesis. PEP is furthermore the CO₂ acceptor in C4 plants (PEP carboxylase) and a key node for gluconeogenesis starting from 3-carbon precursors.",
      "location": "Cytosol",
      "pathways": [
        "PW-GLY",
        "PW-GNG"
      ],
      "inLiver": true,
      "notes": "PEP is a high-energy phosphate compound: hydrolysis ΔG°′ ≈ −61.9 kJ/mol, the phosphate donor with the highest transfer potential in glycolysis, so PEP + ADP → pyruvate + ATP has ΔG°′ = −31.4 kJ/mol, and in the cell ΔG ≈ −16.7 kJ/mol, i.e., physiologically irreversible. This irreversibility is precisely why gluconeogenesis must use the two-step PC + PEPCK bypass rather than a simple reversal. PEP is also the substrate of PEP carboxylase fixing HCO3− in C4 plants, a classic example of the multiple identities of PEP.",
      "refs": [
        "Lehninger 6e Ch14 p.554–555 (step 10), Table 14–2 p.570 (PK −31.4)",
        "Lehninger 6e Ch14 p.571–572 (PEPCK generates PEP)",
        "lecture slides Ch14 §10, Ch20 §3 (the two routes from pyruvate to PEP)"
      ]
    },
    "PYR": {
      "name": "Pyruvate",
      "abbr": "Pyr",
      "formula": "C3H4O3",
      "charge_pH74": "-1 (carboxyl −1 at pH 7.4)",
      "structure": "α-Keto acid: carboxyl at C1 (−1 at physiological pH), keto group at C2, methyl at C3; the spontaneous enol→keto tautomerization supplies most of the free energy of PEP hydrolysis and is also the chemical root of the irreversibility of the PK reaction.",
      "function": "The end product of glycolysis (3 carbons) and a junction of several pathways: (1) into the mitochondrion via the mitochondrial pyruvate carrier MPC, then carboxylated to OAA by pyruvate carboxylase PC (gluconeogenesis); (2) oxidized to acetyl-CoA by the pyruvate dehydrogenase complex for the TCA cycle; (3) reduced to lactate by lactate dehydrogenase in the cytosol (regenerating NAD⁺ under hypoxia); (4) transaminated to alanine.",
      "location": "Cytosol + mitochondrion (two instances, same ID)",
      "pathways": [
        "PW-GLY",
        "PW-GNG"
      ],
      "inLiver": true,
      "notes": "The fate of hepatic pyruvate is decided by acetyl-CoA and NADH status: when fatty acid oxidation is active, acetyl-CoA is high, which activates PC and inhibits PDH, directing pyruvate to gluconeogenesis; this is the metabolite-level mechanism by which the liver switches from consuming glucose to producing glucose during fasting/starvation. In the fasting state the liver takes up lactate and alanine, corresponding to about 0.30 µmol·min⁻¹·g⁻¹ of pyruvate entering gluconeogenesis, with only about 0.05 flowing to the TCA cycle.",
      "refs": [
        "Lehninger 6e Ch14 p.554–555 (PK product and keto-enol tautomerization)",
        "Lehninger 6e Ch14 p.570–571 (PC carboxylation and mitochondrial transport), Table 14–3 p.573",
        "lecture slides Ch14 §10, Ch20 §3, §24 (acetyl-CoA coordinates the fate of pyruvate)"
      ]
    },
    "OAA": {
      "name": "Oxaloacetate",
      "abbr": "OAA",
      "formula": "C4H4O5",
      "charge_pH74": "-2 (two carboxylates at pH 7.4)",
      "structure": "4-carbon dicarboxylic α-keto acid: carboxyls at C1 and C4, keto group at C2, CH₂ at C3; it is the TCA cycle primer (condenses with acetyl-CoA to citrate) and the direct substrate of PEPCK in gluconeogenesis; at physiological pH it carries 2 negative charges.",
      "function": "Product of pyruvate carboxylase (PC) and substrate of PEP carboxykinase (PEPCK); the PC step is at the same time an anaplerotic reaction of the TCA cycle, replenishing the pool of TCA intermediates with pyruvate carbon. Gluconeogenesis must first convert pyruvate to OAA (in the mitochondrion) and then to PEP (in the cytosol) in order to bypass the irreversible PK reaction; OAA is also the carbon skeleton source for aspartate/asparagine synthesis.",
      "location": "Mitochondrion + cytosol (two instances, same ID)",
      "pathways": [
        "PW-GNG"
      ],
      "inLiver": true,
      "notes": "The inner mitochondrial membrane has no OAA transporter, so mitochondrial OAA must first be reduced to malate by malate dehydrogenase (MDH) and exported, then reoxidized to OAA in the cytosol (the alternative route is transamination to aspartate); this step also carries NADH reducing equivalents into the cytosol, exactly what the reverse GAPDH reaction needs. The intracellular OAA concentration is extremely low (µM range), which keeps the MDH reaction reversible under physiological conditions (ΔG ≈ 0).",
      "refs": [
        "Lehninger 6e Ch14 p.570–572 (generation of OAA, malate shuttle, PEPCK)",
        "Lehninger 6e Ch14 Fig. 14–20 (the two routes of PEP generation)",
        "lecture slides Ch20 §3 (the two routes from pyruvate to PEP)"
      ]
    }
  },
  "reactions": {
    "R01": {
      "title": "Step 1 | Phosphorylation of glucose (liver hexokinase/glucokinase)",
      "equation": "D-Glucose + ATP → D-Glucose 6-phosphate + ADP (requires Mg²⁺; the actual substrate is MgATP²⁻)",
      "enzyme": "Hexokinase IV (glucokinase, GK)",
      "ec": "2.7.1.2",
      "cofactors": [
        "Mg²⁺",
        "ATP"
      ],
      "dG0_kJ": -16.7,
      "reversible": false,
      "regulation": "One of the control points of glycolysis (the main glucose-sensing point in liver). GK has S0.5 ≈ 8–10 mM for glucose (Hill coefficient about 1.5–1.7), so within the physiological blood glucose range its rate rises monotonically with blood glucose and is never saturated; it is not inhibited by G6P but is inhibited by binding of the liver-specific regulatory protein GKRP (F6P promotes binding, glucose promotes dissociation). Muscle HK I–III have Km about 20–100 µM and are inhibited by G6P.",
      "inhibitors": "Liver: GKRP (regulatory protein, non-hormonal mechanism); long-chain acyl-CoA (reported in the literature); muscle HK I–III: G6P (product inhibition), 2-deoxyglucose (2-DG, a competitive substrate analog)",
      "location": "Cytosol",
      "pathway": "PW-GLY",
      "note": "Consumes 1 ATP and locks glucose into the negatively charged G6P; this is the investment step of glycolysis. The step has ΔG°′ = −16.7 kJ/mol and is physiologically irreversible, so gluconeogenesis must bypass it with G6Pase (see R11). The rate of this step reflects blood glucose directly: this is the entry point at which the model uses blood glucose as its single master input (together with GLUT2 it forms the hepatic glucose-sensing device).",
      "refs": [
        "Lehninger 6e Ch14 p.548–549 (step 1), Table 14–2 p.570 (−16.7 kJ/mol)",
        "Lehninger 6e Ch15 p.603–604, Fig. 15–14, 15–15 (GK half-saturation about 10 mM, GKRP nucleocytoplasmic shuttling)",
        "lecture slides Ch14 §2 (Step 1, irreversible, exergonic)"
      ]
    },
    "R02": {
      "title": "Step 2 | Isomerization of glucose 6-phosphate (aldose→ketose)",
      "equation": "D-Glucose 6-phosphate ⇌ D-Fructose 6-phosphate",
      "enzyme": "Phosphoglucose isomerase (PGI, phosphohexose isomerase)",
      "ec": "5.3.1.9",
      "cofactors": [
        "Mg²⁺ (noted in some textbooks; the active-site Glu/His residues act as acid-base catalysts)"
      ],
      "dG0_kJ": 1.7,
      "reversible": true,
      "regulation": "Not an allosterically regulated step. The reaction is near equilibrium in the cell (ΔG ≈ 0) and the net flux is set passively by the substrate-product concentration difference — PFK-1 continuously pulls F6P away, which keeps it running forward; conversely in gluconeogenesis G6Pase draws off G6P and pulls it toward F6P→G6P. The enzyme has no regulatory site of its own and is therefore not a drug target.",
      "inhibitors": "No physiological inhibitor; 6-phosphogluconolactone and similar compounds are experimental/indirect inhibitors with no physiological significance",
      "location": "Cytosol",
      "pathway": "PW-GLY+PW-GNG",
      "note": "Rearranges the C1 aldehyde into the C2 keto group, preparing for phosphorylation by PFK-1 in the next step and for the subsequent C3–C4 cleavage; the mechanism proceeds through a cis-enediol intermediate. K′eq ≈ 0.4, with equilibrium favoring the G6P side, which is one reason the gluconeogenic direction (F6P→G6P) proceeds easily. It is a shared step: gluconeogenesis uses the same enzyme in reverse, so it is not a switch point between the two pathways.",
      "refs": [
        "Lehninger 6e Ch14 p.549–550 (step 2 and mechanism Fig. 14–5)",
        "Lehninger 6e Ch15 Table 15–1 p.593 (PGI: K′eq ≈ 4×10⁻¹, near equilibrium)",
        "lecture slides Ch14 §2 (Step 2, reversible)"
      ]
    },
    "R03": {
      "title": "Step 3 | Phosphorylation of fructose 6-phosphate (commitment step)",
      "equation": "D-Fructose 6-phosphate + ATP → D-Fructose 1,6-bisphosphate + ADP (requires Mg²⁺)",
      "enzyme": "Phosphofructokinase-1 (PFK-1)",
      "ec": "2.7.1.11",
      "cofactors": [
        "Mg²⁺",
        "ATP"
      ],
      "dG0_kJ": -14.2,
      "reversible": false,
      "regulation": "The most important control point of glycolysis (the commitment step). Allosteric activation: AMP, ADP, F-2,6-BP (most potent in liver), ribose 5-phosphate (indirect); allosteric inhibition: ATP (binds the allosteric site and lowers the affinity for F6P), citrate (enhances ATP inhibition), long-chain acyl-CoA, acidic pH. Quantitatively, F-2,6-BP lowers the K0.5 for F6P from about 2 mM to 0.08 mM. The step therefore reads three signals at once — energy status (ATP/AMP), sufficiency of oxidative fuel (citrate/acyl-CoA), and the blood glucose-hormone axis (F-2,6-BP).",
      "inhibitors": "ATP (allosteric site), citrate, long-chain acyl-CoA; acidic pH; 3-phosphoglycerate (3-PO, experimental inhibitor)",
      "location": "Cytosol",
      "pathway": "PW-GLY",
      "note": "Consumes the second ATP; once F1,6BP has been formed the carbon skeleton can only go through glycolysis (unless FBPase-1 hydrolyzes it back), hence the name commitment step. ΔG°′ = −14.2 kJ/mol and in vivo ΔG ≈ −22 kJ/mol, strongly exergonic and physiologically irreversible, so gluconeogenesis must bypass it by hydrolysis with FBPase-1 (see R12). The opposite effects of F-2,6-BP on PFK-1 (activation) and FBPase-1 (inhibition) are the core of the reciprocal switching between the two pathways.",
      "refs": [
        "Lehninger 6e Ch14 p.550 (step 3), Table 14–2 p.570 (−14.2 kJ/mol)",
        "Lehninger 6e Ch15 Fig. 15–16, 15–18 p.604–605 (effects of ATP/AMP/citrate/F-2,6-BP)",
        "lecture slides Ch14 §3, §8 (commitment step and PFK-1 regulation)"
      ]
    },
    "R04": {
      "title": "Step 4 | Cleavage of fructose 1,6-bisphosphate",
      "equation": "D-Fructose 1,6-bisphosphate ⇌ Dihydroxyacetone phosphate + D-Glyceraldehyde 3-phosphate",
      "enzyme": "Fructose 1,6-bisphosphate aldolase B (aldolase B)",
      "ec": "4.1.2.13",
      "cofactors": [
        "none (class I aldolase, via a Schiff base/enamine intermediate)"
      ],
      "dG0_kJ": 23.8,
      "reversible": true,
      "regulation": "Not an allosterically regulated step. ΔG°′ = +23.8 kJ/mol looks unfavorable, but intracellular [F1,6BP] is extremely low (µM range) and both trioses are rapidly pulled away by TIM and GAPDH, so the actual ΔG ≈ −6~0 kJ/mol and the reaction is reversible in vivo; in the gluconeogenic direction the same aldolase B condenses G3P and DHAP to F1,6BP. It has no allosteric site and does not constitute a control point.",
      "inhibitors": "No physiological inhibitor; heavy metals and sulfhydryl reagents inhibit it (experimental)",
      "location": "Cytosol",
      "pathway": "PW-GLY+PW-GNG",
      "note": "Cleavage of the C3–C4 bond splits one hexose into two trioses — the key step (lysis step) by which glycolysis turns 6 carbons into 2×3 carbons. Note that this is cleavage, not hydrolysis, and consumes neither ATP nor water. Human aldolase has three isozymes, A, B and C: liver/kidney/small intestine are dominated by type B (which can also cleave fructose 1-phosphate, making liver the main site of fructose metabolism), whereas muscle is dominated by type A (specific for F1,6BP, supporting rapid energy production); aldolase B deficiency causes hereditary fructose intolerance, with hypoglycemia and liver damage after fructose ingestion.",
      "refs": [
        "Lehninger 6e Ch14 p.550–551 (step 4, aldolase mechanism Fig. 14–6)",
        "Lehninger 6e Ch14 Table 14–2 p.570 (+23.8 kJ/mol; in vivo −6~0)",
        "lecture slides Ch14 §4 (cleavage step, ketose→aldose)"
      ]
    },
    "R05": {
      "title": "Step 5 | Isomerization of the triose phosphates",
      "equation": "Dihydroxyacetone phosphate ⇌ D-Glyceraldehyde 3-phosphate",
      "enzyme": "Triose phosphate isomerase (TIM, triosephosphate isomerase)",
      "ec": "5.3.1.1",
      "cofactors": [
        "none (active-site Glu/His)"
      ],
      "dG0_kJ": 7.5,
      "reversible": true,
      "regulation": "Not an allosterically regulated step. The reaction is near equilibrium (K′eq ≈ 0.05, equilibrium favoring DHAP), but because G3P is continuously consumed by GAPDH the actual flux always runs from DHAP to G3P; in the gluconeogenic direction it is the opposite, from G3P to DHAP so that it can condense with DHAP to F1,6BP. Thus although it has no regulatory site it is the key node determining where the triose pool goes.",
      "inhibitors": "No physiological inhibitor; transition-state analogs (such as dihydroxyacetone sulfate) are experimental inhibitors",
      "location": "Cytosol",
      "pathway": "PW-GLY+PW-GNG",
      "note": "Only G3P can enter the payoff phase; TIM rapidly isomerizes DHAP to G3P so that both trioses released from one hexose enter the energy-yielding stage (hence the coefficients of the following steps are multiplied by 2). TIM is the classic (β/α)₈ barrel enzyme, with kcat about 4×10³ s⁻¹, close to the diffusion-controlled limit, and is a textbook example of catalytic efficiency; in the gluconeogenic direction it likewise converts G3P to DHAP for condensation.",
      "refs": [
        "Lehninger 6e Ch14 p.551 (step 5), Table 14–2 p.570 (+7.5 kJ/mol)",
        "Lehninger 6e Ch15 Table 15–1 p.593 (K′eq ≈ 4×10⁻², near equilibrium)",
        "lecture slides Ch14 §5 (Step 5, reversible, ketose↔aldose)"
      ]
    },
    "R06": {
      "title": "Step 6 | Oxidation and phosphorylation of glyceraldehyde 3-phosphate",
      "equation": "D-Glyceraldehyde 3-phosphate + NAD⁺ + Pi ⇌ 1,3-Bisphosphoglycerate + NADH + H⁺",
      "enzyme": "Glyceraldehyde 3-phosphate dehydrogenase (GAPDH)",
      "ec": "1.2.1.12",
      "cofactors": [
        "NAD⁺ (coenzyme)",
        "Pi",
        "active-site Cys"
      ],
      "dG0_kJ": 6.3,
      "reversible": true,
      "regulation": "Flux is determined by the NAD⁺/NADH ratio and the G3P concentration; NADH must be continuously reoxidized (cytosolic NADH enters the mitochondrion via the malate-aspartate shuttle, or is converted to lactate), otherwise glycolysis stops when NAD⁺ is exhausted. Oxidative stress can modify the active-site Cys and inhibit the enzyme.",
      "inhibitors": "Sulfhydryl reagents such as iodoacetate, N-ethylmaleimide and Hg²⁺ (covalent binding to the active-site Cys); NADH (product inhibition)",
      "location": "Cytosol",
      "pathway": "PW-GLY+PW-GNG",
      "note": "The only redox step of glycolysis (aldehyde→carboxylic acid); the free energy released is conserved in the C1 acyl-phosphate bond of 1,3-BPG — this is energy coupling: the oxidation step alone and the subsequent phosphate-transfer step are coupled through the common intermediate 1,3-BPG, and together they sum to ΔG°′ ≈ −12.2 kJ/mol. The step's ΔG°′ = +6.3 kJ/mol appears unfavorable, but low intracellular [1,3-BPG] and a low [NADH]/[NAD⁺] ratio make the actual ΔG ≈ 0. The gluconeogenic direction consumes 2 NADH.",
      "refs": [
        "Lehninger 6e Ch14 p.551–553 (step 6 and mechanism Fig. 14–8)",
        "Lehninger 6e Ch14 Table 14–2 p.570 (+6.3 kJ/mol)",
        "lecture slides Ch14 §6 (oxidation and phosphorylation reaction, acyl phosphate)"
      ]
    },
    "R07": {
      "title": "Step 7 | First substrate-level phosphorylation",
      "equation": "1,3-Bisphosphoglycerate + ADP ⇌ 3-Phosphoglycerate + ATP (requires Mg²⁺)",
      "enzyme": "Phosphoglycerate kinase (PGK)",
      "ec": "2.7.2.3",
      "cofactors": [
        "Mg²⁺",
        "ADP"
      ],
      "dG0_kJ": -18.8,
      "reversible": true,
      "regulation": "Not a major control point (near equilibrium, K′eq ≈ 2×10³, but intracellular ΔG ≈ 0). It has no allosteric regulatory site, and flux is set passively by the supply of 1,3-BPG and the ADP concentration, so this side of glycolysis does not become a bottleneck; in the gluconeogenic direction the enzyme consumes 1 ATP, and its rate is limited indirectly by mitochondrial oxidative energy supply (ATP availability). Note that its ΔG°′ is very negative while the in vivo ΔG is near zero, which shows that a negative ΔG°′ does not equal irreversibility: judging a control point requires comparing the in vivo ΔG with Q/K′eq.",
      "inhibitors": "No classic physiological inhibitor; sulfhydryl reagents inhibit it (experimental)",
      "location": "Cytosol",
      "pathway": "PW-GLY+PW-GNG",
      "note": "First substrate-level phosphorylation: the acyl-phosphate group of 1,3-BPG is transferred directly to ADP to make ATP, without oxygen and without ATP synthase. Note that the enzyme name comes from the reverse reaction (3PG + ATP → 1,3-BPG in gluconeogenesis), so a kinase actually produces ATP in the glycolytic direction. Note also that this reaction occurs twice per molecule of glucose, giving 2 ATP in total. In the gluconeogenic direction it consumes 1 ATP per 3-carbon precursor, which accounts for 2 of the 6 high-energy phosphates of gluconeogenesis.",
      "refs": [
        "Lehninger 6e Ch14 p.552–553 (step 7, origin of the name)",
        "Lehninger 6e Ch14 Table 14–2 p.570 (−18.8 kJ/mol)",
        "lecture slides Ch14 §7 (substrate-level phosphorylation produces ATP)"
      ]
    },
    "R08": {
      "title": "Step 8 | Moving the phosphate from C3 to C2 (mutase)",
      "equation": "3-Phosphoglycerate ⇌ 2-Phosphoglycerate",
      "enzyme": "Phosphoglycerate mutase (PGM)",
      "ec": "5.4.2.1",
      "cofactors": [
        "Mg²⁺",
        "2,3-bisphosphoglycerate (both a cofactor and an intermediate)"
      ],
      "dG0_kJ": 4.4,
      "reversible": true,
      "regulation": "Not a major control point (near equilibrium, K′eq ≈ 0.1). PGM has no allosteric site and flux is set passively by the upstream supply of 3PG. One notable indirect dependence: the cofactor 2,3-BPG of this enzyme is set in red cells by PFK-1/PK flux, so in glycolytic defects (such as PK deficiency) 2,3-BPG falls, which affects the actual rate of this near-equilibrium step as a consequence — not through regulation of enzyme activity.",
      "inhibitors": "No physiological inhibitor",
      "location": "Cytosol",
      "pathway": "PW-GLY+PW-GNG",
      "note": "A group-shift reaction: the active-site His first donates its own phosphate to the C2 hydroxyl (forming a 2,3-BPG intermediate), then accepts the C3 phosphate onto itself, with the net effect of moving the phosphate from C3 to C2. Because 2,3-BPG participates in the catalytic cycle it is both a coenzyme and an intermediate (the lecture slides stress this point). Moving the phosphate is the necessary preparation for the dehydration in the next step that generates the high-energy enol phosphate.",
      "refs": [
        "Lehninger 6e Ch14 p.553–554 (PGM mechanism, Fig. 14–9)",
        "Lehninger 6e Ch14 Table 14–2 p.570 (+4.4 kJ/mol)",
        "lecture slides Ch14 §8 (the concept of a mutase, the dual identity of 2,3-BPG)"
      ]
    },
    "R09": {
      "title": "Step 9 | Dehydration to phosphoenolpyruvate",
      "equation": "2-Phosphoglycerate ⇌ Phosphoenolpyruvate + H₂O",
      "enzyme": "Enolase (2-phosphoglycerate dehydratase)",
      "ec": "4.2.1.11",
      "cofactors": [
        "Mg²⁺ (essential; stabilizes the enol intermediate)"
      ],
      "dG0_kJ": 7.5,
      "reversible": true,
      "regulation": "Not an allosterically regulated step; near equilibrium (K′eq ≈ 3) and not a control point. Flux is set passively by the upstream supply of 2PG, and the enzyme itself has no allosteric site. The only regulation comes from Mg²⁺ availability and F⁻ inhibition: sodium fluoride blood-collection tubes used clinically inhibit this enzyme to block glycolysis in blood samples ex vivo, making blood glucose measurements stable and reliable.",
      "inhibitors": "Fluoride ion F⁻ (forms a fluorophosphate complex with Mg²⁺ and Pi, thereby inhibiting the enzyme) — sodium fluoride is used when drawing blood for glucose measurement to inhibit glycolysis and prevent continued consumption of glucose",
      "location": "Cytosol",
      "pathway": "PW-GLY+PW-GNG",
      "note": "Dehydration upgrades the low-transfer-potential phosphate ester (2PG hydrolysis ΔG°′ ≈ −17.6 kJ/mol) to the high-transfer-potential enol phosphate (PEP hydrolysis ΔG°′ ≈ −61.9 kJ/mol), providing the driving force for exchanging ADP for ATP in the next step. Although ΔG°′ = +7.5 kJ/mol, the intracellular 2PG concentration is relatively high and PEP is rapidly consumed by PK, so the actual ΔG is about 0~+3 kJ/mol and the reaction is still reversible. In the gluconeogenic direction the same enolase adds water to generate 2PG.",
      "refs": [
        "Lehninger 6e Ch14 p.554 (step 9, enolase mechanism)",
        "Lehninger 6e Ch14 Table 14–2 p.570 (+7.5 kJ/mol)",
        "lecture slides Ch14 §9 (dehydration step, reversible)"
      ]
    },
    "R10": {
      "title": "Step 10 | Second substrate-level phosphorylation (liver pyruvate kinase)",
      "equation": "Phosphoenolpyruvate + ADP → Pyruvate + ATP (requires Mg²⁺/Mn²⁺ and K⁺)",
      "enzyme": "Pyruvate kinase L (PK-L)",
      "ec": "2.7.1.40",
      "cofactors": [
        "Mg²⁺ or Mn²⁺",
        "K⁺",
        "ADP"
      ],
      "dG0_kJ": -31.4,
      "reversible": false,
      "regulation": "One of the control points of glycolysis. Allosteric activation: F1,6BP (feed-forward activation, so that once glycolysis starts it runs at full speed); allosteric inhibition: ATP, acetyl-CoA, long-chain fatty acids, alanine (important in liver). The liver L form is also covalently modified: glucagon→cAMP→PKA phosphorylates PK-L and inactivates it (hormones are only textual background here, this model does not simulate them).",
      "inhibitors": "ATP, acetyl-CoA, long-chain fatty acids, alanine; PKA-mediated phosphorylation (specific to the liver L form); the muscle M form is not regulated by phosphorylation",
      "location": "Cytosol",
      "pathway": "PW-GLY",
      "note": "The second (and last) substrate-level phosphorylation of glycolysis; it occurs twice per glucose, giving 2 ATP in total. ΔG°′ = −31.4 kJ/mol and in vivo ΔG ≈ −16.7 kJ/mol, physiologically irreversible — so gluconeogenesis cannot make PEP by simple reversal and must use the two-step bypass of pyruvate carboxylase (PC) plus PEP carboxykinase (PEPCK) (see R13, R14). When PK-L is inactivated, PEP and upstream intermediates accumulate and can flow backward toward gluconeogenesis, which is also one of the valves for switching between the two hepatic pathways.",
      "refs": [
        "Lehninger 6e Ch14 p.554–555 (step 10), Table 14–2 p.570 (−31.4 kJ/mol)",
        "Lehninger 6e Ch15 p.607 (allosteric and phosphorylation regulation of PK, Fig. 15–21)",
        "lecture slides Ch14 §10 and §8 (irreversible, exergonic, second substrate-level phosphorylation)"
      ]
    },
    "R11": {
      "title": "B1 bypass | Hydrolysis of glucose 6-phosphate to glucose (corresponds to step 1 of glycolysis)",
      "equation": "D-Glucose 6-phosphate + H₂O → D-Glucose + Pi",
      "enzyme": "Glucose 6-phosphatase (G6Pase)",
      "ec": "3.1.3.9",
      "cofactors": [
        "Mg²⁺ (activator)",
        "H₂O"
      ],
      "dG0_kJ": -13.8,
      "reversible": false,
      "regulation": "Directly inhibited by glucose (product inhibition, one of the mechanisms of hepatic glucose sensing); the substrate must first be delivered to the luminal face by the ER G6P transporter (T1). Expression is regulated at the transcriptional level by insulin/glucagon (textual background; the model does not simulate this and the enzyme amount is constant).",
      "inhibitors": "Glucose (physiological inhibition); G6Pase inhibitors such as S4048 (drugs; no values are given in this table)",
      "location": "ER membrane, luminal face (catalytic site facing the ER lumen)",
      "pathway": "PW-GNG",
      "note": "Bypasses step 1 of glycolysis (the GK reaction). Why a bypass is mandatory: the GK reaction has ΔG°′ = −16.7 kJ/mol, and reversing it would mean transferring the phosphate from G6P to ADP to make ATP, which is thermodynamically impossible (reverse ΔG°′ = +16.7); the cell therefore uses a simple ADP-independent hydrolysis with ΔG°′ = −13.8 kJ/mol, irreversible in one step. Net high-energy phosphate cost: 0 (only hydrolysis; no ATP is produced or consumed). The enzyme is present only in liver, kidney and small intestine; muscle and brain lack it, which is why only the liver can convert G6P into blood glucose for export.",
      "refs": [
        "Lehninger 6e Ch14 p.573 (third bypass step, ΔG°′ = −13.8 kJ/mol)",
        "Lehninger 6e Ch15 Fig. 15–10 (luminal ER localization, T1/T2/T3 transporters, GLUT2 export)",
        "lecture slides Ch20 §5 (G6Pase is located on the ER luminal face; present in liver/kidney, absent in muscle/brain; ΔG°′ = −13.8 kJ/mol)"
      ]
    },
    "R12": {
      "title": "B3 bypass | Hydrolysis of fructose 1,6-bisphosphate to fructose 6-phosphate (corresponds to step 3 of glycolysis)",
      "equation": "D-Fructose 1,6-bisphosphate + H₂O → D-Fructose 6-phosphate + Pi",
      "enzyme": "Fructose 1,6-bisphosphatase-1 (FBPase-1)",
      "ec": "3.1.3.11",
      "cofactors": [
        "Mg²⁺ (essential)",
        "H₂O"
      ],
      "dG0_kJ": -16.3,
      "reversible": false,
      "regulation": "Allosterically regulated in the opposite direction to PFK-1: AMP strongly inhibits (gluconeogenesis is shut off when energy is scarce), F-2,6-BP inhibits (1 µM is effective, and 25 µM raises the K0.5 for F1,6BP from about 5 µM to >70 µM and increases sensitivity to AMP), citrate has no direct effect. Expression is transcriptionally regulated by hormones: glucagon/cAMP↑ and insulin↓ raise expression (textual background; the model does not simulate this). The reciprocal on/off behavior of this enzyme and PFK-1 is the textbook mechanism for avoiding futile cycling.",
      "inhibitors": "AMP (allosteric), F-2,6-BP (allosteric); FBPase-1 inhibitors such as CS-917 / MB07803 (drugs; no values are given in this table)",
      "location": "Cytosol",
      "pathway": "PW-GNG",
      "note": "Bypasses step 3 of glycolysis (the PFK-1 reaction). Why a bypass is mandatory: PFK-1 has ΔG°′ = −14.2 kJ/mol and in vivo ΔG ≈ −22 kJ/mol, strongly exergonic and irreversible, and recovering the phosphate of F1,6BP directly into ATP with ADP is energetically impossible; FBPase-1 instead uses hydrolysis, ΔG°′ = −16.3 kJ/mol, equally irreversible. Net high-energy phosphate cost: 0 (hydrolysis, no ATP produced). It forms a pair of reciprocal valves with PFK-1: F-2,6-BP activates PFK-1 and inhibits FBPase-1, AMP activates PFK-1 and inhibits FBPase-1, so one pathway is opened while the other is closed, avoiding futile cycling.",
      "refs": [
        "Lehninger 6e Ch14 p.572–573 (second bypass step, ΔG°′ = −16.3 kJ/mol)",
        "Lehninger 6e Ch15 Fig. 15–17, 15–18 p.604–605 (inhibition by AMP and F-2,6-BP, K0.5 values)",
        "lecture slides Ch20 §4 (FBPase-1, Mg²⁺-dependent; ΔG°′ = −16.3 kJ/mol), §9"
      ]
    },
    "R13": {
      "title": "B10a bypass (first half) | Carboxylation of pyruvate to oxaloacetate (corresponds to step 10 of glycolysis)",
      "equation": "Pyruvate + ATP + HCO₃⁻ → Oxaloacetate + ADP + Pi (biotin-dependent)",
      "enzyme": "Pyruvate carboxylase (PC)",
      "ec": "6.4.1.1",
      "cofactors": [
        "biotin (covalently attached to a biotinyl arm on Lys)",
        "Mg²⁺",
        "ATP",
        "acetyl-CoA (essential allosteric activator)"
      ],
      "dG0_kJ": null,
      "reversible": false,
      "regulation": "The first regulatory enzyme of gluconeogenesis. Acetyl-CoA is an absolutely required positive allosteric effector (active fatty acid oxidation→high acetyl-CoA→activates PC and simultaneously inhibits PDH, directing pyruvate toward gluconeogenesis); without acetyl-CoA the enzyme is almost inactive. Expression is transcriptionally regulated by hormones (textual background; the model does not simulate this and Vmax is constant).",
      "inhibitors": "No classic physiological inhibitor; absence of acetyl-CoA is a functional shut-off; expression is inhibited by insulin (transcriptional level)",
      "location": "Mitochondrial matrix",
      "pathway": "PW-GNG",
      "note": "Textbook values for the ΔG°′ of this step differ between sources (the Lehninger text gives no single-step value, so the numeric field is left empty here; the parameter table of this model sets the combined PC+PEPCK value at about +0.9 kJ/mol, and the single-step value back-calculated from it is used only for model computation, not as a textbook conclusion). What can be stated is the two-step sum: pyruvate + ATP + GTP + HCO₃⁻ → PEP + ADP + GDP + Pi + CO₂, ΔG°′ ≈ +0.9 kJ/mol, while the in vivo ΔG ≈ −25 kJ/mol, so the overall process is irreversible. Mechanism: HCO₃⁻ is first activated by ATP to carboxyphosphate, then the long biotin arm carries CO₂ from site 1 to site 2 and delivers it to pyruvate. Note that this step is also an anaplerotic reaction of the TCA cycle; the OAA produced cannot cross the inner mitochondrial membrane directly and must leave via the malate/aspartate shuttle (T03).",
      "refs": [
        "Lehninger 6e Ch14 p.570–572 (PC reaction, biotin mechanism Fig. 14–19, two-step sum ΔG°′ = +0.9)",
        "Lehninger 6e Ch14 Table 14–3 p.573 (table of the sequential gluconeogenic reactions)",
        "lecture slides Ch20 §3, §6 (the two routes from pyruvate to PEP; 2 high-energy phosphates consumed in total)"
      ]
    },
    "R14": {
      "title": "B10b bypass (second half) | Decarboxylation of oxaloacetate to PEP (corresponds to step 10 of glycolysis)",
      "equation": "Oxaloacetate + GTP → Phosphoenolpyruvate + GDP + CO₂ (requires Mg²⁺)",
      "enzyme": "PEP carboxykinase (PEPCK, cytosolic form)",
      "ec": "4.1.1.32",
      "cofactors": [
        "Mg²⁺/Mn²⁺",
        "GTP"
      ],
      "dG0_kJ": null,
      "reversible": false,
      "regulation": "Regulated mainly at the transcriptional level (glucagon/cAMP↑, glucocorticoids↑, insulin↓ markedly raise PEPCK-C expression; textual background, not simulated in the model); in the cell the reaction itself runs unidirectionally because PEP is rapidly consumed (in vivo ΔG is very negative although the standard ΔG°′ is close to 0). There is no classic allosteric regulator, so this is a rate-limiting step of the enzyme-amount-regulated type. Human liver uses mainly cytosolic PEPCK-C (unlike rodents, which are mainly mitochondrial), which affects the discussion of whether the malate shuttle is obligatory.",
      "inhibitors": "3-mercaptopicolinic acid (3-MPA, a drug inhibitor; no values are given in this table)",
      "location": "Cytosol (cytosolic PEPCK-C, EC 4.1.1.32; the mitochondrial form is EC 4.1.1.49)",
      "pathway": "PW-GNG",
      "note": "Bypasses step 10 of glycolysis (the PK reaction). Why a bypass is mandatory: PK has ΔG°′ = −31.4 kJ/mol and in vivo ΔG ≈ −16.7 kJ/mol, the most strongly driven irreversible step of glycolysis, and cannot be reversed directly; the cell instead uses a carboxylation-decarboxylation cycle: first spend 1 ATP to carboxylate pyruvate to OAA (R13), then use GTP to drive decarboxylation to PEP (R14), so that the single irreversible step becomes two new irreversible steps. Net high-energy phosphate cost: 2 per pyruvate (1 ATP + 1 GTP), so 2 pyruvate → 1 glucose consumes 4 ATP + 2 GTP = 6 high-energy phosphates in total, plus 2 NADH.",
      "refs": [
        "Lehninger 6e Ch14 p.571–572 (PEPCK, GTP dependence, carboxylation-decarboxylation activation of pyruvate)",
        "Lehninger 6e Ch14 p.573 (Table 14–3 and the overall equation: 2 pyruvate + 4ATP + 2GTP + 2NADH → glucose)",
        "lecture slides Ch20 §3, §6 (the two routes; 2 high-energy phosphates per pyruvate)"
      ]
    },
    "T01": {
      "title": "Transport | Glucose enters and leaves the hepatocyte via GLUT2",
      "equation": "D-Glucose (blood/extracellular) ⇌ D-Glucose (cytosol)",
      "enzyme": "Glucose transporter 2 (GLUT2, SLC2A2)",
      "ec": "none (facilitated diffusion, not coupled to ATP)",
      "cofactors": [
        "none"
      ],
      "dG0_kJ": 0,
      "reversible": true,
      "regulation": "Bidirectional facilitated diffusion down the concentration gradient, insulin-independent; the transport rate is approximately proportional to blood glucose (Kt ≈ 17 mM, far above physiological blood glucose, so it is essentially never saturated). It is the input end of the hepatic glucose-sensing device: it lets the intracellular glucose concentration follow blood glucose, and the high S0.5 of GK then converts that into a phosphorylation rate. This contrasts sharply with GLUT4 in muscle and adipose tissue (insulin-dependent vesicle translocation) — hepatic glucose uptake is concentration-driven rather than hormone-driven, which is also the premise that allows the model to use blood glucose as its single master input.",
      "inhibitors": "Phloretin, cytochalasin B (experimental inhibitors)",
      "location": "Plasma membrane (sinusoidal/basal surface of the hepatocyte)",
      "pathway": "Transport",
      "note": "Kt (≈ Km) is about 17 mM (Lehninger 6e Table 11–3; some exercises and papers give 40 mM), far above physiological blood glucose, so the glucose uptake rate of the hepatocyte is almost proportional to blood glucose and never saturates — together with the high S0.5 of GK this is the molecular basis for the liver being a glucose-sensing organ: when blood glucose is high the liver takes up glucose, when it is low the liver releases glucose (GLUT2 works in both directions).",
      "refs": [
        "Lehninger 6e Ch11 Table 11–3 p.407 (GLUT2: liver/pancreatic islets/small intestine, Kt ≈ 17 mM)",
        "Lehninger 6e Ch14 p.548 and Ch15 p.603 (the blood glucose-sensing system formed by GLUT2 and GK)",
        "lecture slides Ch14 §8 (the different roles of liver and muscle in carbohydrate metabolism)"
      ]
    },
    "T02": {
      "title": "Transport | Pyruvate enters and leaves the mitochondrion via the mitochondrial pyruvate carrier",
      "equation": "Pyruvate (cytosol) ⇌ Pyruvate (mitochondrial matrix)",
      "enzyme": "Mitochondrial pyruvate carrier (MPC, MPC1/MPC2 heterodimer)",
      "ec": "none (facilitated transporter)",
      "cofactors": [
        "none"
      ],
      "dG0_kJ": 0,
      "reversible": true,
      "regulation": "Not an allosterically regulated step. Direction is set by the pyruvate concentration difference across the membrane and by the rate of pyruvate consumption inside the mitochondrion: mitochondrial pyruvate is continuously removed by carboxylation via PC or oxidation via PDH, so the net flux is always inward. It is not a classic hormonal/allosteric control point, but the partitioning of mitochondrial pyruvate (carboxylation vs oxidative decarboxylation) is determined by acetyl-CoA and the NADH/NAD⁺ ratio, so the net flux through MPC changes with the fuel state of the liver.",
      "inhibitors": "UK-5099 (experimental MPC inhibitor)",
      "location": "Inner mitochondrial membrane",
      "pathway": "Transport",
      "note": "In gluconeogenesis pyruvate must first enter the mitochondrion to be carboxylated by PC (PC is in the mitochondrial matrix); pyruvate produced by glycolysis also enters the mitochondrion through it for oxidation. MPC is therefore the first distribution valve for where pyruvate goes: in the fasting state most hepatic pyruvate entering the mitochondrion goes to carboxylation→gluconeogenesis, and only a small amount enters the TCA cycle via PDH.",
      "refs": [
        "Lehninger 6e Ch14 p.570 (pyruvate is transported into the mitochondrion before carboxylation)",
        "lecture slides Ch20 §3 (pyruvate is carboxylated by PC in the matrix)"
      ]
    },
    "T03": {
      "title": "Transport | Oxaloacetate leaves the mitochondrion as malate (malate/aspartate shuttle, simplified)",
      "equation": "OAA (mitochondrion) → Malate (leaves mitochondrion) → OAA (cytosol) (with cytosolic regeneration of NADH reducing equivalents)",
      "enzyme": "Malate dehydrogenase (MDH, mitochondrial and cytosolic isozymes) + malate-α-ketoglutarate transporter",
      "ec": "1.1.1.37",
      "cofactors": [
        "NAD⁺/NADH"
      ],
      "dG0_kJ": 0,
      "reversible": true,
      "regulation": "No allosteric or hormonal regulation; direction is determined entirely by the OAA/malate concentrations on the two sides and by the NAD⁺/NADH ratio (each compartment works in the direction it needs). Of the two shuttles (malate-aspartate and glycerol phosphate), hepatic gluconeogenesis relies mainly on the malate shuttle; it also carries reducing equivalents from the mitochondrion to the cytosol, so its flux rises markedly when lactate/pyruvate are the precursors. It consumes no high-energy phosphate and is a passively distributed transport system.",
      "inhibitors": "No specific physiological inhibitor",
      "location": "Inner mitochondrial membrane (shuttle system)",
      "pathway": "Transport",
      "note": "The inner mitochondrial membrane has no OAA transporter, so mitochondrial OAA must first be reduced to malate by MDH (consuming mitochondrial NADH) and exported, then reoxidized to OAA by cytosolic MDH in the cytosol (generating cytosolic NADH). The design is elegant: it brings mitochondrial reducing equivalents to the cytosol in the form of malate, exactly supplying the 2 cytosolic NADH needed by the reverse GAPDH reaction (when lactate is the precursor they are provided directly by lactate dehydrogenase). No high-energy phosphate is consumed.",
      "refs": [
        "Lehninger 6e Ch14 p.570–572 (no OAA transporter, malate shuttle, sources of cytosolic NADH)",
        "Lehninger 6e Ch14 Fig. 14–20 (shuttle details of the two pyruvate→PEP routes)",
        "lecture slides Ch20 §3 (the OAA→malate→cytosol→OAA route)"
      ]
    }
  },
  "enzymes": {
    "GK": {
      "name": "Glucokinase (hexokinase IV)",
      "ec": "2.7.1.2",
      "subunit": "Monomer, approx. 50 kDa; does not form a catalytic oligomer (unlike the dimers of HK I–III)",
      "cofactor": "Mg²⁺ (the actual substrate is MgATP²⁻); no organic prosthetic group",
      "km": [
        {
          "s": "D-glucose",
          "v": "approx. 8–10 (S0.5; Hill coefficient approx. 1.5–1.7, positively cooperative)",
          "u": "mM",
          "src": "Lehninger 6e Ch15 p.603 and Fig. 15–14 (half-saturation approx. 10 mM)"
        },
        {
          "s": "ATP",
          "v": "approx. 0.5 (literature range 0.2–1)",
          "u": "mM",
          "src": "Literature range; this table found no single authoritative value"
        }
      ],
      "kcat": "No single authoritative value verified (the turnover number of hepatic GK is far below that of muscle HK; it is a low-affinity, high-capacity sensor type of enzyme)",
      "inhibitors": "The liver-specific regulatory protein GKRP (F6P promotes binding, glucose promotes dissociation, sequestering GK in the nucleus); long-chain acyl-CoA (reported in the literature). Note: unlike HK I–III, GK is not inhibited by G6P — this is the key property that makes it a blood glucose sensor.",
      "regulation": "Substrate concentration dependence: over the physiological blood glucose range of 3–12 mM the rate rises almost sigmoidally with glycemia and is never saturated, so the rate of hepatic glucose phosphorylation directly mirrors blood glucose (together with the high Kt of GLUT2 this forms the glucose sensing apparatus). At the protein level it is controlled by nucleocytoplasmic shuttling of GKRP (non-hormonal, metabolite-driven); transcription is regulated by insulin/glucagon (text background; not modeled, Vmax constant).",
      "location": "Cytosol (partly nuclear, bound to GKRP)",
      "celltype": "Hepatocytes (main), pancreatic β cells, some hypothalamic neurons, intestinal L cells; muscle has no GK, only HK I–III",
      "note": "The textbook example of a liver versus muscle isozyme difference: the S0.5 of GK is approx. 8–10 mM (above fasting blood glucose) and it is not inhibited by its product G6P, so it switches on only when glucose overflows at hyperglycemia, converting surplus glucose to G6P for glycogen synthesis; muscle HK I–III have Km values of the order of 0.1 mM and are strongly inhibited by G6P, taking up glucose continuously according to their own energy demand. GK mutations cause MODY2 diabetes; GK activators are an investigational glucose-lowering target.",
      "refs": [
        "Lehninger 6e Ch14 p.548–549 (the four hexokinase isozymes)",
        "Lehninger 6e Ch15 p.603–604, Fig. 15–14, 15–15 (S0.5 approx. 10 mM, not inhibited by G6P, GKRP)",
        "lecture slides Ch14 §8 (hepatic HK affinity is approx. 1/100 of that of muscle; hepatic HK is not inhibited by G6P)"
      ]
    },
    "PGI": {
      "name": "Phosphoglucose isomerase (phosphohexose isomerase)",
      "ec": "5.3.1.9",
      "subunit": "Homodimer (approx. 2×60 kDa; the mammalian enzyme also has cytokine (AMF) activity)",
      "cofactor": "No organic prosthetic group; active-site Glu/His carry out acid–base catalysis via a cis-enediol intermediate",
      "km": [
        {
          "s": "G6P",
          "v": "approx. 0.1–1 (literature range)",
          "u": "mM",
          "src": "Literature range; this table found no single authoritative value"
        }
      ],
      "kcat": "No single authoritative value verified",
      "inhibitors": "No physiological inhibitor; 6-phosphogluconolactone, erythrose 4-phosphate and related compounds inhibit experimentally or indirectly",
      "regulation": "Not an allosterically regulated step. K′eq ≈ 0.4 (equilibrium favors G6P) and the reaction is near equilibrium in the cell (ΔG ≈ 0); flux is set passively by the substrate/product concentration difference — the only reason it keeps going forward is that PFK-1 pulls F6P away, which also explains why glycolytic control does not sit at this high-capacity, near-equilibrium step. In the gluconeogenic direction, G6Pase draining G6P drives F6P→G6P.",
      "location": "Cytosol",
      "celltype": "All cells (highly expressed in liver; the same enzyme is used in reverse during gluconeogenesis)",
      "note": "It converts an aldose (G6P) into a ketose (F6P), the chemical prerequisite for phosphorylation by PFK-1 and cleavage by aldolase. Isozyme differences are not marked — liver and muscle share the same gene product — so it is one of the seven steps shared by glycolysis and gluconeogenesis. Mechanistically it proceeds through a cis-enediol intermediate, with an active-site Glu as general acid/base and an active-site His catalyzing ring opening and closing — a classic illustration that a sugar ring must be opened inside the enzyme before it can react. Clinically, PGI deficiency can cause nonspherocytic hemolytic anemia.",
      "refs": [
        "Lehninger 6e Ch14 p.549–550 and mechanism figure 14–5",
        "Lehninger 6e Ch15 Table 15–1 p.593 (K′eq ≈ 4×10⁻¹, near equilibrium)"
      ]
    },
    "PFK1": {
      "name": "Phosphofructokinase-1",
      "ec": "2.7.1.11",
      "subunit": "Tetramer (in mammals the liver form is an L-type homotetramer, muscle is M-type, erythrocytes are M/L heterotetramers)",
      "cofactor": "Mg²⁺ (MgATP²⁻ is the true substrate); no organic prosthetic group",
      "km": [
        {
          "s": "F6P (without F-2,6-BP)",
          "v": "K0.5 ≈ 2",
          "u": "mM",
          "src": "Lehninger 6e Ch15 Fig. 15–18a legend"
        },
        {
          "s": "F6P (with 0.13 µM F-2,6-BP)",
          "v": "K0.5 ≈ 0.08",
          "u": "mM",
          "src": "Lehninger 6e Ch15 Fig. 15–18a legend"
        },
        {
          "s": "ATP (catalytic site)",
          "v": "approx. 0.1 (literature range)",
          "u": "mM",
          "src": "Literature range; this table found no single authoritative value"
        }
      ],
      "kcat": "No single authoritative value verified",
      "inhibitors": "ATP (allosteric site; lowers the affinity for F6P and makes the curve more sigmoidal), citrate (enhances ATP inhibition), long-chain acyl-CoA, acidic pH (ischemia/exercise); 3-phosphate (3-PO) and related compounds are experimental inhibitors.",
      "regulation": "The most important control point of glycolysis (the committed step). Allosteric activation: AMP, ADP, F-2,6-BP (the strongest in liver, shifting K0.5 from approx. 2 mM to 0.08 mM), ribose 5-phosphate (indirect); inhibition: ATP (binds the allosteric site and lowers the affinity for F6P), citrate (enhances ATP inhibition), long-chain acyl-CoA, acidic pH. Covalent/transcriptional level: hormones change F-2,6-BP levels via PFK-2/FBPase-2, and transcription sets the amount of enzyme (text background; not modeled, enzyme amount constant).",
      "location": "Cytosol",
      "celltype": "All cells; the liver form is mainly L-type, muscle is M-type. The muscle type is more sensitive to allosteric ATP inhibition (energy-state feedback), whereas the liver type depends more on F-2,6-BP (hormonal/blood glucose signal)",
      "note": "Here ATP is both substrate and allosteric inhibitor — the classic energy-state sensor design: inhibition when ATP is plentiful, release of inhibition when AMP rises. F-2,6-BP is the most potent PFK-1 activator known (µM range); it is made by PFK-2 phosphorylating the C2 position of F6P and is a regulator rather than an intermediate — it carries no carbon flux. PFK-1 and FBPase-1 are controlled reciprocally by the same set of signals, forming the hub of the glycolysis/gluconeogenesis switch.",
      "refs": [
        "Lehninger 6e Ch14 p.550 (step 3), Table 14–2 p.570 (−14.2 kJ/mol)",
        "Lehninger 6e Ch15 p.604–605, Fig. 15–16, 15–17, 15–18 (ATP/AMP/citrate/F-2,6-BP; K0.5 values)",
        "lecture slides Ch14 §8 (PFK-1 is the committed step and main control point); Ch20 §9 (interplay of acetyl-CoA, AMP and F-2,6-BP)"
      ]
    },
    "ALDOB": {
      "name": "Fructose-1,6-bisphosphate aldolase, isozyme B (aldolase B)",
      "ec": "4.1.2.13",
      "subunit": "Homotetramer (approx. 4×40 kDa)",
      "cofactor": "No metal prosthetic group; a class I aldolase, with an active-site Lys forming a Schiff base (enamine) intermediate",
      "km": [
        {
          "s": "F1,6BP",
          "v": "approx. 1–10 (literature range; the liver B form has a higher affinity for F1,6BP)",
          "u": "µM",
          "src": "Literature range; this table found no single authoritative value"
        }
      ],
      "kcat": "No single authoritative value verified",
      "inhibitors": "No physiological allosteric inhibitor; heavy metals and sulfhydryl reagents inhibit experimentally. Aldolase B also cleaves fructose 1-phosphate, and accumulation of fructose 1-phosphate when the enzyme is deficient is the biochemical basis of hereditary fructose intolerance.",
      "regulation": "Not an allosterically regulated step. ΔG°′ = +23.8 kJ/mol looks unfavorable, but intracellular [F1,6BP] is very low (µM range) and both trioses are rapidly removed by TIM and GAPDH, so the actual ΔG ≈ −6 to 0 kJ/mol and the reaction is reversible in vivo; in the gluconeogenic direction the same aldolase B condenses G3P and DHAP to F1,6BP. It has no allosteric site and is not a control point; its substrate affinity (Km of the B form for F1,6BP in the µM range) still allows effective flux at low [F1,6BP], making it a typical near-equilibrium step that works through high catalytic efficiency.",
      "location": "Cytosol",
      "celltype": "Liver, kidney, small intestine (B form); muscle (A form); brain/neural tissue (C form). Isozyme differences lie in kinetics and substrate specificity: the A form cleaves only F1,6BP, whereas the B form also cleaves fructose 1-phosphate (which is why liver and kidney are the main sites of fructose metabolism)",
      "note": "The C3–C4 cleavage is the only carbon–carbon bond break in glycolysis (the lysis step), turning a 6-carbon compound into two 3-carbon molecules and doubling the stoichiometry of the subsequent energy-yielding steps — this is the structural basis for the net gain of 2 ATP. Class I aldolases (animals, plants) and class II aldolases (bacteria, fungi, requiring Zn²⁺) work by different mechanisms. Hereditary fructose intolerance is caused by aldolase B deficiency, with fructose 1-phosphate accumulation that traps inorganic phosphate and damages hepatocytes.",
      "refs": [
        "Lehninger 6e Ch14 p.550–551 and mechanism figure 14–6 (class I aldolase Schiff base mechanism)",
        "Lehninger 6e Ch14 Table 14–2 p.570 (+23.8 kJ/mol; −6 to 0 in vivo)",
        "lecture slides Ch14 §4 (the lysis step)"
      ]
    },
    "TIM": {
      "name": "Triose phosphate isomerase",
      "ec": "5.3.1.1",
      "subunit": "Homodimer (approx. 2×26 kDa), each subunit an (β/α)₈ barrel",
      "cofactor": "No organic prosthetic group; active-site Glu165 acts as base and His95 as acid, via a cis-enediol intermediate",
      "km": [
        {
          "s": "DHAP",
          "v": "approx. 0.3–1 (literature range)",
          "u": "mM",
          "src": "Literature range; this table found no single authoritative value"
        }
      ],
      "kcat": "approx. 4×10³ s⁻¹ (common textbook value, close to the diffusion-controlled limit; kcat/Km approx. 10⁸ M⁻¹s⁻¹, a paradigm of the catalytically perfect enzyme)",
      "inhibitors": "No physiological inhibitor; transition-state analogs (e.g. dihydroxyacetone sulfate, phosphoglycolate) are potent experimental inhibitors. Because substrate and product are both sugar phosphates, there are no specific drugs.",
      "regulation": "Not a regulated step. K′eq ≈ 0.05 (equilibrium strongly favors DHAP), near equilibrium in the cell; however, G3P is continuously consumed by GAPDH, so net flux always runs DHAP→G3P. In the gluconeogenic direction flux reverses (G3P→DHAP) so that DHAP can be condensed to F1,6BP. It has no allosteric site, yet its very high kcat/Km (approx. 10⁸ M⁻¹s⁻¹) keeps the triose phosphate pool instantly equilibrated — an example of a near-equilibrium step that relies on catalytic efficiency rather than on regulation.",
      "location": "Cytosol",
      "celltype": "All cells; no significant liver/muscle isozyme difference, a shared step",
      "note": "Aldolase splits F1,6BP only into DHAP + G3P, and only G3P can be further oxidized; TIM converts the other half, DHAP, into G3P as well, otherwise glycolysis would lose half of its carbon flux. Stoichiometrically, one glucose therefore sends two G3P into the payoff phase. TIM is the classic example of catalytic perfection (kcat/Km approaching 10⁸ M⁻¹s⁻¹, diffusion-limited), and its (β/α)₈ barrel is a standard model in the teaching of protein folding and enzyme evolution. TIM deficiency (rare) causes DHAP accumulation that can be converted to dihydroxyacetone phosphate and lead to hemolysis.",
      "refs": [
        "Lehninger 6e Ch14 p.551",
        "Lehninger 6e Ch15 Table 15–1 p.593 (K′eq ≈ 4×10⁻²)",
        "lecture slides Ch14 §5 (step 5, reversible, ketose↔aldose)"
      ]
    },
    "GAPDH": {
      "name": "Glyceraldehyde 3-phosphate dehydrogenase",
      "ec": "1.2.1.12",
      "subunit": "Homotetramer (approx. 4×36 kDa)",
      "cofactor": "NAD⁺ (coenzyme, non-covalently bound); active-site Cys149 (thiol) forms a thiohemiacetal intermediate; Pi is required at the final stage",
      "km": [
        {
          "s": "G3P",
          "v": "approx. 0.01–0.1 (literature range)",
          "u": "mM",
          "src": "Literature range; this table found no single authoritative value"
        },
        {
          "s": "NAD⁺",
          "v": "approx. 0.01–0.1 (literature range)",
          "u": "mM",
          "src": "Literature range; this table found no single authoritative value"
        }
      ],
      "kcat": "No single authoritative value verified",
      "inhibitors": "Sulfhydryl modifiers: iodoacetate, N-ethylmaleimide, Hg²⁺ (covalently and irreversibly bound to the active-site Cys); NADH (product inhibition, competitive); oxidative stress (Cys oxidation) also inhibits the enzyme.",
      "regulation": "No classical allosteric regulation; flux is set mainly by the [NAD⁺]/[NADH] ratio and the G3P concentration. Cytosolic NAD⁺ must be continuously regenerated (mitochondrial malate–aspartate shuttle, lactate formation), otherwise glycolysis stops within 1–2 minutes as NAD⁺ is exhausted — the thermodynamic reason why pyruvate must be converted to lactate under hypoxia.",
      "location": "Cytosol",
      "celltype": "All cells; no marked liver/muscle difference. Isozyme differences are seen mainly in the NADP⁺-dependent chloroplast form of plants (used by the Calvin cycle with NADPH)",
      "note": "The only oxidation (dehydrogenation) step of glycolysis: an aldehyde group becomes a carboxylic acid, and the energy is conserved as the C1 acyl phosphate (1,3-BPG). Cellular NAD⁺ is only of the order of 10⁻⁵ M (far less than the amount of glucose processed within minutes), so it must be recycled. GAPDH is also a moonlighting protein with several non-glycolytic functions (nuclear transcriptional regulation, membrane fusion); only its glycolytic role is discussed here.",
      "refs": [
        "Lehninger 6e Ch14 p.551–553 and mechanism figure 14–8 (thiohemiacetal, Cys and Hg²⁺ inhibition)",
        "Lehninger 6e Ch14 Table 14–2 p.570 (+6.3 kJ/mol)",
        "lecture slides Ch14 §6 (the oxidation and phosphorylation reaction)"
      ]
    },
    "PGK": {
      "name": "Phosphoglycerate kinase",
      "ec": "2.7.2.3",
      "subunit": "Monomer (approx. 45 kDa) with two domains (hinge closure on substrate binding)",
      "cofactor": "Mg²⁺ (MgADP⁻ is the true substrate); no organic prosthetic group",
      "km": [
        {
          "s": "1,3-BPG",
          "v": "approx. 0.001–0.01 (literature range; the intracellular concentration is very low)",
          "u": "mM",
          "src": "Literature range; this table found no single authoritative value"
        },
        {
          "s": "ADP",
          "v": "approx. 0.1–0.5 (literature range)",
          "u": "mM",
          "src": "Literature range; this table found no single authoritative value"
        }
      ],
      "kcat": "No single authoritative value verified",
      "inhibitors": "No classic physiological inhibitor; sulfhydryl reagents and oxidants inhibit (experimental)",
      "regulation": "Not a major control point (near equilibrium, K′eq ≈ 2×10³, but intracellular ΔG ≈ 0). It has no allosteric site, and flux is set passively by 1,3-BPG supply and ADP concentration, so this side of glycolysis never becomes a bottleneck; in the gluconeogenic direction the enzyme consumes 1 ATP, and its rate is indirectly limited by mitochondrial oxidative energy supply (ATP availability). Note that its ΔG°′ is strongly negative yet the intracellular ΔG is near zero, showing that a negative ΔG°′ does not mean irreversible; deciding whether a step is a control point requires comparing the intracellular ΔG with Q/K′eq.",
      "location": "Cytosol",
      "celltype": "All cells; no marked liver/muscle difference, a shared step",
      "note": "The enzyme is named after the reverse reaction (3PG + ATP → 1,3-BPG in gluconeogenesis and the Calvin cycle), yet in the glycolytic direction it catalyzes the substrate-level phosphorylation that makes ATP — a classic example of an enzyme named for its reverse reaction. Note that it does not produce NADH: NADH is already generated at the GAPDH step, and PGK merely converts acyl phosphate potential into ATP. This reaction occurs twice per glucose, giving 2 ATP in total.",
      "refs": [
        "Lehninger 6e Ch14 p.552–554 (step 7; named after the reverse reaction; also acts in the reverse direction in the Calvin cycle)",
        "Lehninger 6e Ch14 Table 14–2 p.570 (−18.8 kJ/mol)",
        "lecture slides Ch14 §7 (substrate-level phosphorylation)"
      ]
    },
    "PGM": {
      "name": "Phosphoglycerate mutase",
      "ec": "5.4.2.1",
      "subunit": "Dimer (approx. 2×30 kDa); the mammalian form requires 2,3-BPG as a cofactor (cofactor-dependent type)",
      "cofactor": "2,3-Bisphosphoglycerate (2,3-BPG, both coenzyme and intermediate); Mg²⁺; active-site His",
      "km": [
        {
          "s": "3PG",
          "v": "approx. 0.1–1 (literature range)",
          "u": "mM",
          "src": "Literature range; this table found no single authoritative value"
        }
      ],
      "kcat": "No single authoritative value verified",
      "inhibitors": "No physiological allosteric inhibitor; depletion of 2,3-BPG (e.g. phosphofructokinase deficiency, hexokinase deficiency) indirectly limits the activity of this enzyme",
      "regulation": "Not a regulated step, K′eq ≈ 0.1, near equilibrium. As a shared step, the gluconeogenic direction is catalyzed by the same enzyme (2PG→3PG), and flux changes passively with upstream and downstream concentrations. It has no allosteric site and is therefore not a drug target; the real indirect influence is the supply of its cofactor 2,3-BPG (set in erythrocytes by PFK-1/PK flux), which is one link in the mechanism by which glycolytic defects alter erythrocyte 2,3-BPG and oxygen affinity.",
      "location": "Cytosol",
      "celltype": "All cells; in erythrocytes the enzyme is closely tied to 2,3-BPG metabolism (2,3-BPG is a modulator of hemoglobin oxygen affinity)",
      "note": "A mutase is an isomerase that catalyzes the intramolecular relocation of a functional group. Mechanism: the phosphate on active-site His is first transferred to the C2 hydroxyl of the substrate to form 2,3-BPG, and the phosphate at C3 is then taken back onto His, so the net result is movement of the phosphate from C3 to C2 — which is why the lecture slides stress that 2,3-BPG is both coenzyme and intermediate. This relocation prepares the molecule for the next step, dehydration by enolase, to form high-energy PEP.",
      "refs": [
        "Lehninger 6e Ch14 p.553–554 and mechanism figure 14–9",
        "Lehninger 6e Ch14 Table 14–2 p.570 (+4.4 kJ/mol)",
        "lecture slides Ch14 §8 (the dual identity of 2,3-BPG, definition of a mutase)"
      ]
    },
    "ENO": {
      "name": "Enolase (2-phosphoglycerate dehydratase)",
      "ec": "4.2.1.11",
      "subunit": "Homodimer (approx. 2×46 kDa); the neuron-specific form (NSE) is a clinical tumor marker",
      "cofactor": "Mg²⁺ (essential; two Mg²⁺ ions stabilize the carbanion of the enolate intermediate); no organic prosthetic group",
      "km": [
        {
          "s": "2PG",
          "v": "approx. 0.01–0.1 (literature range)",
          "u": "mM",
          "src": "Literature range; this table found no single authoritative value"
        }
      ],
      "kcat": "No single authoritative value verified",
      "inhibitors": "Fluoride (F⁻, which forms a fluorophosphate complex with Mg²⁺ and Pi and thereby inhibits the enzyme) — this is exactly why sodium fluoride blood-collection tubes prevent continued glycolysis of blood glucose in clinical practice; 2-phosphoglycerate analogs (experimental)",
      "regulation": "Not an allosterically regulated step; near equilibrium (K′eq ≈ 3) and not a control point. Flux is set passively by the upstream 2PG supply, and the enzyme itself has no allosteric site. The only regulation comes from Mg²⁺ availability and F⁻ inhibition: fluoride blood tubes work by inhibiting this enzyme to block glycolysis in isolated blood samples, keeping glucose measurements stable and reliable.",
      "location": "Cytosol",
      "celltype": "All cells; no marked liver/muscle metabolic difference. The neuron-specific form (NSE) is associated with neuroendocrine tumors",
      "note": "Dehydration upgrades a low-potential phosphate ester into the high-potential enol phosphate PEP (ΔG°′ of PEP hydrolysis ≈ −61.9 kJ/mol, about 3.5 times that of 2PG); this energy upgrade is the chemical prerequisite for the net ATP production of the final glycolytic step. Mechanistically Mg²⁺ stabilizes the carbanion/enolate intermediate — a textbook case of metal-ion-catalyzed enolization. Clinical pearl: F⁻ inhibits this enzyme, hence sodium fluoride tubes for blood glucose.",
      "refs": [
        "Lehninger 6e Ch14 p.554 (step 9 and the enolate intermediate)",
        "Lehninger 6e Ch14 Table 14–2 p.570 (+7.5 kJ/mol)",
        "lecture slides Ch14 §9 (dehydration step, reversible)"
      ]
    },
    "PKL": {
      "name": "Pyruvate kinase, liver isozyme (PK-L)",
      "ec": "2.7.1.40",
      "subunit": "Homotetramer (approx. 4×60 kDa); the L form is encoded by PKLR (an alternative-promoter product of the same gene as the erythrocyte R form)",
      "cofactor": "Mg²⁺ or Mn²⁺, and K⁺ (essential monovalent cation); no organic prosthetic group",
      "km": [
        {
          "s": "PEP",
          "v": "approx. 0.1–0.5 (literature range; this model uses 0.30)",
          "u": "mM",
          "src": "Literature range; this table found no single authoritative value"
        },
        {
          "s": "ADP",
          "v": "approx. 0.2–0.5 (literature range)",
          "u": "mM",
          "src": "Literature range; this table found no single authoritative value"
        }
      ],
      "kcat": "No single authoritative value verified",
      "inhibitors": "ATP, acetyl-CoA, long-chain fatty acids (all signals of energy sufficiency; they inhibit all isozymes allosterically); alanine (important in liver, the transamination product of pyruvate; feedback inhibition); PKA-mediated phosphorylation (liver L form only, hormonal background).",
      "regulation": "Allosteric activation: F1,6BP (feed-forward activation — once PFK-1 opens, PK accelerates in step, preventing accumulation of intermediates); allosteric inhibition: ATP, acetyl-CoA, long-chain fatty acids (all signals of energy sufficiency), alanine (important in liver, the transamination product of pyruvate). Covalent modification: glucagon→cAMP→PKA phosphorylation inactivates PK-L, and dephosphorylation restores activity (text background; not modeled, enzyme amount constant). The liver L form being inhibited by both hormones and alanine is precisely the molecular safeguard that the liver does not burn glucose during fasting.",
      "location": "Cytosol",
      "celltype": "Hepatocytes (L form), erythrocytes (R form, same gene); muscle and brain use the M form (PKM1/PKM2). Isozyme differences: the M form is not regulated by hormones/phosphorylation and is insensitive to F1,6BP activation, suiting muscle that produces energy continuously; the L form is hormone-regulated and inhibited by alanine, suiting a liver that switches according to the blood glucose level",
      "note": "The second substrate-level phosphorylation step of glycolysis; with ΔG°′ = −31.4 kJ/mol and intracellular ΔG ≈ −16.7 kJ/mol it is the most strongly driven irreversible step of glycolysis — which is why gluconeogenesis must bypass it with the two-step PC + PEPCK route. When hepatic PK-L is inactivated, PEP and upstream intermediates accumulate and flow back toward gluconeogenesis, one of the valves in switching between the two pathways. PK-L deficiency (PKLR mutations) is a common cause of hereditary nonspherocytic hemolytic anemia.",
      "refs": [
        "Lehninger 6e Ch14 p.554–555 (step 10), Table 14–2 p.570 (−31.4 kJ/mol)",
        "Lehninger 6e Ch15 p.607 and Fig. 15–21 (ATP/acetyl-CoA/long-chain fatty acids/F1,6BP/alanine; PKA phosphorylation of the L form)",
        "lecture slides Ch14 §8, §10 (allosteric inhibition of PK and phosphorylation control of the L form)"
      ]
    },
    "G6Pase": {
      "name": "Glucose 6-phosphatase",
      "ec": "3.1.3.9",
      "subunit": "Multisubunit system: catalytic subunit (approx. 36 kDa, nine transmembrane helices) + G6P transporter T1 + glucose transporter T2 + Pi transporter T3",
      "cofactor": "Mg²⁺ (activator); requires neither ATP nor NAD⁺, being a simple hydrolase; active-site His/Arg participate in phosphate ester hydrolysis",
      "km": [
        {
          "s": "G6P",
          "v": "approx. 2 (literature range 1–3; this model uses 2.0)",
          "u": "mM",
          "src": "Literature range; this table found no single authoritative value"
        },
        {
          "s": "glucose (inhibition)",
          "v": "Ki approx. 20–30 (literature range; this model uses 25)",
          "u": "mM",
          "src": "Literature range; this table found no single authoritative value"
        }
      ],
      "kcat": "No single authoritative value verified",
      "inhibitors": "Glucose (physiological product inhibition, part of hepatic glucose sensing); specific inhibitors such as S4048 (for drug research; no values given in this table); heavy metals and sulfhydryl reagents (experimental)",
      "regulation": "Substrate/product-level control: G6P supply and direct inhibition by glucose. Transcription is regulated by insulin (down) and glucagon/cAMP (up) (text background; not modeled). The active site faces the ER lumen, so cytosolic G6P must first be transported in by T1; this compartmentation separates glycolysis (cytosol) from glucose output (ER lumen) and prevents pointless hydrolysis of G6P.",
      "location": "ER membrane (catalytic site facing the ER lumen)",
      "celltype": "Hepatocytes, renal cortical cells, small-intestinal epithelial cells; muscle, brain and adipose tissue lack the enzyme (so these tissues cannot release glucose into the blood, and muscle glycogen can only be used locally or routed via lactate to the liver)",
      "note": "The third (and last) bypass step, bypassing step 1 of glycolysis (GK). The reason for using hydrolysis rather than transfer of the phosphate to ADP: running GK in reverse would require the phosphate of G6P to create ATP from nothing, with ΔG°′ = +16.7 kJ/mol, which is thermodynamically impossible; hydrolysis has ΔG°′ = −13.8 kJ/mol, is irreversible and consumes no high-energy phosphate. G6Pase deficiency is glycogen storage disease type I (von Gierke), presenting with severe fasting hypoglycemia, hepatomegaly and lactic acidosis.",
      "refs": [
        "Lehninger 6e Ch14 p.573 (ΔG°′ = −13.8 kJ/mol, ER lumen localization)",
        "Lehninger 6e Ch15 Fig. 15–10 (T1/T2/T3 transporters and GLUT2 output; glycogen storage disease type I)",
        "lecture slides Ch20 §5 (present only in liver/kidney; absent from muscle/brain; ΔG'o = −13.8 kJ/mol)"
      ]
    },
    "FBPase1": {
      "name": "Fructose-1,6-bisphosphatase-1",
      "ec": "3.1.3.11",
      "subunit": "Homotetramer (approx. 4×37 kDa); each subunit has an AMP-binding site and an allosteric center",
      "cofactor": "Mg²⁺ (essential; coordinates the phosphate groups of the substrate); no organic prosthetic group",
      "km": [
        {
          "s": "F1,6BP (without inhibitor)",
          "v": "K0.5 ≈ 0.005",
          "u": "mM",
          "src": "Lehninger 6e Ch15 Fig. 15–18b legend (5 µM)"
        },
        {
          "s": "F1,6BP (with 25 µM F-2,6-BP)",
          "v": "K0.5 ≈ 0.07 and above",
          "u": "mM",
          "src": "Lehninger 6e Ch15 Fig. 15–18b legend (>70 µM)"
        }
      ],
      "kcat": "No single authoritative value verified",
      "inhibitors": "AMP (strong allosteric inhibition, stabilizing the T state and shutting down gluconeogenesis when energy is low); F-2,6-BP (marked inhibition at 1 µM and strong inhibition at 25 µM; it also increases sensitivity to AMP); inhibitors such as CS-917 / MB07803 (drug research; no values given in this table)",
      "regulation": "Strictly reciprocal to PFK-1: AMP up → inhibits FBPase-1 and activates PFK-1; F-2,6-BP up → inhibits FBPase-1 and activates PFK-1. This pair of opposing valves ensures that glycolysis and gluconeogenesis do not run at full speed simultaneously (avoiding a futile cycle). Quantitatively, F-2,6-BP raises the K0.5 for F1,6BP from approx. 5 µM to >70 µM and increases sensitivity to AMP. Hormonal/transcriptional level: glucagon up and insulin down raise expression (text background; not modeled, enzyme amount constant).",
      "location": "Cytosol",
      "celltype": "Liver, renal cortex, skeletal muscle (small amounts); highest expression in liver, one of the key gluconeogenic enzymes. It is not the same enzyme as FBPase-2 (one activity of the bifunctional PFK-2/FBPase-2 protein) — do not confuse the two",
      "note": "The second bypass step, bypassing step 3 of glycolysis (PFK-1). Why the bypass is necessary: the intracellular ΔG of the PFK-1 reaction is approx. −22 kJ/mol and cannot be reversed; FBPase-1 substitutes an irreversible hydrolysis (ΔG°′ = −16.3 kJ/mol) for phosphate transfer. Net consumption of high-energy phosphate: none (hydrolysis only, no ATP produced). Its shared substrate/product with PFK-1 are F6P and F1,6BP, and the two constitute a substrate cycle whose net effect is hydrolysis of ATP to heat — physiologically this can generate heat, but if uncontrolled it becomes a futile cycle.",
      "refs": [
        "Lehninger 6e Ch14 p.572–573 (ΔG°′ = −16.3 kJ/mol)",
        "Lehninger 6e Ch15 Fig. 15–17, 15–18 p.604–605 (AMP and F-2,6-BP inhibition; K0.5 rising from 5 µM to >70 µM)",
        "lecture slides Ch20 §4, §9 (Mg²⁺ dependence; AMP and F-2,6-BP inhibition)"
      ]
    },
    "PC": {
      "name": "Pyruvate carboxylase",
      "ec": "6.4.1.1",
      "subunit": "Homotetramer (approx. 4×130 kDa); each subunit contains a biotin carboxylation site and a carboxyl-transfer site, joined by a long biotin arm",
      "cofactor": "Biotin (covalently attached to a biotinyl arm on Lys), Mg²⁺, ATP, acetyl-CoA (an absolutely required allosteric activator)",
      "km": [
        {
          "s": "pyruvate",
          "v": "approx. 0.1–0.5 (literature range)",
          "u": "mM",
          "src": "Literature range; this table found no single authoritative value"
        },
        {
          "s": "HCO₃⁻",
          "v": "approx. 1–5 (literature range)",
          "u": "mM",
          "src": "Literature range"
        },
        {
          "s": "acetyl-CoA (Ka, activation)",
          "v": "approx. 0.02–0.05 (literature range)",
          "u": "mM",
          "src": "Literature range; varies considerably between tissues"
        }
      ],
      "kcat": "No single authoritative value verified",
      "inhibitors": "No classic allosteric inhibitor; functionally inactive when acetyl-CoA is lacking; expression is repressed by insulin (transcriptional); L-aspartate and similar compounds may act competitively (reported in the literature, with a limited effect)",
      "regulation": "The first regulated enzyme of gluconeogenesis. Acetyl-CoA is an absolutely required activator: vigorous fatty acid oxidation raises mitochondrial acetyl-CoA, which activates PC (and simultaneously inhibits PDH), directing pyruvate toward gluconeogenesis rather than the TCA cycle. This is fuel selection at the metabolite level. Expression is regulated by glucagon/glucocorticoids (up) and insulin (down) (text background; not modeled, Vmax constant).",
      "location": "Mitochondrial matrix",
      "celltype": "Hepatocytes, renal cortical cells, adipocytes, pancreatic β cells, small amounts in brain; muscle has almost no PC (so muscle glycogen cannot net-synthesize glucose via pyruvate→OAA). Biotin deficiency lowers PC activity and can cause lactic acidosis and neurological symptoms",
      "note": "This step is the first bypass reaction of gluconeogenesis and also an anaplerotic reaction of the TCA cycle: OAA can either continue into gluconeogenesis or condense with acetyl-CoA to citrate and replenish the TCA cycle. The reaction has two phases: HCO₃⁻ is first activated by ATP to carboxyphosphate, then the biotin arm carries CO₂ from site 1 to the carboxyl-transfer site. Note that the CO₂ added by PC is exactly the CO₂ removed by PEPCK; in essence this is a carboxylation–decarboxylation activation cycle.",
      "refs": [
        "Lehninger 6e Ch14 p.570–572 and mechanism figure 14–19 (biotin mechanism, acetyl-CoA activation, anaplerotic reaction)",
        "Lehninger 6e Ch14 p.573 (Table 14–3)",
        "lecture slides Ch20 §3, §6 (first regulated enzyme, requires acetyl-CoA as a positive effector)"
      ]
    },
    "PEPCK": {
      "name": "Phosphoenolpyruvate carboxykinase, cytosolic form (PEPCK-C)",
      "ec": "4.1.1.32",
      "subunit": "Monomer (approx. 69 kDa); the cytosolic form (PEPCK-C) and the mitochondrial form (PEPCK-M, EC 4.1.1.49) are products of different genes",
      "cofactor": "Mg²⁺/Mn²⁺ (essential); GTP or ITP as phosphate donor; no biotin (a different division of labor from PC)",
      "km": [
        {
          "s": "OAA",
          "v": "approx. 0.01–0.05 (literature range; this model uses 0.020)",
          "u": "mM",
          "src": "Literature range; this table found no single authoritative value"
        },
        {
          "s": "GTP",
          "v": "approx. 0.05–0.2 (literature range)",
          "u": "mM",
          "src": "Literature range"
        }
      ],
      "kcat": "No single authoritative value verified",
      "inhibitors": "3-Mercaptopicolinic acid (3-MPA, a pharmacological inhibitor; no value given in this table); no classic physiological allosteric inhibitor",
      "regulation": "Regulated mainly at the transcriptional level (glucagon/cAMP up, glucocorticoids up, insulin down markedly raise PEPCK-C expression; text background, not modeled); the reaction itself runs in one direction in the cell because PEP is rapidly consumed (the intracellular ΔG is strongly negative even though the standard ΔG°′ is near zero). It has no classic allosteric regulators and is a step regulated through enzyme amount. Human liver relies mainly on cytosolic PEPCK-C (unlike rodents, which rely mainly on the mitochondrial form), and this affects the discussion of whether the malate shuttle is obligatory.",
      "location": "Cytosol (PEPCK-C); the mitochondrial form is also abundant in human liver (human liver is dominated by PEPCK-C, unlike rodents)",
      "celltype": "Hepatocytes (mainly the cytosolic form), renal cortex, small amounts in adipose tissue; muscle has no PEPCK (hence muscle cannot carry out gluconeogenesis)",
      "note": "The lower half of the second gluconeogenic bypass reaction: OAA + GTP → PEP + GDP + CO₂, which together with PC bypasses the PK reaction of glycolysis. Mechanistic point: decarboxylation of OAA rearranges the electrons so that the carbonyl oxygen can attack the γ-phosphate of GTP, which is why GTP rather than ATP is the donor. Net cost: 1 GTP per pyruvate; 2 pyruvate to 1 glucose costs 2 GTP in total. PEPCK is one of the main rate-limiting points of gluconeogenic flux and a classic target in research on glucose-lowering drugs for type 2 diabetes.",
      "refs": [
        "Lehninger 6e Ch14 p.571–572 (GTP dependence, reversibility, carboxylation–decarboxylation mechanism)",
        "Lehninger 6e Ch14 Fig. 14–20 (the cytosolic and mitochondrial routes)",
        "lecture slides Ch20 §3, §6 (the two pyruvate→PEP routes)"
      ]
    },
    "GLUT2": {
      "name": "GLUT2 (SLC2A2)",
      "ec": "No EC number (facilitative diffusion transporter; does not hydrolyze ATP and does not couple to ions)",
      "subunit": "Monomer, 12 transmembrane helices (MFS family); may form homooligomers, but the functional unit is the monomer",
      "cofactor": "None (no ATP required, no Na⁺ coupling)",
      "km": [
        {
          "s": "D-glucose (Kt ≈ Km)",
          "v": "approx. 17 (Lehninger Table 11–3; some exercises and papers give 40)",
          "u": "mM",
          "src": "Lehninger 6e Ch11 Table 11–3 p.407"
        }
      ],
      "kcat": "Not applicable (a transporter, no catalytic turnover number)",
      "inhibitors": "Phloretin, cytochalasin B, forskolin (experimental); decreased GLUT2 expression occurs in Fanconi–Bickel syndrome",
      "regulation": "Resident in the plasma membrane and not rapidly mobilized by insulin (in sharp contrast to the vesicle translocation of GLUT4); Kt ≈ 17 mM is far above physiological blood glucose, so the transport rate is approximately proportional to glycemia and essentially never saturated. It is the input end of the hepatic glucose sensing apparatus, handing the blood glucose signal to GK to be converted into a phosphorylation rate, so hepatic glucose uptake is concentration-driven rather than hormone-driven. Transcription is regulated by blood glucose and insulin/glucagon (text background; not modeled, Vmax constant).",
      "location": "Plasma membrane (sinusoidal face of hepatocytes), also the basolateral face of small-intestinal and renal proximal tubule cells, and pancreatic β cells",
      "celltype": "Hepatocytes (main), pancreatic β cells, small-intestinal epithelium, renal proximal tubule. Muscle and adipose tissue use GLUT4 (insulin-dependent, Kt ≈ 5 mM); erythrocytes and brain use GLUT1 (Kt ≈ 3 mM) and GLUT3 (Kt ≈ 1.4 mM)",
      "note": "One half of the hepatic glucose sensing apparatus: GLUT2 keeps intracellular glucose essentially equal to blood glucose (bidirectional, extremely fast), while the S0.5 of GK of approx. 8–10 mM converts that concentration signal into a phosphorylation rate; together they make the liver take up glucose at hyperglycemia and release it at hypoglycemia. This also explains why hepatic glucose uptake does not require insulin — insulin acts on the liver mainly transcriptionally (enzyme expression) rather than on transport.",
      "refs": [
        "Lehninger 6e Ch11 Table 11–3 p.407 (GLUT2 Kt ≈ 17 mM, distribution and role)",
        "Lehninger 6e Ch14 p.548 and Ch15 p.603 (GLUT2 + GK form the glucose sensing system; GLUT4 is insulin-dependent)",
        "lecture slides Ch14 §8 (division of glucose metabolism between liver and muscle)"
      ]
    },
    "MPC": {
      "name": "Mitochondrial pyruvate carrier (MPC)",
      "ec": "No EC number (facilitative transporter of the inner mitochondrial membrane)",
      "subunit": "Heterodimer MPC1 + MPC2 (each approx. 12–15 kDa), forming a transport channel in the inner mitochondrial membrane",
      "cofactor": "None (no coupling to protons or ATP)",
      "km": [
        {
          "s": "pyruvate",
          "v": "approx. 0.1–0.5 (literature range; this model uses 0.20)",
          "u": "mM",
          "src": "Literature range; this table found no single authoritative value"
        }
      ],
      "kcat": "Not applicable (transporter)",
      "inhibitors": "UK-5099, thiazolidinedione derivatives (experimental/pharmacological); MSDC-0160 is an MPC modulator under clinical study",
      "regulation": "Facilitated transport down the concentration gradient, with direction set by the pyruvate concentration difference across the membrane; because mitochondrial pyruvate is continuously consumed by PC and PDH, net flux is always inward. It is not a rapid hormonal control point (transcription can be adjusted). What really determines its physiological significance is where pyruvate goes after entering the mitochondrion: with high acetyl-CoA it goes to PC carboxylation (gluconeogenesis), and with ample NAD⁺ and ADP it goes to PDH oxidation (TCA), so MPC is a distribution valve rather than a rate-limiting valve.",
      "location": "Inner mitochondrial membrane",
      "celltype": "Almost all cells (highly expressed in liver, heart, kidney and brain); erythrocytes have no mitochondria and therefore no MPC",
      "note": "The first distribution valve deciding where pyruvate goes: only after entering the mitochondrion does it face two fates — carboxylation to OAA by PC (gluconeogenesis) or oxidative decarboxylation to acetyl-CoA by PDH (TCA). Changes in MPC activity/expression therefore affect both gluconeogenic flux and oxidative metabolism, making it a hot topic in metabolic disease research. The model treats this step as reversible transport; in the reference state the mitochondrial pyruvate concentration is slightly higher than the cytosolic one, giving a net inward flux.",
      "refs": [
        "Lehninger 6e Ch14 p.570 (pyruvate is first transported into the mitochondrion and then carboxylated by PC)",
        "lecture slides Ch20 §3 (pyruvate is carboxylated in the matrix)"
      ]
    },
    "MDH": {
      "name": "Malate dehydrogenase",
      "ec": "1.1.1.37",
      "subunit": "Homodimer (the mitochondrial and cytosolic forms are products of different genes; the mitochondrial form is approx. 2×35 kDa)",
      "cofactor": "NAD⁺/NADH (coenzyme)",
      "km": [
        {
          "s": "malate (mitochondrial form)",
          "v": "approx. 0.1–1 (literature range)",
          "u": "mM",
          "src": "Literature range; this table found no single authoritative value"
        },
        {
          "s": "OAA (cytosolic form)",
          "v": "approx. 0.01–0.1 (literature range; high affinity for OAA)",
          "u": "mM",
          "src": "Literature range"
        }
      ],
      "kcat": "No single authoritative value verified",
      "inhibitors": "No classic physiological inhibitor; OAA and NADH cause product inhibition (relieved in the TCA cycle by the pull of citrate synthase)",
      "regulation": "Not a regulated step. In the TCA direction: malate→OAA (supplying citrate synthase); in the gluconeogenic direction: mitochondrial OAA→malate (consuming mitochondrial NADH) for export, and cytosolic malate→OAA (producing cytosolic NADH). The same enzyme works in opposite directions in the two compartments, with direction set by the OAA/malate ratio and the NAD⁺/NADH ratio in each compartment; it is therefore driven by the concentration difference across the membrane rather than regulated — the basis for treating it in this model as part of the reversible shuttle (T03).",
      "location": "Mitochondrial matrix and cytosol (two isozymes); in this model only as a component of the OAA export shuttle (T03)",
      "celltype": "All aerobically metabolizing cells; highly expressed in liver, heart and kidney",
      "note": "The key enzyme of the T03 shuttle: the inner mitochondrial membrane has no OAA transporter, so OAA must leave the mitochondrion as malate (or aspartate) and be converted back to OAA in the cytosol. This design also delivers reducing equivalents to the cytosol — exactly supplying the 2 cytosolic NADH needed for the reverse GAPDH reaction of gluconeogenesis (provided by LDH when lactate is the precursor). Note that MDH also belongs to the TCA cycle (not developed in this model); only its role in the gluconeogenic shuttle is covered here.",
      "refs": [
        "Lehninger 6e Ch14 p.570–572 (no OAA transporter, malate shuttle, sources of cytosolic NADH)",
        "Lehninger 6e Ch14 Fig. 14–20",
        "lecture slides Ch20 §3 (the OAA→malate→cytosol→OAA route)"
      ]
    }
  },
  "pathways": {
    "PW-GLY": {
      "title": "Glycolysis (10 steps)",
      "function": "Cleaves and oxidizes one glucose molecule (6C) to two pyruvate molecules (3C), yielding a net 2 ATP and 2 NADH while supplying phosphorylated intermediates for biosynthesis. In the liver it runs mainly after a small meal (blood glucose up, F-2,6-BP up), consuming glucose to fuel the hepatocyte itself and to supply acetyl-CoA precursors; in the fasting state it is suppressed (PFK-1 restrained by ATP/citrate, F-2,6-BP low) and gives way to gluconeogenesis.",
      "start_end": "Start: glucose (blood, entering via GLUT2). End: pyruvate (cytosol; can enter the mitochondrion or be converted to lactate/alanine).",
      "key_enzymes": [
        "GK",
        "PFK-1",
        "PK-L",
        "GAPDH",
        "PGK"
      ],
      "cells": "All cells (this model draws only the hepatocyte). Erythrocytes lack mitochondria and must rely on glycolysis for ATP.",
      "compartment": "Cytosol (all 10 enzymes are soluble cytosolic enzymes; G6Pase is not part of glycolysis).",
      "interfaces": "With glycogen: glycogen phosphorylase → G1P → G6P enters this pathway without consuming ATP (boundary label). With lactate/alanine: pyruvate ⇄ lactate (LDH) or ⇄ alanine (transamination) serves as a 3-carbon input/output (boundary). With the TCA cycle: pyruvate enters the mitochondrion via MPC → acetyl-CoA → TCA (boundary). With the PPP: G6P can branch off to make NADPH and ribose 5-phosphate (boundary).",
      "energy": "Net: glucose + 2 ADP + 2 Pi + 2 NAD⁺ → 2 pyruvate + 2 ATP + 2 NADH + 2 H⁺ + 2 H₂O. The investment phase (steps 1 and 3) costs 2 ATP; the payoff phase (steps 7 and 10) produces 2 ATP each, 4 ATP in total, so the net is 2 ATP, plus 2 NADH (step 6) and 2 pyruvate. Standard free-energy change ΔG°′ ≈ −85 kJ/mol (lecture slides Ch14); the actual cellular ΔG ≈ −63 kJ/mol. At the adenylate level each glucose yields a net gain of 2 ATP by substrate-level phosphorylation (no ATP synthase, no O₂ required); if the 2 NADH are oxidized through the respiratory chain, roughly 4–5 further ATP can be obtained (P/O ≈ 2.5), but this model does not expand oxidative phosphorylation.",
      "regulation": "The three irreversible steps are the three control sites: GK (the hepatic glucose sensor), PFK-1 (the master/commitment step), and PK-L. Allosteric signals: ATP (↓), citrate (↓), long-chain acyl-CoA (↓), AMP (↑), ADP (↑), F-2,6-BP (↑↑, the strongest in liver), F1,6BP (feed-forward activation of PK). Covalent/hormonal: glucagon → cAMP → PKA phosphorylates and inactivates PK-L and lowers PFK-2 activity → less F-2,6-BP → lower PFK-1 activity; insulin does the opposite. The hormonal part is background text only; the model does not implement it.",
      "note": "Glycolysis was the first metabolic pathway to be elucidated, and its chemistry is strongly conserved in evolution (Buchner 1897 cell-free fermentation → Harden/Young discovered the phosphorylated intermediates → Embden/Meyerhof assembled the complete muscle sequence). Teaching points: (1) the phosphorylated intermediates are negatively charged and cannot leak out of the cell, and they lower the activation energy and increase enzyme specificity; (2) only 2 ATP are net gain — most of the energy remains in pyruvate (complete oxidation to CO₂ and H₂O has a theoretical value of about −2840 kJ/mol); (3) the 7 shared steps are near equilibrium in the cell, and flux is controlled by the 3 irreversible steps.",
      "refs": [
        "Lehninger 6e Ch14 p.544–557 (14.1 Glycolysis), Table 14–2 p.570 (per-step ΔG°′ and in vivo ΔG)",
        "Lehninger 6e Ch15 p.596–607 (regulation of glycolysis; Table 15–1 K′eq and near-equilibrium assessment)",
        "Lecture slides Ch14 §1–§10 (ten steps, three regulatory enzymes, net −85 kJ/mol, only about 5.2% of the energy released)"
      ]
    },
    "PW-GNG": {
      "title": "Gluconeogenesis (4 bypasses + the 7 shared steps running in reverse)",
      "function": "Synthesizes glucose net from non-carbohydrate precursors (3- and 4-carbon compounds such as lactate, alanine, glycerol and TCA intermediates), maintaining blood glucose during fasting and starvation and supplying the brain and erythrocytes. In mammals this occurs mainly in the liver (the renal cortex contributes more during prolonged starvation). It is not a simple reversal of glycolysis: the 3 irreversible steps are replaced by 4 bypass reactions (PC + PEPCK together bypass step 10), costing 4 extra high-energy phosphates in exchange for making the whole pathway unidirectional.",
      "start_end": "Start: pyruvate (hepatocyte cytosol, derived from lactate/alanine/other precursors). End: free glucose (exported to blood via GLUT2).",
      "key_enzymes": [
        "PC",
        "PEPCK",
        "FBPase-1",
        "G6Pase",
        "MDH"
      ],
      "cells": "Hepatocytes (principal), renal cortical cells (enhanced during prolonged starvation), a small contribution from small-intestinal epithelium. Muscle, brain and adipose tissue cannot synthesize glucose net (they lack G6Pase; muscle also lacks PEPCK).",
      "compartment": "Cytosol (mostly) plus the mitochondrion (PC, malate shuttle) and the ER lumenal surface (G6Pase). This three-compartment distribution is an important feature distinguishing gluconeogenesis from glycolysis.",
      "interfaces": "With glycogen: the G6P produced by gluconeogenesis can enter glycogen synthesis or be exported via G6Pase (boundary label). With lactate: the Cori cycle — lactate made in muscle travels in blood to the liver, and after gluconeogenesis the liver exports glucose back to muscle (boundary). With alanine: the glucose–alanine cycle, in which muscle pyruvate is transaminated to alanine and carried to the liver (boundary). With the TCA cycle: OAA is the junction of the two pathways, supplying gluconeogenesis while also replenishing the TCA cycle (anaplerosis). With fatty acid oxidation: acetyl-CoA activates PC and supplies the ATP/NADH that gluconeogenesis requires.",
      "energy": "Net: 2 pyruvate + 4 ATP + 2 GTP + 2 NADH + 2 H⁺ + 4 H₂O → glucose + 4 ADP + 2 GDP + 6 Pi + 2 NAD⁺. Each glucose synthesized therefore costs 6 high-energy phosphates (4 ATP + 2 GTP) plus 2 NADH, whereas glycolysis nets only 2 ATP — the energy price paid for irreversibility. Breaking it down: PC consumes 2 ATP (one per pyruvate) and PEPCK 2 GTP; PGK running in reverse (3PG → 1,3-BPG) consumes 2 ATP; GAPDH running in reverse consumes 2 NADH; FBPase-1 and G6Pase are irreversible hydrolyses that make no ATP. The pathway's cellular ΔG ≈ −16 kJ/mol (unidirectional), even though the standard-state changes are not strongly exergonic: PC plus PEPCK together have ΔG°′ ≈ +0.9 kJ/mol, and their irreversibility in vivo comes from the very low [PEP] and [OAA].",
      "regulation": "Reciprocally regulated with glycolysis: (1) acetyl-CoA activates PC and simultaneously inhibits PDH, channelling pyruvate toward gluconeogenesis; (2) AMP inhibits FBPase-1 and activates PFK-1; (3) F-2,6-BP inhibits FBPase-1 and activates PFK-1 (the strongest switch); (4) glucagon/cAMP inactivates PFK-2 → F-2,6-BP falls, while transcription of PEPCK and G6Pase is upregulated; insulin does the opposite. Items (1)–(3) are rapid metabolite-level controls (this model retains the qualitative effects of (1) and (3)); item (4) is transcriptional/hormonal (not modelled — enzyme amounts are constant).",
      "note": "Key teaching points: (1) \"Bypass\" is not an optional route but a thermodynamic necessity — the in vivo ΔG of the glycolytic GK (−16.7), PFK-1 (−14.2) and PK (−31.4 kJ/mol standard; −33.4, −22.2 and −16.7 kJ/mol in vivo) steps means direct reversal would manufacture ATP from nothing, which is impossible; (2) of the 4 bypass enzymes, PC is mitochondrial, PEPCK and FBPase-1 are cytosolic, and G6Pase sits on the ER lumenal surface, so three-compartment cooperation and the malate shuttle are required; (3) fat (even-chain fatty acids) cannot give rise to glucose net (PDH is irreversible and there is no glyoxylate cycle), but glycerol and glucogenic amino acids can; (4) running glycolysis and gluconeogenesis simultaneously would create a futile cycle, which the reciprocal control by F-2,6-BP/AMP/acetyl-CoA avoids.",
      "refs": [
        "Lehninger 6e Ch14 p.568–575 (14.4 Gluconeogenesis) and Table 14–3 p.573 (sequence of reactions, overall equation, 6 high-energy phosphates)",
        "Lehninger 6e Ch14 p.571–572 (PC + PEPCK two-step ΔG°′ = +0.9, in vivo −25 kJ/mol)",
        "Lehninger 6e Ch15 p.605–606 (reciprocal regulation by F-2,6-BP, PFK-2/FBPase-2)",
        "Lecture slides Ch20 §1–§8 (3 steps differ, 7 shared; 6 high-energy phosphates; ΔG = −16 kJ/mol), Ch14 §10 (futile cycles)"
      ]
    }
  },
  "glossary": {
    "ATP": {
      "name": "ATP",
      "name_full": "adenosine 5′-triphosphate",
      "role": "The universal energy currency and phosphate donor of the cell. Hydrolysis of the γ-phosphate of ATP (ΔG°′ ≈ −30.5 kJ/mol, up to the −50 kJ/mol range inside cells) can drive endergonic reactions, such as the two phosphorylation steps of glycolysis (GK, PFK-1) and the PC step and reverse PGK step of gluconeogenesis. In this model ATP is made from ADP + Pi only by substrate-level phosphorylation (PGK, PK); oxidative phosphorylation is not included, and gluconeogenesis consumes ATP/GTP in the reverse direction.",
      "note": "Remember two numbers: ATP hydrolysis has ΔG°′ = −30.5 kJ/mol, and the ATP/ADP ratio (not the absolute concentration) is the main signal of energy state. ATP is also an allosteric inhibitor of PFK-1 and an inhibitor of PK; this design, in which a product inhibits substrate utilization, is a common mechanism of pathway self-limitation. Glycolysis nets 2 ATP per glucose, whereas complete oxidation could theoretically yield about 30–32 ATP, so the ATP yield of glycolysis is only a down payment."
    },
    "NAD": {
      "name": "NAD⁺/NADH",
      "name_full": "nicotinamide adenine dinucleotide (oxidized/reduced)",
      "role": "The only redox electron carrier of glycolysis. The GAPDH step oxidizes the aldehyde group of G3P while reducing NAD⁺ to NADH (2 NADH per glucose). NADH must be reoxidized (mitochondrial shuttle → respiratory chain, or pyruvate→lactate) for glycolysis to continue; in the gluconeogenic direction 2 NADH are consumed to reduce 1,3-BPG back to G3P. It carries a hydride ion (H⁻, equivalent to 2e⁻ + H⁺).",
      "note": "The total cellular pool of NAD⁺ is very small (of the order of 10⁻⁵ M), far less than the amount of glucose passing through within minutes, so it must be recycled — the fundamental reason why lactate fermentation is obligatory under hypoxia. NAD⁺ and NADP⁺ have different roles: NAD⁺ serves mainly catabolism (ATP production), NADPH mainly anabolism (reducing power). The cytosolic [NAD⁺]/[NADH] ratio is kept high (hundreds of fold), making the thermodynamic direction of the GAPDH step controllable."
    },
    "substrate-level-phosphorylation": {
      "name": "Substrate-level phosphorylation",
      "name_full": "substrate-level phosphorylation (direct phosphate transfer from a high-energy metabolite to ADP/GDP)",
      "role": "Direct transfer of a phosphate group from a high-energy phosphate compound to ADP (or GDP) to form ATP (or GTP), without ATP synthase, without O₂ and without a transmembrane proton gradient. Glycolysis has two such sites: the PGK step (1,3-BPG + ADP → 3PG + ATP) and the PK step (PEP + ADP → pyruvate + ATP), each occurring twice per glucose for 4 ATP in total; the PEPCK step of gluconeogenesis uses GTP as donor, the reverse use of the same chemical logic.",
      "note": "Difference from oxidative phosphorylation: the energy of substrate-level phosphorylation comes directly from the phosphate-transfer potential of the metabolite (hydrolysis of 1,3-BPG about −49, of PEP about −62 kJ/mol), it is not blocked by ATP synthase inhibitors such as oligomycin, and it needs no oxygen. GTP production by succinyl-CoA synthetase in the TCA cycle belongs to the same category. Glycolysis nets 2 ATP, but the payoff phase actually makes 4 ATP — do not forget the account of the 2 ATP invested."
    },
    "delta-G-standard": {
      "name": "ΔG°′",
      "name_full": "standard free-energy change (biochemical standard state)",
      "role": "The free-energy change at 298 K, 1 atm, pH 7.0, with all reactants and products (except H⁺) at 1 M (gases at 1 atm), in kJ/mol. ΔG°′ = −RT ln K′eq. It allows comparison of the intrinsic energetic tendency of each step and a judgment of whether that step can be regulated: steps with a strongly negative ΔG°′ are usually the irreversible steps and control points of a pathway (GK −16.7, PFK-1 −14.2, PK −31.4 kJ/mol).",
      "note": "Key point: the actual ΔG = ΔG°′ + RT ln Q, and intracellular concentrations are far from 1 M, so a positive ΔG°′ does not mean the reaction cannot proceed forward in vivo (aldolase +23.8 yet intracellular ΔG ≈ −6 to 0; PGK −18.8 yet near zero in vivo). Whether a step is near equilibrium in vivo is judged from ΔG (Lehninger Table 15–1 uses |ΔG| < 6 kJ/mol), which is the quantitative basis for describing glycolysis as seven near-equilibrium shared steps plus three irreversible regulated steps."
    },
    "allosteric-regulation": {
      "name": "Allosteric regulation",
      "name_full": "allosteric (allosteric/heterotropic) regulation",
      "role": "A regulator binds at a regulatory site of the enzyme (not the active center) and changes catalytic activity or substrate affinity (K0.5 or Vmax) by altering subunit conformation and interactions, giving a sigmoidal (cooperative) kinetic curve. Glycolytic examples: ATP and citrate inhibit PFK-1, while AMP/ADP/F-2,6-BP activate PFK-1; F1,6BP activates PK; AMP and F-2,6-BP inhibit FBPase-1; acetyl-CoA activates PC.",
      "note": "Two features of allosteric regulation: (1) it is fast (seconds, without changing enzyme amount); (2) the signal is the metabolite concentration itself, a kind of self-sensing of cell state. Note that allostery differs from covalent modification (phosphorylation), which is controlled by kinases/phosphatases; this model retains only the qualitative outcome of allosteric regulation (constant enzyme amount, no hormones). Distinguish Km from K0.5: the former applies to Michaelis enzymes, the latter to allosteric enzymes (the substrate concentration at half-maximal rate)."
    },
    "Km": {
      "name": "Km",
      "name_full": "Michaelis constant (Km)",
      "role": "The substrate concentration at which a Michaelis enzyme reaches half its maximal rate (in mM/µM), reflecting the apparent affinity of the enzyme for its substrate: the smaller the Km, the higher the affinity. For scale: hepatic GK has an S0.5 for glucose of approx. 8–10 mM (far above blood glucose, so the rate varies with glycemia), muscle HK I–III about the 0.1 mM order (already nearly saturated at physiological blood glucose); GLUT2 has a Kt ≈ 17 mM; FBPase-1 has a K0.5 for F1,6BP of approx. 5 µM (rising to >70 µM when inhibited by F-2,6-BP).",
      "note": "Two common misconceptions: (1) Km is not a binding constant (Km ≈ (k₋₁+k₂)/k₁, approximating Kd only when k₂ is very small); (2) Km alone cannot be used to judge physiological flux, it must be compared with the actual intracellular substrate concentration (the enzyme is most sensitive to concentration change when [S] ≈ Km, which is exactly why the S0.5 of GK of approx. 10 mM makes it a blood glucose sensor). Allosteric enzymes use K0.5, and a Hill coefficient n>1 indicates positive cooperativity (sigmoidal curve)."
    },
    "Keq": {
      "name": "K′eq",
      "name_full": "equilibrium constant (K′eq)",
      "role": "The ratio of product to reactant activities (concentrations) when a reaction reaches equilibrium. K′eq = exp(−ΔG°′/RT) corresponds one-to-one with ΔG°′: K′eq ≫ 1 means the product side predominates (exergonic), K′eq ≪ 1 means the reactant side predominates. The K′eq values of the seven shared steps of glycolysis mostly lie between 0.04 and 2000 (e.g. PGI ≈ 0.4, TIM ≈ 0.05, PGK ≈ 2×10³), corresponding to near equilibrium in vivo, whereas GK, PFK-1 and PK have very large K′eq values (10³–10⁴) and are still far from equilibrium in vivo, which is why they are the irreversible control points.",
      "note": "The mass-action ratio (Q) is the actual intracellular concentration ratio: the reaction runs forward when Q < K′eq and is near equilibrium when Q ≈ K′eq. Lehninger Table 15–1 lists both K′eq and the measured tissue Q, and comparing the two is a more reliable test of whether a step is near equilibrium in vivo than ΔG°′ alone. A counterintuitive example: the K′eq of PGK of approx. 2×10³ looks strongly product-favored, but the intracellular Q is also large (ATP/ADP and BPG concentrations are both low), so the step is in fact near equilibrium and is not a control point."
    },
    "gluconeogenic-bypass": {
      "name": "Gluconeogenic bypass",
      "name_full": "gluconeogenic bypass reactions (detours around the three irreversible glycolytic steps)",
      "role": "Glycolysis has three irreversible steps (GK, PFK-1, PK) with intracellular ΔG values of about −33, −22 and −17 kJ/mol, which cannot be reversed by changing concentrations; gluconeogenesis therefore uses other enzymes to go around them: (1) G6Pase hydrolyzes G6P (bypassing step 1); (2) FBPase-1 hydrolyzes F1,6BP (bypassing step 3); (3) the two steps PC + PEPCK (carboxylation–decarboxylation, bypassing step 10). The price of the bypass is 4 extra high-energy phosphates per glucose, in exchange for the one-way character of the whole pathway.",
      "note": "Strictly speaking, gluconeogenesis is three different steps and seven shared steps: four enzymes correspond to three bypass points (PC and PEPCK together bypass the single PK step), consistent with the presentation in the lecture slides Ch20. The bypass enzymes and their glycolytic counterparts are controlled reciprocally by the same set of signals (F-2,6-BP, AMP, acetyl-CoA), avoiding a futile cycle. When studying, be able to answer: which step bypasses which, why the bypass is unavoidable, and how many high-energy phosphates are consumed net."
    },
    "futile-cycle": {
      "name": "Futile cycle",
      "name_full": "futile cycle (substrate cycle)",
      "role": "When two oppositely directed pathways (such as PFK-1 and FBPase-1, GK and G6Pase, PK and PC+PEPCK) run simultaneously at appreciable rates, the net effect is hydrolysis of ATP to heat with no net change in material — the so-called futile cycle. This is physiologically acceptable and even useful (heat production, a buffer for rapid switching), but if uncontrolled it wastes energy. Cells open and close the two pathways reciprocally through signals such as F-2,6-BP (PFK-1 positive, FBPase-1 negative), AMP (PFK-1 positive, FBPase-1 negative) and acetyl-CoA (PC positive, PDH negative).",
      "note": "This model explicitly reports a substrate cycle flux index (cycle = 2·min(J_PFK-1, J_FBPase-1)), which shows directly that the two pathways are not perfectly mutually exclusive as blood glucose changes: at intermediate glucose levels a small flux may still run in both directions, as is the case in real hepatocytes (not an ideal switch). Note also the positive sense of the substrate cycle as distinct from a futile cycle: heat production in brown adipose tissue relies on a similar uncoupling/cycling mechanism."
    },
    "F26BP": {
      "name": "F-2,6-BP",
      "name_full": "fructose 2,6-bisphosphate (F-2,6-BP)",
      "role": "The strongest glycolysis/gluconeogenesis switch signal in liver, a regulator rather than an intermediate (it does not enter carbon flux). It is made by phosphorylation of the C2 position of F6P and degraded by dephosphorylation, both by the bifunctional enzyme PFK-2/FBPase-2. Actions: it activates PFK-1 (lowering the K0.5 for F6P from approx. 2 mM to 0.08 mM) and inhibits FBPase-1 (effective at 1 µM, and at 25 µM it raises K0.5 from 5 µM to >70 µM) — one molecule simultaneously turns glycolysis on and gluconeogenesis off.",
      "note": "Never confuse it with F1,6BP (a glycolytic intermediate): the phosphates of F-2,6-BP are at C2 and C6, its concentration is in the µM range, and it does not participate in energy production. Hormonal level: glucagon→cAMP→PKA phosphorylates PFK-2/FBPase-2→PFK-2 inactivated, FBPase-2 activated→F-2,6-BP falls→glycolysis off and gluconeogenesis on; insulin acts in reverse. The model retains only the metabolite signal blood glucose up → F-2,6-BP up, and does not model hormones."
    },
    "acetyl-CoA": {
      "name": "Acetyl-CoA",
      "name_full": "acetyl coenzyme A",
      "role": "The product of the pyruvate dehydrogenase complex (PDH), which enters the TCA cycle for oxidation; it is also a key fuel-abundance signal for gluconeogenesis. It controls the fate of pyruvate in both directions: it activates pyruvate carboxylase (PC, with a Ka of some tens of µM, an almost absolute dependence) while inhibiting PDH — so when fatty acid oxidation is vigorous (high acetyl-CoA) pyruvate is directed into gluconeogenesis rather than being oxidized away. It is also an allosteric inhibitor of PFK-1 and PK.",
      "note": "Mammals cannot convert acetyl-CoA net into glucose (PDH is irreversible and there is no glyoxylate cycle), so even-carbon fatty acids are not gluconeogenic precursors; fatty acid oxidation does supply ATP and NADH (energy), and the glycerol part can enter gluconeogenesis via DHAP. Acetyl-CoA also activates pyruvate carboxylase to replenish TCA intermediates (anaplerosis), its third role between the two pathways."
    },
    "PO-ratio": {
      "name": "P/O ratio",
      "name_full": "P/O ratio (phosphate/oxygen ratio)",
      "role": "The number of ATP molecules formed per oxygen atom consumed (½ O₂), a measure of the coupling efficiency of oxidative phosphorylation. Modern accepted values: NADH entering the respiratory chain via complex I gives a P/O ≈ 2.5, FADH₂ (complex II) ≈ 1.5. This model does not model the respiratory chain, but uses these values to convert the potential ATP yield of the 2 glycolytic NADH: 2 × 2.5 ≈ 5 ATP, plus the need to shuttle cytosolic NADH (2.5 for the malate–aspartate shuttle, 1.5 for the glycerol phosphate shuttle).",
      "note": "Common older textbook values of 3 and 2 (based on the integer assumption 1 NADH = 3 ATP) have been replaced by 2.5/1.5, computed from the c-ring proton count and ATP synthase stoichiometry — this is the source of the difference between 30 and 32 ATP per glucose fully oxidized. Everywhere this page discusses total ATP yield it notes that this model does not develop oxidative phosphorylation, to avoid confusion with the flux results of the model."
    }
  },
  "ki": {
    "2-DG": {
      "name": "2-DG",
      "name_full": "2-deoxy-D-glucose (2-DG)",
      "role": "A structural analog of glucose in which the C2 hydroxyl is replaced by hydrogen (deoxy); it is phosphorylated by hexokinase/glucokinase to 2-deoxyglucose 6-phosphate but cannot be isomerized further (it cannot form the enediol intermediate), so it accumulates intracellularly and feedback-inhibits hexokinase and glycolysis. It is a classic tool for studying glycolytic flux and cellular glucose uptake (and is the mechanistic relative of ¹⁸F-FDG PET imaging).",
      "note": "Target: HK / GK (a competitive substrate analog, not a classical allosteric inhibitor). This table gives no Ki/IC50 values; consult the primary literature for quantitative data. Note that 2-DG also inhibits glycosylation (via the GDP-mannose pathway), so effects in cell experiments are not entirely explained by inhibition of glycolysis."
    },
    "3-MPA": {
      "name": "3-MPA",
      "name_full": "3-mercaptopicolinic acid (3-MPA)",
      "role": "An inhibitor of PEP carboxykinase (PEPCK) that blocks the OAA→PEP step and thereby inhibits gluconeogenesis. It is often used in vitro and in animal experiments to distinguish PEPCK-dependent gluconeogenesis from the route in which pyruvate is carboxylated and enters the TCA cycle, and to test the contribution of gluconeogenesis to hepatic glucose output and fasting blood glucose (a fall in blood glucose after inhibition indicates that gluconeogenesis is involved).",
      "note": "Target: PEPCK (EC 4.1.1.32). This table gives no Ki values. Because PEPCK has cytosolic (PEPCK-C) and mitochondrial (PEPCK-M) isozymes, 3-MPA may inhibit them with different potency; when interpreting results, note which form the experimental system uses and the species difference (human liver is dominated by the C form)."
    },
    "S4048": {
      "name": "S4048",
      "name_full": "S4048 (glucose 6-phosphatase inhibitor)",
      "role": "An inhibitor of glucose 6-phosphatase (G6Pase) that blocks the final step G6P → glucose; it is used to lower hepatic glucose output experimentally and to study the relative contributions of gluconeogenesis and glycogenolysis to fasting blood glucose. It is a pharmacological tool acting at the last common exit: whether the carbon comes from glycogen or from gluconeogenesis, any output as free glucose must pass through G6Pase.",
      "note": "Target: G6Pase (EC 3.1.3.9). This table gives no IC50 values. Inhibitors of this class can cause side effects such as hepatic glycogen and lipid accumulation in animals (from accumulation of G6P and upstream intermediates), which also suggests that G6Pase is not a cost-free glucose-lowering target — consistent with the phenotype of glycogen storage disease type I."
    },
    "3-PO": {
      "name": "3-PO",
      "name_full": "PFK-1 inhibitor tool compounds (commonly abbreviated 3-PO in the literature)",
      "role": "A class of PFK-1 inhibitor tool compounds (the literature often uses 3-PO for PFK-1 inhibitors such as 3-(3-pyridinyl)-1-(4-pyridinyl)-2-propen-1-one), used in cells and animals to test how PFK-1 flux affects glycolysis and the metabolism of tumor or immune cells. They act at the flux-controlling point of glycolysis rather than as substrate analogs of any single step.",
      "note": "Target: PFK-1 (EC 2.7.1.11). This table gives no IC50 values. Beware a naming trap: in some university lecture slides 3-PO means 3-phosphoglycerate (abbreviated 3PG/3-PGA), a completely different meaning, so read the context carefully in the literature — PG3 in this model is the metabolite 3-phosphoglycerate, not an inhibitor."
    }
  }
};
