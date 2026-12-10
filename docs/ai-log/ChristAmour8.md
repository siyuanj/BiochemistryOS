# AI 使用记录（ChristAmour8）

## 我负责的部分

我负责代谢网络大作业第二组“案例与核对”的全部工作：编写并验证 `chemotherapy`（化疗药靶点）、`statins`（他汀）、`etc_inhibitors`（呼吸链抑制剂与解偶联）、`inborn_errors`（单酶缺陷遗传病）和 `fructose`（高果糖绕过 PFK-1）五个“检验”模式案例；新增肝果糖代谢小模块 `fructose`（`FRUt1r`、`KHK`、`FBA2`、`TRIOK`）及其结构式与注释；逐条核对主图 `central` 与尿素循环 `urea_cycle` 全部 39 个酶的 EC 编号（C1）；逐条对照 Lehninger 第 6 版核对全部 11 个模块 88 条调控注释（C2）。

## 2026-12-08 任务：B5 高果糖案例与 `fructose` 小模块

- 工具和模型：Google Antigravity（Gemini + Claude 复查）
- 关键提示词：按 `docs/12-07 第二组任务说明（ChristAmour8）.md` 完成任务 B5，新建分支 `b-fructose`，编写 `data/specs/fructose.json` 并用 `tools/new_map.py` 生成地图，补全 `data/reactions/fructose.json`、`data/metabolites.json` 中新增的 3 个代谢物（含结构式）及 `data/cases.json` 中的 `fructose` 案例，最后追加到 `docs/ai-log/ChristAmour8.md`。
- AI 做了什么：按 `dx 6600`、`dy 6000`、`recon1`、`stage 1`、`pathway glycolysis` 编写了 `data/specs/fructose.json` 并调用 `tools/new_map.py` 生成 `data/maps/fructose.escher.json`（含 `FRUt1r`、`KHK`、`FBA2`、`TRIOK`，方向设为自右向左 `[1930, 700]` → `direction: left`，使终点 `dhap_c` 与 `g3p_c` 面向 `central` 主图而不交叉）；补全 4 条反应的双语注释和 EC 编号、`fru`/`f1p`/`glyald` 三个代谢物的中英文名（对齐主图命名习惯，去掉 `D-` 前缀）及 ChEBI SMILES 结构式，以及 `fructose` 案例的 `summary`、`effects`（不标 `PFK`）和 4 步双语流程（清理步骤正文内部反应 ID）。
- 我核对和修改了什么：已对照 Lehninger 6th Fig. 14-11 及 p. 560–562 核对反应式、酶名和化学计量，用 `tools/check_ec.py fructose`、`tools/structures.py check` 与 `tools/changes.py KHK FBA2 TRIOK` 验证 EC、结构式与变化原子标记；将 `fru` 结构式统一为五元 D-果糖呋喃糖（`CHEBI:37721`，与 `f1p`、`f6p`、`fdp` 一致），使 `KHK` 的变化原子仅标记 C-1 羟基及引入的磷酸基；并将第 2 步中“绕过 PFK-1 导致碳流不受抑制”标明为“推断”。
- 还不确定的地方：本地未找到阅读材料原文 PDF（《High-fructose corn syrup enhances intestinal tumor growth in mice》），第 4 步研究细节依据检索到的 Goncalves et al. (*Science* 2019) 文献摘要编写，建议推送前对照课程阅读材料原文 PDF 核对实验细节；另 `FBA2`（果糖-1-磷酸醛缩酶 / 醛缩酶 B）与主图 `FBA` 同属 EC `4.1.2.13`，且 `data/tissues.json` 与上游 `data/cells.json`（均按规则未改动）当前按 `"pathways": ["glycolysis"]` 把糖酵解通路自动映射到全组织及 7 种细胞模型，因此会连带把 `fructose` 模块反应（`pathway: "glycolysis"`）标为全部表达/放入红细胞与神经元等细胞，建议合并后由 `siyuanj` 统一微调组织与细胞归属。
