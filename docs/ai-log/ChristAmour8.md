# AI 使用记录（ChristAmour8）

## 我负责的部分

我负责代谢网络大作业第二组“案例与核对”的全部工作：编写并验证 `chemotherapy`（化疗药靶点）、`statins`（他汀）、`etc_inhibitors`（呼吸链抑制剂与解偶联）、`inborn_errors`（单酶缺陷遗传病）和 `fructose`（高果糖绕过 PFK-1）五个“检验”模式案例；新增肝果糖代谢小模块 `fructose`（`FRUt1r`、`KHK`、`FBA2`、`TRIOK`）及其结构式与注释；逐条核对主图 `central` 与尿素循环 `urea_cycle` 全部 39 个酶的 EC 编号（C1）；逐条对照 Lehninger 第 6 版核对全部 11 个模块 88 条调控注释（C2）。

## 2026-12-08 任务：B4 单个酶缺陷的遗传病（`inborn_errors`）

- 工具和模型：Google Antigravity（Gemini）
- 关键提示词：按 `docs/12-07 第二组任务说明（ChristAmour8）.md` 完成任务 B4，新建分支 `b-inborn-errors`，只修改 `data/cases.json` 中的 `inborn_errors` 条目与 `docs/ai-log/ChristAmour8.md`，所有酶、疾病及治疗机制对照 Lehninger 第 6 版原文核对。
- AI 做了什么：使用 `tools/textbook_grep.py` 提取 Lehninger 第 6 版 p. 678–680（Fig. 17-12、Box 17-2）、p. 709–710（Fig. 18-13、Fig. 18-14）、p. 717–721（Table 18-2、Fig. 18-23–18-25）及 p. 724（Box 18-2）；补全了 `inborn_errors` 的 `summary`、以 PKU 为代表的 `effects`（`PAH` 为 `block`，`phe__L` 升、`tyr__L` 降）以及 5 步双语流程（苯丙酮尿症、尿黑酸尿症、I 型酪氨酸血症、甲基丙二酸血症、尿素循环酶缺陷与高氨血症），并为全部 5 步补齐分步 `effects`（使分步切换高亮各自阻断酶并在全图对 `HGNTOR`/`FUMAC`/`MMMm`/`CBPSam` 等建立反链），同时清理了步骤正文中的内部反应 ID。
- 我核对和修改了什么：已逐条核对教材 Table 18-2、Fig. 18-23、Fig. 17-12、Box 17-2、Box 18-2 及 p. 709–710 的疾病名称、缺失酶、积累产物与治疗机制（包括苯甲酸/苯丁酸排氮与氨甲酰谷氨酸）。
- 还不确定的地方：无明显存疑；建议推送 PR 前再扫一眼 Fig. 18-23 原图确认各型酪氨酸血症在通路上的位置。
