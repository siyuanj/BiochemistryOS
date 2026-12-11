<!--
Source of the final report; tools/report.py renders it to dist/report/report.md and drops this note.
Numbers (stat placeholders) and the generated blocks (gen:NAME comments) come from the project data;
names and student numbers come from report/members.local.json, which is not in Git.
Open items are marked with the word in capitals that tools/report.py --final looks for.
-->

# BiochemistryOS: A Metabolic Network That Grows, Can Be Tested, and Lets You Follow Atoms

**Biochemistry (2) (English), Comprehensive homework** · Lehninger *Principles of Biochemistry*, 6th edition

- Interactive network: <https://siyuanj.github.io/biochem-metabolic-network/>
- Offline single file (opens by double-click, no installation): `metabolic-network.html`, submitted with this report and also at <https://siyuanj.github.io/biochem-metabolic-network/metabolic-network.html>

In short, we built one network of {{stat.reactions}} reactions and {{stat.metabolites}} metabolites. It covers carbohydrates, lipids, amino acids and nucleotides, with the textbook's Fig. 15-1 as the starting reference, as the assignment suggests. Every reaction carries its enzyme, EC number (where one exists), pathway, growth step and a textbook reference, and the key enzymes also carry their regulation. Scripts check the chemistry and the references. You can read the network in five ways:

- grow it in thirteen steps, each driven by a physiological need;
- see the whole map;
- stress-test it with diseases and drugs;
- follow a labeled atom through it;
- see each reaction written into a drawn cell, in the compartment where it runs.

![Figure 1. The whole network in the Atlas app. Each pathway has its own color; the legend at the lower left explains the symbols, and the Dock at the bottom opens the other apps.](fig/fig1-atlas.png)

## 1. Team members

| Name | Student ID | Handle in the project |
|---|---|---|
| {{member.siyuanj.name}} | {{member.siyuanj.id}} | siyuanj |
| {{member.gjt.name}} | {{member.gjt.id}} | gjt |
| {{member.quanshengjie604-beep.name}} | {{member.quanshengjie604-beep.id}} | quanshengjie604-beep |
| {{member.ChristAmour8.name}} | {{member.ChristAmour8.id}} | ChristAmour8 |

## 2. Contributions

**{{member.siyuanj.name}} (siyuanj): direction, architecture, most of the network, integration.**
- Chose the overall direction: the metabolic network as the backbone of the whole course, with "grow" and "stress-test" built on top.
- Decided to build the framework first and then fill in details. Set up the GitHub repository (made public once the work was finished) and gave teammates self-contained tasks that the validation scripts check automatically.
- Working with AI coding agents (Section 5), built:
  - the data format, the validation scripts and the web page;
  - every module except the four built by teammates (below);
  - eleven of the sixteen cases;
  - isotope tracing, structural formulas, word roots, energy ledgers, tissue profiles, the cell view and the desktop-style interface.
- Wrote the task descriptions, coordinated the group, merged contributions and wrote this report.
- For the class presentation: made the slides (two looks from the same text and pictures) and the opening film.

**{{member.gjt.name}} (gjt): ideas, prototypes and the slides' final form.**
- Took part in the first brainstorming and wrote the group's vision document.
- Wrote part of the code, as prototypes: a hepatocyte flux-map demo, and a blood-glucose model of the seven steps shared by glycolysis and gluconeogenesis. The model is published unchanged as a standalone page, linked from the Library and from the fed–fasting case.
- Compiled two tables of the pathways and reactions taught in the course slides. Merged into our coverage checklist, they show which pathways the network still lacked and guided the last modules.
- For the class presentation: polished the slides (names, a slide on who does what in the presentation, and a shorter running order).

**{{member.quanshengjie604-beep.name}} (quanshengjie604-beep): plants and checking.**
- Built photophosphorylation and the Calvin cycle (light reactions, carbon fixation and light regulation) as growth step 7.
- Built the complete glyoxylate cycle in step 8, with the split at isocitrate explained.
- Built photorespiration across the chloroplast, peroxisome and mitochondrion.
- Checked the word-root etymologies that had no textbook source (74 entries; 45 rewritten or given a source) and the expected results of the tracing presets against the textbook figures and problems, recording evidence, numbering differences and items to fix.
- For the class presentation: gives the talk.

**{{member.ChristAmour8.name}} (ChristAmour8): cases and checking.**
- Wrote and validated five stress-test cases: chemotherapy targets, statins, respiratory-chain inhibitors and uncoupling, single-enzyme inborn errors, and high fructose bypassing PFK-1.
- Built the small liver fructose module (fructose uptake, fructokinase, aldolase B, triose kinase) with its structures and annotations.
- Checked the EC numbers of all 39 enzymes of the main map and the urea cycle, and all 88 regulation entries then in the network (11 modules), against the textbook.
- For the class presentation: wrote the speaker script.

## 3. Our approach

Most metabolic maps are drawn once and then looked at. Ours is built from data, and the same data can be read several ways. Each reading answers a different question a student asks.

### 3.1 One set of data, several ways to read it

The network lives in plain data files: maps in the open Escher format, one annotation per reaction, the growth steps, the cases, atom maps and tissue marks. A build script validates everything and packs it into one web page. The page shows the same network in five apps, so a fact is written once and shows up wherever it matters:

- **Grow:** the network in thirteen steps.
- **Atlas:** the whole map, with energy ledgers, tissues and word roots as tabs.
- **Stress-test:** cases and drugs.
- **Trace:** isotope labeling.
- **Cell:** the reactions written into a drawn cell (Section 3.7).

A **Details** window explains any metabolite or enzyme you click. A **Library** app holds the course-coverage checklist and the group members' own pages.

The page looks and works like a computer desktop:
- The apps sit in a Dock and open as windows over the map. A menu bar runs along the top.
- A search box (⌘K) finds any metabolite, enzyme, case, experiment or setting.
- There are right-click menus, notifications and a Help menu with a list of shortcuts.
- A **Settings** app sets the language and a light or dark theme.
- A **Files** app shows the data itself as folders, one per data file: modules, metabolites, growth steps, cases, tracer presets, energy ledgers, tissues and member pages. A last folder holds the user's own notes, which stay in the browser. Double-click an item, or drag it onto the map or onto an app in the Dock, and it opens where it belongs. Dropping a metabolite on *Trace*, for example, labels all its atoms.

Section 3.11 explains why we chose this form.

### 3.2 Growing the network from needs (Section 4.3)

The network does not appear all at once. It starts from the "currencies" ATP and NAD(P)H and grows in thirteen steps. Each step is driven by a need, for example:

- "glycolysis releases only a small part of the energy of glucose";
- "making glucose when fasting".

Each step answers five questions, which are exactly the three things the assignment asks for, told as a story:

1. **Need:** what the cell needs.
2. **Adds:** which pathway is added.
3. **Connects:** where it connects to what is already there.
4. **Conflict:** what problem the new pathway creates.
5. **Resolution:** how regulation solves it.

### 3.3 Testing the network with cases (Section 4.7)

A network is only useful if it explains what happens when something goes wrong. Each case marks reactions as faster, slower or blocked. It then shows which metabolites pile up or run out, step by step, with sources. The effects are curated from the textbook and the course readings; they are **not** computed by a simulation.

### 3.4 Following atoms (isotope tracing)

We numbered the carbon and nitrogen atoms of {{stat.tracing_metabolites}} metabolites and wrote an atom map for {{stat.tracing_maps}} reactions. You can put ¹⁴C or ¹⁵N on any atom and step forward to see where it goes. You can also step backwards to ask where an atom came from. There are {{stat.tracing_presets}} presets, each reproducing a textbook problem or a classic experiment (Section 4.8). The script checks the {{stat.tracing_expectations}} stated conclusions against the propagation every time the data change.

### 3.5 Energy ledgers computed from the network

For each route (glycolysis, complete oxidation of glucose or palmitate, the urea cycle, two substrate cycles, …), we list only the reactions and the species allowed in or out. The script then:

1. solves for each reaction's coefficient so that all intermediates cancel;
2. adds up the equations;
3. converts the result to ATP equivalents with the textbook's P/O ratios.

All {{stat.ledgers}} routes reproduce the textbook overall equation or ATP yield (Section 4.9).

### 3.6 Tissues

The same map can be switched to liver, skeletal muscle, white adipose tissue, brain or erythrocyte. Each profile marks what the tissue mainly does and what it lacks, with the textbook's reason and page.

### 3.7 Reactions inside a cell

A map shows how reactions connect, but not where in the cell they happen. The **Cell** app writes the same reactions into a drawn cell, the way the textbook draws the liver's pathways inside a hepatocyte (Figs. 23-12 to 23-14; Figure 3 here).

- **Where each reaction goes:** a reaction is written in the compartment that holds its metabolites: glycolysis in the cytosol, the citric acid cycle in the mitochondrial matrix. Transporters and the respiratory complexes sit on the membrane they cross, as small capsules in the color of their pathway. The compartments come from the annotation of the metabolic models (RECON1 and others), not from our own judgment.
- **Real protein shapes:** in the animal cells, seven membrane proteins are drawn as their outline seen from the side, traced from a structure in the Protein Data Bank: Complexes I, III and IV, ATP synthase, the ADP/ATP carrier, GLUT1 and MCT1. A script finds the membrane from the transmembrane helices that RCSB annotates (from OPM and PDBTM), tells the matrix or cytosolic side from one subunit whose side is known (for ATP synthase, the α subunits of F1), and traces the outline of the projected atoms. The outlines are drawn to one scale, so Complex I comes out about four times as wide as GLUT1. The plant cell keeps the capsules, because these structures are of animal proteins. The Details window draws the same outline at 1 pixel per ångström, Complex II's as well, with the PDB entry, the species, the method and the paper.
- **How it is written:** each reaction is an equation with the enzyme over the arrow, as in a textbook pathway figure, and steps that follow on join into one line: glucose → G6P ⇌ F6P → F1,6BP. The other substrates (+) and products (→) are written in small print under the arrow; a double arrow marks a reversible step. Where a step has two products, the line follows the carbon skeleton, counted from the atom maps of Section 3.4: XMP goes on to GMP, not to the glutamate left over from glutamine. Clicking a step or a metabolite name selects it, as on the map.
- **Seven cells:** a generic animal cell, a hepatocyte, a skeletal muscle fiber, a white adipocyte, a neuron, an erythrocyte and a leaf mesophyll cell. The cell of a tissue takes over its profile from Section 3.6: the tissue's main jobs are drawn in bold and what it lacks is struck through. A mature erythrocyte has no mitochondria and no endoplasmic reticulum (p. 163), so their reactions are drawn outside the cell and struck through. The animal cells leave out photosynthesis, the glyoxylate cycle and nitrogen fixation, each with the textbook's reason.
- **The drawing:** the cells and organelles are simple shapes that the program draws around the text, colored after the textbook's Fig. 1-7. It is a schematic: each organelle is drawn once, and far larger than it is, to make room for the reactions.

### 3.8 Reading enzyme names

Enzyme names are systematic, and the course asked us to read Box 16-2 on names that are easily confused. The Details window splits every name into morphemes with their meaning, for example *de-hydrogen-ase*, and adds the Box 16-2 distinctions (synthase vs. synthetase, phosphorylase vs. phosphatase, …). Clicking a morpheme highlights every enzyme and metabolite whose name contains it. {{stat.roots_used}} morphemes split all {{stat.roots_words}} words in our names.

### 3.9 Correctness checked by machine, sources checked by people

Every push to the repository runs the same checks, and the page is published only if they pass:

- each reaction's element balance ({{stat.balanced}} reactions);
- each structural formula against its molecular formula ({{stat.structures}} structures, taken from ChEBI);
- each atom map one-to-one;
- each energy ledger against the textbook;
- each tracing conclusion;
- each figure or table cited, which must exist in an index of the textbook's figures.

The facts themselves come from the textbook, located with a full-text search script that reports the printed page number. The EC numbers of the later modules were checked against the ExPASy enzyme database; those of the central map and the urea cycle are being checked by a group member. What only a person can judge is listed in Section 5.5.

### 3.10 Built on public resources

The layout of the central map comes from the Escher map "RECON1.Glycolysis TCA PPP". Stoichiometry and formulas come from the RECON1 human metabolic model. A few reactions that RECON1 lacks come from other models in the BiGG database, or were written from the textbook's overall equation and balanced by hand. Structures come from ChEBI. The protein outlines come from eight PDB entries, oriented with RCSB's transmembrane annotations. All sources are listed in Appendix B.

### 3.11 Why a desktop: the cell as an operating system

We wanted the page to feel like "a biochemistry operating system" (Section 5.2). The comparison also runs the other way: a cell does many of the jobs an operating system does. Four parallels are worth drawing, and the network shows each of them.

1. **Regulation is scheduling.** An operating system decides which programs run and when, so that two of them do not undo each other's work. A cell does the same with pathways.
   - Glycolysis and gluconeogenesis are regulated reciprocally, so that both do not run at full speed at once (pp. 574–575; Fig. 15-13).
   - Fructose 2,6-bisphosphate and AMP turn PFK-1 on and FBPase-1 off (p. 604; Figs. 15-16 to 15-18).
   - Malonyl-CoA keeps newly made fatty acids out of β oxidation (p. 679; Fig. 17-13).
   - In the network: the table of signals in Section 4.5, and the two substrate cycles in Section 4.9. Those cycles price what it costs when both directions run, like two programs wasting time undoing each other.
2. **ATP and NAD(P)H are shared resources.** Programs share one memory and one processor; pathways share one pool of ATP and of reduced cofactors.
   - ATP is the energy currency that links catabolism to anabolism (pp. 517, 523).
   - The reduced cofactors are kept apart by purpose, like separate quotas. NAD⁺ mostly accepts electrons in catabolism, and NADPH mostly gives them in biosynthesis (p. 533). In the cytosol of a hepatocyte, [NADPH]/[NADP⁺] is about 75, while [NADH]/[NAD⁺] is far smaller (p. 839). Oxidation and reductive synthesis can therefore run in the same cytosol.
   - In the network: growth starts from these currencies (Section 3.2), the energy ledgers count them (Section 4.9), and the *Cofactors* switch shows or hides them.
3. **Compartments and transporters are isolation and permissions.** An operating system gives each program its own memory, and data cross only through defined calls. A membrane does the same.
   - The inner mitochondrial membrane lets neither NADH nor acetyl-CoA through (pp. 758, 840).
     - Cytosolic NADH reaches the respiratory chain only indirectly. The malate–aspartate shuttle carries its reducing equivalents into the matrix (Fig. 19-31). The glycerol 3-phosphate shuttle hands its electrons to ubiquinone (Fig. 19-32).
     - Acetyl groups leave as citrate (Fig. 21-10).
     - ATP leaves through the adenine nucleotide translocase (Fig. 19-30).
   - Fatty acids of 14 or more carbons cannot cross on their own; they need the carnitine shuttle (p. 670). Malonyl-CoA inhibits its first enzyme, carnitine acyltransferase I, while fat is being made (p. 679). A permission is withdrawn for as long as using it would undo the cell's work.
   - Fig. 21-8 shows how lipid metabolism is split between cytosol, mitochondria and endoplasmic reticulum.
   - In the network: the shaded compartments, the transport reactions, and a metabolite drawn once in each compartment where it occurs (Section 4.2).
4. **Tissues are differently configured machines.** One operating system runs on machines with different hardware and settings. The cells of the body carry the same genes, but each tissue runs a different part of the network (the "division of labor", p. 939; Fig. 23-11).
   - Muscle and adipose tissue lack glucose 6-phosphatase, so they cannot turn the glucose 6-phosphate from their glycogen into glucose. Unlike the liver, they give no glucose to the blood (p. 615).
   - Erythrocytes have no mitochondria, so they make lactate even when oxygen is present (p. 563).
   - In the network: the tissue switch (Section 3.6) keeps the map and changes only what is marked as active or missing.

**Where the comparison stops.** An operating system has a kernel that makes the decisions. A cell has none:
- In most pathways, control of flux is shared among several enzymes rather than held by one (p. 596; Box 15-1).
- Each enzyme answers to the concentrations around it, and hormones reset many enzymes at once (Section 4.5, pattern 4). A cell's "schedule" is the sum of these.

The map is drawn the same way: there is no central control panel, and each ⊕ or ⊖ sits on the enzyme it acts on.

## 4. The network explained

### 4.1 Scope

<!-- gen:scope -->

The modules are:

- the central map: glycolysis, lactate fermentation, the pentose phosphate pathway, PDH and the citric acid cycle, the malate–aspartate shuttle;
- the urea cycle;
- oxidative phosphorylation;
- fatty acid oxidation, with peroxisomal catalase;
- ketone bodies;
- lipid synthesis: fatty acids and cholesterol;
- triacylglycerol and phospholipid synthesis (phosphatidic acid, diacylglycerol, CDP-diacylglycerol, phosphatidylcholine);
- glycogen, with the branching and debranching enzymes;
- gluconeogenesis;
- fructose and galactose entering glycolysis;
- ethanol fermentation (yeast);
- the 2,3-BPG shunt of erythrocytes;
- phosphocreatine and creatine kinase;
- amino acid catabolism;
- amino acid synthesis, with nitrogen fixation;
- nucleotide synthesis;
- plant pathways: the light reactions and the Calvin cycle, photorespiration, the glyoxylate cycle, and starch and sucrose synthesis with the triose phosphate/Pi translocator.

### 4.2 How to read the map

- **Symbols:**
  - A **circle** is a metabolite. Large circles are main metabolites; small ones are cofactors (ATP, NADH, CoA, …), drawn next to each reaction and hidden with the *Cofactors* switch.
  - Each reaction is an **arrow** colored by its pathway.
  - **★** marks a key enzyme or control point.
  - **⊕/⊖** marks activation or inhibition, hidden with the *Regulation* switch.
  - Shaded areas are compartments: the mitochondrial matrix and the endoplasmic reticulum.
- **Selecting:** clicking a metabolite or enzyme keeps it and its direct neighbors bright and opens the Details window. That window shows the equation, the molecular-formula equation with its element check, the structural-formula equation, the regulation with sources, the atom map, the word roots and the cases the item appears in.
- **Same metabolite in several places:** a metabolite that appears in several compartments or modules is drawn once per place. Selecting it highlights the reactions of every copy.

![Figure 2. The Details window of phosphofructokinase-1, scrolled to the equation drawn in structures (yellow dots mark the atoms that change), the atom map used for tracing, and the regulation.](fig/fig2-details.png)

- **Reading the cell view (Figure 3):**
  - Each compartment lists its reactions under the name of their pathway, in the pathway's color.
  - An arrow with an enzyme over it is one reaction; a double arrow is reversible. Small print under the arrow gives the other substrates (+) and products (→).
  - Capsules and outlines on a membrane are transporters and respiratory complexes; an outline is the protein's shape in its PDB structure, matrix or cytosolic side inward.
  - In the cell of a tissue, a bold arrow with the enzyme underlined is a main job the textbook names, and a dashed red arrow with the enzyme struck through is something the tissue lacks. The other reactions stay faint, which is not a claim either way.
  - The Cell window lists the compartments; clicking one zooms the drawing to it.

![Figure 3a. The hepatocyte in the Cell app: nucleus, endoplasmic reticulum, a peroxisome (with catalase), mitochondrion and glycogen granules, with the reactions written into the cytosol, the matrix and the membranes.](fig/fig3a-cell.png)

![Figure 3b. The same cell zoomed to the mitochondrion. β oxidation, ketone body synthesis and the first urea-cycle steps are drawn bold as main jobs of the liver; thiophorase is struck through, because the liver lacks it (p. 687). Complexes I, III and IV and ATP synthase on the inner membrane are outlines traced from their PDB structures.](fig/fig3b-mito.png)

### 4.3 The thirteen steps

<!-- gen:stages -->

### 4.4 Key enzymes and their regulation (requirement 1)

Every reaction that the textbook treats as a control point (★), or that has documented regulation, is listed with its effectors. The mode is one of these:

- allosteric;
- covalent (phosphorylation, adenylylation);
- hormonal (via a second messenger);
- transcriptional;
- product or substrate inhibition;
- sequestration.

<!-- gen:key_enzymes -->

### 4.5 Coordinated regulation of oxidation and biosynthesis (requirement 2)

The table below is computed from the regulation entries above. It lists every signal that acts on two or more reactions, so the pattern of coordination can be read off directly. Signals that activate some steps and inhibit others come first: these are the ones that switch the cell between burning and building.

<!-- gen:signals -->

Four patterns can be read off the table:

1. **Opposite enzymes get opposite signals.**
   - Fructose 2,6-bisphosphate and AMP activate PFK-1 and inhibit FBPase-1.
   - Insulin and glucagon move glycogen synthase and glycogen phosphorylase in opposite directions, and also PFK-2 and FBPase-2.
   - A pathway and its reverse therefore do not run at full speed together. The two substrate cycles in Section 4.9 show what each turn would cost if they did.
2. **The energy charge sets the pace of oxidation.**
   - ATP and NADH inhibit glycolysis, PDH and the citric acid cycle; ADP and AMP activate them, and ADP also drives ATP synthase.
   - AMP inhibits FBPase-1, so gluconeogenesis waits while energy is low.
   - ATP activates two biosynthetic enzymes, aspartate transcarbamoylase and ribonucleotide reductase.
3. **Intermediates redirect carbon.**
   - Citrate inhibits PFK-1 and activates acetyl-CoA carboxylase.
   - Acetyl-CoA inhibits PDH and pyruvate kinase and activates pyruvate carboxylase.
   - Malonyl-CoA, the product of acetyl-CoA carboxylase, inhibits carnitine acyltransferase I (Section 4.4). Fatty acids being made are therefore not oxidized at the same time (Step 10).
4. **Hormones and AMPK switch whole programs.**
   - Insulin and glucagon act in opposite directions on every hormone-controlled step in the table: glycolysis versus gluconeogenesis, glycogen synthesis versus breakdown, and fatty acid and cholesterol synthesis.
   - AMPK, the energy sensor, inhibits acetyl-CoA carboxylase and HMG-CoA reductase.

Biosynthetic pathways are also held back by their own end products. GMP, AMP, IMP and CTP feed back on the first committed steps of nucleotide synthesis; dATP inhibits ribonucleotide reductase; and the end products of glutamine metabolism inhibit glutamine synthetase.

### 4.6 Where pathways meet (requirement 3)

A metabolite that takes part in reactions of several pathways is where those pathways meet. The table lists every metabolite shared by at least three pathways. Transport steps and cofactors are not counted. Following these junctions is the quickest way to see how carbohydrate, lipid, amino acid and nucleotide metabolism form one network.

<!-- gen:hubs -->

- **Pyruvate and glucose 6-phosphate are the carbohydrate junctions.**
  - Pyruvate can go to lactate, acetyl-CoA, oxaloacetate (for gluconeogenesis) or alanine (Steps 1, 3, 6 and 8). Malic enzyme also makes it from malate while supplying NADPH for fatty acid synthesis (Step 10).
  - Glucose 6-phosphate is shared by glycolysis, the pentose phosphate pathway, gluconeogenesis and glycogen metabolism (Steps 2 and 9).
- **Acetyl-CoA joins fat to carbohydrate.** β-Oxidation and PDH both make it, and fatty acid and cholesterol synthesis start from it (Steps 5 and 10). The link runs one way only: animals cannot make net glucose from acetyl-CoA (Step 8). The palmitate tracing experiment in Section 4.8 shows label reaching glucose without any net synthesis.
- **Nitrogen enters through the citric acid cycle.**
  - The cycle intermediates α-ketoglutarate, oxaloacetate, fumarate and succinyl-CoA link amino acid catabolism and the urea cycle to it (Step 6).
  - Glutamate, glutamine and aspartate carry nitrogen into amino acid and nucleotide synthesis.

### 4.7 Cases

<!-- gen:cases -->

### 4.8 Isotope-tracing experiments

<!-- gen:presets -->

### 4.9 Energy ledgers

<!-- gen:ledgers -->

### 4.10 Simplifications and limits

- **Merged steps:**
  - In gluconeogenesis, the reversible steps of glycolysis run in reverse and are drawn as one merged arrow. The mitochondrial PEP carboxykinase route is not drawn.
  - The ten steps from PRPP to IMP are merged into one reaction.
  - A few other multistep conversions are drawn as one arrow and labeled as merged.
- **Respiratory chain:** drawn at the level of complexes, with ATP synthase written for a fixed number of protons.
- **Organisms:** nitrogen fixation and glutamate synthase come from bacteria and plants. Some regulation (glutamine synthetase, aspartate transcarbamoylase, ribonucleotide reductase) is described in the textbook for *E. coli* or other bacteria, and the reaction notes say so.
- **Model versus textbook:** dihydroorotate dehydrogenase passes its electrons to ubiquinone, as in the RECON1 model of the human enzyme; the textbook names NAD⁺. The reaction note explains the difference.
- **One species for a family:** triacylglycerol and phospholipid synthesis is drawn with palmitoyl chains only, because the model's generic R groups cannot be balanced. Glycogen and starch are counted one glucose residue at a time.
- **Not yet drawn:** salvage pathways, nucleotide degradation, the synthesis of the essential amino acids, fatty acid elongation and desaturation, and plasma lipoproteins.
- **Cases:** results are curated, not simulated. Where a statement is an inference rather than a direct quotation, the case says so.

## 5. How AI tools helped

Each member worked with an AI tool of their own choice and kept a log in the same format in `docs/ai-log/`:
- **siyuanj:** Claude Code, described in 5.1–5.4; OpenAI Codex and Google Antigravity for one independent code review and a few late features.
- **quanshengjie604-beep:** OpenAI Codex with Python, to build the plant modules from the textbook figures, and to check the etymology notes (with an English etymology dictionary and IUPAC naming sources) and the tracing presets.
- **ChristAmour8:** Google Antigravity (Gemini, with Claude as a second reviewer), to write the five cases and the fructose module and to check EC numbers and regulation. Every claim was pulled from the textbook with our search script; a statement that is an inference rather than a textbook fact is labeled as one, and an inhibitor the task mentioned but the textbook does not (azide) was left out.

### 5.1 Tools

- **AI agent:** an AI coding agent (Claude Code, desktop app), run mostly with Claude Fable 5.2 and Claude Opus 5.5.
- **Connected to:**
  - the course website, read only, to read the assignment and the slides' keyword pages;
  - the textbook text, through our own full-text search script;
  - a built-in browser, for testing the page;
  - the GitHub command line;
  - the public BiGG, ChEBI and ExPASy databases;
  - email and Slack, to read teammates' messages and to send the task descriptions. A person approved each email before it was sent.
- **Logs:** every member keeps a log of prompts and of what the AI did and what was checked, in `docs/ai-log/`. This section summarizes them.

### 5.2 Who decided what

**People decided:**
- the direction (the network as the backbone, growing and stress-testing on top);
- which features to build (tracing, formulas, structures, word roots, the desktop interface);
- how to divide the work;
- whether to send each message to teammates.

Typical prompts were short and about goals, for example:
- "我觉得代谢网络是本手 就是串起来整个课程的内容" (the metabolic network is the fundamental move that ties the whole course together);
- "把同位素示踪功能加上" (add isotope tracing);
- "我希望这个像一个生化操作系统一样" (I want this to feel like a biochemistry operating system).

**The AI did:**
- proposed options;
- surveyed public data sources and chose the Escher format and the RECON1 model;
- wrote the data format, validation scripts, map generator and web page;
- drafted reaction annotations, growth-step texts, cases, atom maps and word-root notes;
- searched the textbook for every claim and recorded the page.

### 5.3 How AI output was checked

Anything the AI wrote from memory was treated as unverified until it was checked. Each kind of output had its own check:

- **Chemistry:** element balance, structure against formula, one-to-one atom maps, energy ledgers. These scripts run on every change. The newer validators (energy ledgers, tissue marks, case steps) were each tested with five or six deliberately wrong inputs to make sure they reject them.
- **Textbook facts:** every regulation entry, number and case statement carries a page or figure. Figures and tables must exist in an index of the book, and quotations were found with the full-text search script.
- **EC numbers:** those of the first 50 reactions were written from memory; a group member then checked the 39 enzymes of the main map and the urea cycle against ExPASy and the reaction equations and found no error. Every later one was checked against ExPASy when it was added.
- **The page:** opened in a browser at desktop and phone widths after every change. When structures were added, every reaction and metabolite was opened once.

### 5.4 Mistakes the AI made, and how they were caught

- A cited figure was wrong: folate regeneration is Fig. 22-47, not 22-52. Caught by reading the caption of every cited figure.
- A first-draft definition of *lyase* contradicted Box 16-2. *Pyrophosphorylase* had been given the definition of *phosphorylase*, but Fig. 15-31 explains it is named for its reverse reaction. Caught by checking the naming notes against the textbook text.
- Two morphemes with the same spelling split some names wrongly. Found and fixed in the AI's own review of the splits.
- The palmitate ledger did not balance because carnitine was not allowed to leave, and the gluconeogenesis ledger was missing phosphoglucose isomerase. Caught because the solver could not cancel the intermediates.
- A tissue entry (malic enzyme in adipose tissue) had no textbook passage behind it and was removed.
- A diabetes-case draft stated that PEPCK and glucose 6-phosphatase expression rises without a direct source. It was relabeled as an inference from Table 23-3, and a page number was corrected.
- The structure parser added a hydrogen to aromatic nitrogens. ChEBI's SMILES for 20 nucleotides and folates also lack a ring N–H. Both showed up as mismatches between the formula computed from the structure and the model's formula. The fix adds the missing hydrogen only next to a C=O, and only where the formula then matches exactly.
- In coordinating the group, the AI assumed which classmate had made a prototype. A classmate's reply showed this was wrong, and the tasks were reassigned before any work was lost.

### 5.5 What group members checked, and what is still open

- **Checked by group members with their own AI tools (Section 2):** the EC numbers of the main map and the urea cycle, all 88 regulation entries then in the network, the etymology notes that had no textbook source, and the expected results of the tracing presets against the textbook figures and problems. Every difference they found was fixed before merging.
- **Still open:** content added in the last two days (the newest reactions, tracing presets, energy ledgers and flashcards) was drafted by an AI from the textbook and cross-checked by a second, independent AI run against the textbook text, not yet by a person.

The simplifications in Section 4.10 are our own decisions and are open to the teacher's correction.

## Appendix A. Reproducing the network

With Python 3.9 or later and nothing else installed:

```
python3 tools/build.py --check --require-complete all   # validate everything; the last line must be OK
python3 tools/build.py --single                          # write the offline single file
python3 tools/report.py                                  # regenerate this report from the data
```

## Appendix B. Data sources

- Lehninger *Principles of Biochemistry*, 6th edition, and the course slides: enzymes, regulation, numbers and all statements.
- Escher map "RECON1.Glycolysis TCA PPP" (MIT License): layout of the central map.
- RECON1 model, BiGG database: stoichiometry, names and molecular formulas.
- ChEBI: structures, in the charged form near pH 7.
- Protein Data Bank (RCSB PDB; entries are CC0): the structures behind the protein outlines, 5XTD (Complex I, human), 1ZOY (Complex II, pig), 5XTE (Complex III, human), 5Z62 (Complex IV, human), 6ZPO (ATP synthase, cow), 1OKC (ADP/ATP carrier, cow), 4PYP (GLUT1, human) and 6LZ0 (MCT1 with basigin, human); RCSB's membrane-segment annotations, from OPM and PDBTM, for their orientation.
- ExPASy ENZYME: EC numbers.
- SmilesDrawer 2.1.7 (MIT License): drawing structures in the page.
