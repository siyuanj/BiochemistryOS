# AI 使用记录（ChristAmour8）

## 我负责的部分

我负责代谢网络大作业第二组“案例与核对”的全部工作：编写并验证 `chemotherapy`（化疗药靶点）、`statins`（他汀）、`etc_inhibitors`（呼吸链抑制剂与解偶联）、`inborn_errors`（单酶缺陷遗传病）和 `fructose`（高果糖绕过 PFK-1）五个“检验”模式案例；新增肝果糖代谢小模块 `fructose`（`FRUt1r`、`KHK`、`FBA2`、`TRIOK`）及其结构式与注释；逐条核对主图 `central` 与尿素循环 `urea_cycle` 全部 39 个酶的 EC 编号（C1）；逐条对照 Lehninger 第 6 版核对全部 11 个模块 88 条调控注释（C2）。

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
