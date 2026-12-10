# AI 使用记录（ChristAmour8）

## 我负责的部分

我负责代谢网络大作业第二组“案例与核对”的全部工作：编写并验证 `chemotherapy`（化疗药靶点）、`statins`（他汀）、`etc_inhibitors`（呼吸链抑制剂与解偶联）、`inborn_errors`（单酶缺陷遗传病）和 `fructose`（高果糖绕过 PFK-1）五个“检验”模式案例；新增肝果糖代谢小模块 `fructose`（`FRUt1r`、`KHK`、`FBA2`、`TRIOK`）及其结构式与注释；逐条核对主图 `central` 与尿素循环 `urea_cycle` 全部 39 个酶的 EC 编号（C1）；逐条对照 Lehninger 第 6 版核对全部 11 个模块 88 条调控注释（C2）。

## 2026-12-08 任务：B3 呼吸链抑制剂与解偶联（`etc_inhibitors`）

- 工具和模型：Google Antigravity（Gemini + Claude 复查）
- 关键提示词：按 `docs/12-07 第二组任务说明（ChristAmour8）.md` 完成任务 B3，新建分支 `b-etc-inhibitors`，只修改 `data/cases.json` 中的 `etc_inhibitors` 条目与 `docs/ai-log/ChristAmour8.md`，所有抑制剂与解偶联剂条目严格以 Lehninger 第 6 版及课件为准。
- AI 做了什么：使用 `tools/textbook_grep.py` 提取 Lehninger 第 6 版 p. 738–739（Table 19-4）、p. 741、p. 748–749（Fig. 19-19、19-20、19-21）、p. 757、p. 763（Fig. 19-36）并读取课件 `Summary of catabolism.pptx` slide 38 与 `Ch23.pptx` slide 23；编写了 `etc_inhibitors` 的 `summary`、以氰化物为代表的 `effects`（`CYOOm` 为 `block`，上游复合体和 `ATPS3m` 为 `down`，`LDH_L` 为 `up`）以及涵盖 7 类药物/蛋白的 7 步双语流程，并为全部 7 步补齐分步 `effects`（使分步切换可高亮复合体 I/III/IV、ATP 合酶、转位酶与解偶联上下游变化，并在全图对 `ATPtm` 等建立反链），同时清理了步骤正文中的内部反应 ID。
- 我核对和修改了什么：已对照教材 Table 19-4 及 p. 738–763 核对全部作用靶点与机制；第 3 步中细胞转向无氧糖酵解、`LDH_L` 上调已标明“推断”；删去苍术苷步跨区室易歧义的 `adp ↑` 以及解偶联两步易被误读为耗氧减少的 `o2 ↓` 代谢物标注，保留 `atp ↓` 与反应箭头；经检索 Lehninger 第 6 版第 19 章及课件均未提及叠氮化物（azide），按“教材没讲的不要写”原则未写入正文。
- 还不确定的地方：任务说明里提到了“氰化物、CO、叠氮化物（复合体 IV）”，但 Lehninger 第 6 版 Table 19-4 与课件中复合体 IV 抑制剂仅写氰化物和 CO、未见叠氮化物，需人工确认是否需要保留当前严谨写法或按课堂口头补充加入叠氮化物。
