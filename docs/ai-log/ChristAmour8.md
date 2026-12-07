# AI 使用记录（ChristAmour8）

## 我负责的部分

我负责代谢网络大作业第二组“案例与核对”的全部工作：编写并验证 `chemotherapy`（化疗药靶点）、`statins`（他汀）、`etc_inhibitors`（呼吸链抑制剂与解偶联）、`inborn_errors`（单酶缺陷遗传病）和 `fructose`（高果糖绕过 PFK-1）五个“检验”模式案例；新增肝果糖代谢小模块 `fructose`（`FRUt1r`、`KHK`、`FBA2`、`TRIOK`）及其结构式与注释；逐条核对主图 `central` 与尿素循环 `urea_cycle` 全部 39 个酶的 EC 编号（C1）；逐条对照 Lehninger 第 6 版核对全部 11 个模块 88 条调控注释（C2）。

## 2026-12-08 任务：C1 核对 `central` 与 `urea_cycle` EC 编号

- 工具和模型：Google Antigravity（Gemini）
- 关键提示词：按 `docs/12-07 第二组任务说明（ChristAmour8）.md` 完成任务 C1，新建分支 `c1-ec`，运行 `python3 tools/check_ec.py central urea_cycle` 并逐条对照 ExPASy 官方名称与反应化学计量核对，结果记录到 `docs/ai-log/ChristAmour8.md`。
- AI 做了什么：运行 `python3 tools/check_ec.py central urea_cycle`（全部 39 条 EC 编号在 ExPASy 均有效、无作废或转移条目），并逐条把 EC 官方名称与 `data/reactions/central.json`、`data/reactions/urea_cycle.json` 中的酶名及地图反应化学计量进行了对照。
- 我核对和修改了什么：全部 39 条酶促反应（`central` 34 条、`urea_cycle` 5 条）的 EC 编号均准确对应其酶与反应式，无需修改：
  - `central`（34 条）：`HEX1` (`2.7.1.1`)、`PGI` (`5.3.1.9`)、`PFK` (`2.7.1.11`)、`FBA` (`4.1.2.13`)、`TPI` (`5.3.1.1`)、`GAPD` (`1.2.1.12`)、`PGK` (`2.7.2.3`)、`PGM` (`5.4.2.11`，2,3-DPG 依赖型)、`ENO` (`4.2.1.11`，phosphopyruvate hydratase)、`PYK` (`2.7.1.40`)、`LDH_L` (`1.1.1.27`)、`G6PDH2r` (`1.1.1.49`，NADP⁺ 依赖)、`PGL` (`3.1.1.31`)、`GND` (`1.1.1.44`，NADP⁺ 依赖脱羧型)、`RPI` (`5.3.1.6`)、`RPE` (`5.1.3.1`)、`TKT1`/`TKT2` (`2.2.1.1`)、`TALA` (`2.2.1.2`)、`PDHm` (`1.2.4.1`，复合体 E1 组分)、`CSm` (`2.3.3.1`)、`ACONTm` (`4.2.1.3`)、`ICDHxm` (`1.1.1.41`，NAD⁺ 依赖)、`AKGDm` (`1.2.4.2`，复合体 E1 组分)、`SUCOAS1m` (`6.2.1.4`，GTP/GDP 生成型，与反应式 `-1 gtp_m / +1 gdp_m` 一致)、`NDPK1m` (`2.7.4.6`)、`SUCD1m` (`1.3.5.1`，现行有效泛醌/FAD 还原型 EC)、`FUMm` (`4.2.1.2`)、`MDHm`/`MDH` (`1.1.1.37`)、`ASPTAm`/`ASPTA` (`2.6.1.1`)、`PPM` (`5.4.2.7`)、`PRPPS` (`2.7.6.1`)。
  - `urea_cycle`（5 条）：`ARGN` (`3.5.3.1`)、`ARGSL` (`4.3.2.1`)、`ARGSS` (`6.3.4.5`)、`CBPSam` (`6.3.4.16`，氨利用型 CPS I)、`OCBTm` (`2.1.3.3`)。
  - 命名差异说明：`ARGSS`（`6.3.4.5`）在 ExPASy 现名为 `argininosuccinate synthase`，Lehninger 第 6 版用 `Argininosuccinate synthetase`（反应消耗 ATP → AMP + PPi，按 Box 16-2 保持教材用名）；`PDHm`（`1.2.4.1`）与 `AKGDm`（`1.2.4.2`）为各自多酶复合体 E1 亚基的代表性 EC 编号。
- 还不确定的地方：无；全部 39 个 EC 编号均已通过 ExPASy 与化学计量核对。
