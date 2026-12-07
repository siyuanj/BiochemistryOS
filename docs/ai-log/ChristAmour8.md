# AI 使用记录（ChristAmour8）

## 我负责的部分

我负责代谢网络大作业第二组“案例与核对”的全部工作：编写并验证 `chemotherapy`（化疗药靶点）、`statins`（他汀）、`etc_inhibitors`（呼吸链抑制剂与解偶联）、`inborn_errors`（单酶缺陷遗传病）和 `fructose`（高果糖绕过 PFK-1）五个“检验”模式案例；新增肝果糖代谢小模块 `fructose`（`FRUt1r`、`KHK`、`FBA2`、`TRIOK`）及其结构式与注释；逐条核对主图 `central` 与尿素循环 `urea_cycle` 全部 39 个酶的 EC 编号（C1）；逐条对照 Lehninger 第 6 版核对全部 11 个模块 88 条调控注释（C2）。

## 2026-12-08 任务：B2 他汀（`statins`）

- 工具和模型：Google Antigravity（Gemini）
- 关键提示词：按 `docs/12-07 第二组任务说明（ChristAmour8）.md` 完成任务 B2，新建分支 `b-statins`，只修改 `data/cases.json` 中的 `statins` 条目与 `docs/ai-log/ChristAmour8.md`，对照 Lehninger 第 6 版及阅读材料核对。
- AI 做了什么：使用 `tools/textbook_grep.py` 提取 Lehninger 第 6 版 p. 861、p. 869–873（含 Fig. 21-34、Fig. 21-43、Fig. 21-44、Box 21-3）并检索阅读材料《The origin of the statins》背景；补全了 `statins` 的 `summary`、`effects`（`HMGCOAR` 为 `block`，`hmgcoa` 升、`mev__R` 降）及 5 步双语流程（限速步骤、竞争性抑制机制、SREBP 激活与 LDL 受体上调、发现史、多效获益与肌痛副作用），并说明图中只画到甲羟戊酸。
- 我核对和修改了什么：已对照教材 p. 869–873、Box 21-3 原文与课件 Ch21 slide 64–67 核对限速步、SREBP/Insig/SCAP 通路、远藤章（compactin）与 Merck（lovastatin）发现史及 30% 降胆固醇数据。
- 还不确定的地方：本地未找到课程阅读材料原文 PDF（《The origin of the statins》），发现史与机制主要依据 Lehninger Box 21-3 及网络检索摘要，建议推送前对照课程阅读原文 PDF 复核一遍细节（如具体真菌株与年份）。
