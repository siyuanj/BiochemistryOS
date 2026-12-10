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
