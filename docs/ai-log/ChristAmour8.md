# AI 使用记录（ChristAmour8）

## 我负责的部分

我负责代谢网络大作业第二组“案例与核对”的全部工作：编写并验证 `chemotherapy`（化疗药靶点）、`statins`（他汀）、`etc_inhibitors`（呼吸链抑制剂与解偶联）、`inborn_errors`（单酶缺陷遗传病）和 `fructose`（高果糖绕过 PFK-1）五个“检验”模式案例；新增肝果糖代谢小模块 `fructose`（`FRUt1r`、`KHK`、`FBA2`、`TRIOK`）及其结构式与注释；逐条核对主图 `central` 与尿素循环 `urea_cycle` 全部 39 个酶的 EC 编号（C1）；逐条对照 Lehninger 第 6 版核对全部 11 个模块 88 条调控注释（C2）。

## 2026-12-08 任务：B1 化疗药靶点（`chemotherapy`）

- 工具和模型：Google Antigravity（Gemini）
- 关键提示词：按 `docs/12-07 第二组任务说明（ChristAmour8）.md` 完成任务 B1，新建分支 `b-chemotherapy`，只修改 `data/cases.json` 中的 `chemotherapy` 条目与 `docs/ai-log/ChristAmour8.md`，所有内容用 `tools/textbook_grep.py` 对照 Lehninger 第 6 版核对。
- AI 做了什么：使用 `tools/textbook_grep.py` 检索并提取 Lehninger 第 6 版 p. 920、p. 923–925 及 p. 575 原文，编写了 `chemotherapy` 案例的 `summary`、氟尿嘧啶代表性 `effects`（`TMDS` 为 `block`，`dump` 升、`dtmp` 降）以及 4 步双语因果步骤（dTMP 合成与 THF 循环、FdUMP 自杀性抑制胸苷酸合酶、甲氨蝶呤竞争性抑制 DHFR、快速分裂细胞敏感性与副作用），并为第 3、4 步补充分步 `effects`（使图上按步高亮 `DHFR`/`GHMT2r`/`TMDS` 并在全图反应面板建立反链），同时清理了步骤正文中的内部反应 ID。
- 我核对和修改了什么：已通过脚本提取对照 Lehninger 6th Fig. 22-46、Fig. 22-47、Fig. 22-52、Fig. 22-53 与 p. 920–925 原文及课件 Ch22 slide 86/89/96；第 4 步关于正常快速分裂组织副作用的临床表述已明确标注“推断”。
- 还不确定的地方：建议推送 PR 前对照教材 Fig. 22-52 与 Fig. 22-53 原图再复核一遍机制图细节及第 4 步临床副作用推断表述。

## 2026-12-08 任务：B2 他汀（`statins`）

- 工具和模型：Google Antigravity（Gemini）
- 关键提示词：按 `docs/12-07 第二组任务说明（ChristAmour8）.md` 完成任务 B2，新建分支 `b-statins`，只修改 `data/cases.json` 中的 `statins` 条目与 `docs/ai-log/ChristAmour8.md`，对照 Lehninger 第 6 版及阅读材料核对。
- AI 做了什么：使用 `tools/textbook_grep.py` 提取 Lehninger 第 6 版 p. 861、p. 869–873（含 Fig. 21-34、Fig. 21-43、Fig. 21-44、Box 21-3）并检索阅读材料《The origin of the statins》背景；补全了 `statins` 的 `summary`、`effects`（`HMGCOAR` 为 `block`，`hmgcoa` 升、`mev__R` 降）及 5 步双语流程（限速步骤、竞争性抑制机制、SREBP 激活与 LDL 受体上调、发现史、多效获益与肌痛副作用），并说明图中只画到甲羟戊酸。
- 我核对和修改了什么：已对照教材 p. 869–873、Box 21-3 原文与课件 Ch21 slide 64–67 核对限速步、SREBP/Insig/SCAP 通路、远藤章（compactin）与 Merck（lovastatin）发现史及 30% 降胆固醇数据。
- 还不确定的地方：本地未找到课程阅读材料原文 PDF（《The origin of the statins》），发现史与机制主要依据 Lehninger Box 21-3 及网络检索摘要，建议推送前对照课程阅读原文 PDF 复核一遍细节（如具体真菌株与年份）。

## 2026-12-08 任务：B3 呼吸链抑制剂与解偶联（`etc_inhibitors`）

- 工具和模型：Google Antigravity（Gemini + Claude 复查）
- 关键提示词：按 `docs/12-07 第二组任务说明（ChristAmour8）.md` 完成任务 B3，新建分支 `b-etc-inhibitors`，只修改 `data/cases.json` 中的 `etc_inhibitors` 条目与 `docs/ai-log/ChristAmour8.md`，所有抑制剂与解偶联剂条目严格以 Lehninger 第 6 版及课件为准。
- AI 做了什么：使用 `tools/textbook_grep.py` 提取 Lehninger 第 6 版 p. 738–739（Table 19-4）、p. 741、p. 748–749（Fig. 19-19、19-20、19-21）、p. 757、p. 763（Fig. 19-36）并读取课件 `Summary of catabolism.pptx` slide 38 与 `Ch23.pptx` slide 23；编写了 `etc_inhibitors` 的 `summary`、以氰化物为代表的 `effects`（`CYOOm` 为 `block`，上游复合体和 `ATPS3m` 为 `down`，`LDH_L` 为 `up`）以及涵盖 7 类药物/蛋白的 7 步双语流程，并为全部 7 步补齐分步 `effects`（使分步切换可高亮复合体 I/III/IV、ATP 合酶、转位酶与解偶联上下游变化，并在全图对 `ATPtm` 等建立反链），同时清理了步骤正文中的内部反应 ID。
- 我核对和修改了什么：已对照教材 Table 19-4 及 p. 738–763 核对全部作用靶点与机制；第 3 步中细胞转向无氧糖酵解、`LDH_L` 上调已标明“推断”；删去苍术苷步跨区室易歧义的 `adp ↑` 以及解偶联两步易被误读为耗氧减少的 `o2 ↓` 代谢物标注，保留 `atp ↓` 与反应箭头；经检索 Lehninger 第 6 版第 19 章及课件均未提及叠氮化物（azide），按“教材没讲的不要写”原则未写入正文。
- 还不确定的地方：任务说明里提到了“氰化物、CO、叠氮化物（复合体 IV）”，但 Lehninger 第 6 版 Table 19-4 与课件中复合体 IV 抑制剂仅写氰化物和 CO、未见叠氮化物，需人工确认是否需要保留当前严谨写法或按课堂口头补充加入叠氮化物。

## 2026-12-08 任务：B4 单个酶缺陷的遗传病（`inborn_errors`）

- 工具和模型：Google Antigravity（Gemini）
- 关键提示词：按 `docs/12-07 第二组任务说明（ChristAmour8）.md` 完成任务 B4，新建分支 `b-inborn-errors`，只修改 `data/cases.json` 中的 `inborn_errors` 条目与 `docs/ai-log/ChristAmour8.md`，所有酶、疾病及治疗机制对照 Lehninger 第 6 版原文核对。
- AI 做了什么：使用 `tools/textbook_grep.py` 提取 Lehninger 第 6 版 p. 678–680（Fig. 17-12、Box 17-2）、p. 709–710（Fig. 18-13、Fig. 18-14）、p. 717–721（Table 18-2、Fig. 18-23–18-25）及 p. 724（Box 18-2）；补全了 `inborn_errors` 的 `summary`、以 PKU 为代表的 `effects`（`PAH` 为 `block`，`phe__L` 升、`tyr__L` 降）以及 5 步双语流程（苯丙酮尿症、尿黑酸尿症、I 型酪氨酸血症、甲基丙二酸血症、尿素循环酶缺陷与高氨血症），并为全部 5 步补齐分步 `effects`（使分步切换高亮各自阻断酶并在全图对 `HGNTOR`/`FUMAC`/`MMMm`/`CBPSam` 等建立反链），同时清理了步骤正文中的内部反应 ID。
- 我核对和修改了什么：已逐条核对教材 Table 18-2、Fig. 18-23、Fig. 17-12、Box 17-2、Box 18-2 及 p. 709–710 的疾病名称、缺失酶、积累产物与治疗机制（包括苯甲酸/苯丁酸排氮与氨甲酰谷氨酸）。
- 还不确定的地方：无明显存疑；建议推送 PR 前再扫一眼 Fig. 18-23 原图确认各型酪氨酸血症在通路上的位置。

## 2026-12-08 任务：B5 高果糖案例与 `fructose` 小模块

- 工具和模型：Google Antigravity（Gemini + Claude 复查）
- 关键提示词：按 `docs/12-07 第二组任务说明（ChristAmour8）.md` 完成任务 B5，新建分支 `b-fructose`，编写 `data/specs/fructose.json` 并用 `tools/new_map.py` 生成地图，补全 `data/reactions/fructose.json`、`data/metabolites.json` 中新增的 3 个代谢物（含结构式）及 `data/cases.json` 中的 `fructose` 案例，最后追加到 `docs/ai-log/ChristAmour8.md`。
- AI 做了什么：按 `dx 6600`、`dy 6000`、`recon1`、`stage 1`、`pathway glycolysis` 编写了 `data/specs/fructose.json` 并调用 `tools/new_map.py` 生成 `data/maps/fructose.escher.json`（含 `FRUt1r`、`KHK`、`FBA2`、`TRIOK`，方向设为自右向左 `[1930, 700]` → `direction: left`，使终点 `dhap_c` 与 `g3p_c` 面向 `central` 主图而不交叉）；补全 4 条反应的双语注释和 EC 编号、`fru`/`f1p`/`glyald` 三个代谢物的中英文名（对齐主图命名习惯，去掉 `D-` 前缀）及 ChEBI SMILES 结构式，以及 `fructose` 案例的 `summary`、`effects`（不标 `PFK`）和 4 步双语流程（清理步骤正文内部反应 ID）。
- 我核对和修改了什么：已对照 Lehninger 6th Fig. 14-11 及 p. 560–562 核对反应式、酶名和化学计量，用 `tools/check_ec.py fructose`、`tools/structures.py check` 与 `tools/changes.py KHK FBA2 TRIOK` 验证 EC、结构式与变化原子标记；将 `fru` 结构式统一为五元 D-果糖呋喃糖（`CHEBI:37721`，与 `f1p`、`f6p`、`fdp` 一致），使 `KHK` 的变化原子仅标记 C-1 羟基及引入的磷酸基；并将第 2 步中“绕过 PFK-1 导致碳流不受抑制”标明为“推断”。
- 还不确定的地方：本地未找到阅读材料原文 PDF（《High-fructose corn syrup enhances intestinal tumor growth in mice》），第 4 步研究细节依据检索到的 Goncalves et al. (*Science* 2019) 文献摘要编写，建议推送前对照课程阅读材料原文 PDF 核对实验细节；另 `FBA2`（果糖-1-磷酸醛缩酶 / 醛缩酶 B）与主图 `FBA` 同属 EC `4.1.2.13`，且 `data/tissues.json` 与上游 `data/cells.json`（均按规则未改动）当前按 `"pathways": ["glycolysis"]` 把糖酵解通路自动映射到全组织及 7 种细胞模型，因此会连带把 `fructose` 模块反应（`pathway: "glycolysis"`）标为全部表达/放入红细胞与神经元等细胞，建议合并后由 `siyuanj` 统一微调组织与细胞归属。

## 2026-12-08 任务：C1 核对 `central` 与 `urea_cycle` EC 编号

- 工具和模型：Google Antigravity（Gemini）
- 关键提示词：按 `docs/12-07 第二组任务说明（ChristAmour8）.md` 完成任务 C1，新建分支 `c1-ec`，运行 `python3 tools/check_ec.py central urea_cycle` 并逐条对照 ExPASy 官方名称与反应化学计量核对，结果记录到 `docs/ai-log/ChristAmour8.md`。
- AI 做了什么：运行 `python3 tools/check_ec.py central urea_cycle`（全部 39 条 EC 编号在 ExPASy 均有效、无作废或转移条目），并逐条把 EC 官方名称与 `data/reactions/central.json`、`data/reactions/urea_cycle.json` 中的酶名及地图反应化学计量进行了对照。
- 我核对和修改了什么：全部 39 条酶促反应（`central` 34 条、`urea_cycle` 5 条）的 EC 编号均准确对应其酶与反应式，无需修改：
  - `central`（34 条）：`HEX1` (`2.7.1.1`)、`PGI` (`5.3.1.9`)、`PFK` (`2.7.1.11`)、`FBA` (`4.1.2.13`)、`TPI` (`5.3.1.1`)、`GAPD` (`1.2.1.12`)、`PGK` (`2.7.2.3`)、`PGM` (`5.4.2.11`，2,3-DPG 依赖型)、`ENO` (`4.2.1.11`，phosphopyruvate hydratase)、`PYK` (`2.7.1.40`)、`LDH_L` (`1.1.1.27`)、`G6PDH2r` (`1.1.1.49`，NADP⁺ 依赖)、`PGL` (`3.1.1.31`)、`GND` (`1.1.1.44`，NADP⁺ 依赖脱羧型)、`RPI` (`5.3.1.6`)、`RPE` (`5.1.3.1`)、`TKT1`/`TKT2` (`2.2.1.1`)、`TALA` (`2.2.1.2`)、`PDHm` (`1.2.4.1`，复合体 E1 组分)、`CSm` (`2.3.3.1`)、`ACONTm` (`4.2.1.3`)、`ICDHxm` (`1.1.1.41`，NAD⁺ 依赖)、`AKGDm` (`1.2.4.2`，复合体 E1 组分)、`SUCOAS1m` (`6.2.1.4`，GTP/GDP 生成型，与反应式 `-1 gtp_m / +1 gdp_m` 一致)、`NDPK1m` (`2.7.4.6`)、`SUCD1m` (`1.3.5.1`，现行有效泛醌/FAD 还原型 EC)、`FUMm` (`4.2.1.2`)、`MDHm`/`MDH` (`1.1.1.37`)、`ASPTAm`/`ASPTA` (`2.6.1.1`)、`PPM` (`5.4.2.7`)、`PRPPS` (`2.7.6.1`)。
  - `urea_cycle`（5 条）：`ARGN` (`3.5.3.1`)、`ARGSL` (`4.3.2.1`)、`ARGSS` (`6.3.4.5`)、`CBPSam` (`6.3.4.16`，氨利用型 CPS I)、`OCBTm` (`2.1.3.3`)。
  - 命名差异说明：`ARGSS`（`6.3.4.5`）在 ExPASy 现名为 `argininosuccinate synthase`，Lehninger 第 6 版用 `Argininosuccinate synthetase`（反应消耗 ATP → AMP + PPi，按 Box 16-2 保持教材用名）；`PDHm`（`1.2.4.1`）与 `AKGDm`（`1.2.4.2`）为各自多酶复合体 E1 亚基的代表性 EC 编号。
- 还不确定的地方：无；全部 39 个 EC 编号均已通过 ExPASy 与化学计量核对。

## 2026-12-08 任务：C2 核对全部反应调控注释

- 工具和模型：Google Antigravity（Gemini + Claude 复查）
- 关键提示词：按 `docs/12-07 第二组任务说明（ChristAmour8）.md` 完成任务 C2，新建分支 `c2-regulation`，只修改反应注释中的 `regulation` 字段，逐条对照 Lehninger 第 6 版全文与图表索引核对全部 88 条调控注释的效应物、作用方向（`activate`/`inhibit`）及调控方式，结果记录到 `docs/ai-log/ChristAmour8.md`。
- AI 做了什么：编写脚本提取全部 11 个模块中的 88 条 `regulation` 注释（分布于 `aa_catabolism`、`beta_oxidation`、`central`、`gluconeogenesis`、`glycogen`、`lipid_synthesis`、`nucleotide`、`oxphos`、`urea_cycle` 共 24 个酶），并用 `tools/textbook_grep.py` 逐条检索 Lehninger 第 6 版对应页码（p. 575–580、602–626、653–656、679、701–709、759–762、840–842、869–873、889–892、914–919）进行原文核对。
- 我核对和修改了什么：
  - 全部 88 条现有调控的效应物与激活/抑制方向均可在 Lehninger 第 6 版中找到依据，**未发现方向写反或教材无依据的编造条目**；
  - 严格在 `regulation` 字段内补充/修正了 5 处细节以更贴合教材原文：
    1. `central.json` `G6PDH2r`：将 `NADPH` 抑制的 `mode` 由 `allosteric` 改为 `product` 并注明 `(Fig. 14-28, p. 580)`，同时补充 Lehninger p. 580 明写的 `NADP⁺` 变构激活条目；
    2. `central.json` `ICDHxm`：补充 `NADH` 产物/质量作用抑制条目（p. 655、Fig. 19-35）；
    3. `central.json` `PDHm`：`Ca²⁺` 激活补充脊椎动物肌肉收缩信号说明（Fig. 16-19、p. 655）；
    4. `central.json` `PRPPS`：`ADP` 与 `GDP` 抑制条目补充教材出处 `p. 915`；
    5. `central.json` `PFK`/`PYK`/`PDHm`/`CSm`/`ICDHxm`/`AKGDm`：补齐全部 22 条原有空白 `regulation.note`，并经对照 Lehninger 6th p. 604、607、654–655 原文逐句收紧表述（去掉教材该处未明写的亚基/Km/亲和力推论），使全库全部 91 条调控注释（原 88 条 + 本次新增 3 条）`note` 覆盖率达 100% 且严格忠于教材原文；
    6. `gluconeogenesis.json` `FBP26`：补充进食高碳水后木酮糖-5-磷酸经 PP2A 去磷酸化抑制 FBPase-2 的条目（p. 606、Fig. 15-20），与 `PFK26` 对齐。
- 还不确定的地方（遵循“不改 `regulation` 之外字段，在 PR 里列出”）：
  - `aa_catabolism.json` `GLUDym` 顶层 `ref` 只列了 `p. 701`，而 ADP 激活与 GTP 抑制在 `p. 702`；
  - `gluconeogenesis.json` `G6PPer` 顶层 `ref` 漏列 `p. 610`、`Table 15-5`、`Fig. 15-24`（其 `regulation.note` 内已引用）；
  - `nucleotide.json` `RNDR4` 的 `dATP` 注释仅写了在活性位点抑制，而教材 p. 919 同时说明少量 `dATP` 在底物特异性位点会促进嘧啶核苷酸（UDP/CDP）还原；
  - `central.json` `HEX1` 的 `G6P` 条目 `mode` 为 `allosteric`（教材 p. 602 原文同时称 “allosterically inhibited by their product”）。
