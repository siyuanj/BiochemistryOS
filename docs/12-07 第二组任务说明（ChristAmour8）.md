# 第二组任务说明：案例与核对（2026-12-07）

给 `ChristAmour8`。这份说明写给你和你的 AI agent，可以整份交给 agent 执行；最后一节有现成的提示词。

> 2026-12-07 更新：本组原先给 `quanshengjie604-beep`，应 `ChristAmour8` 的请求与第一组对调。任务内容不变。

- **截止：2026-12-12 23:59（北京时间）**，最后一个 Pull Request 在此之前发出。作业本身截止 2026-12-14 23:59（北京时间）。
- **范围：** 你的任务和第一组、siyuanj 的任务互不依赖，只改下面列出的文件。
- **做得不理想怎么办：** 案例保持 `"status": "todo"` 时，网页上是灰色、不能点；没通过校验的内容不会合并。都不影响别人。
- **总体分工：** 见 [12-07 分工](12-07%20分工.md)。

## 0. 开始前（只做一次）

1. 接受 GitHub 邀请后克隆仓库。只需要 Python 3.9 以上，不用装包。

```bash
git clone https://github.com/siyuanj/biochem-metabolic-network.git
```

```bash
cd biochem-metabolic-network && python3 tools/build.py --check
```

最后一行应是 `OK`。

2. 按顺序读：
   - `AGENTS.md`（与 `CLAUDE.md` 相同，项目规则）
   - `README.md`
   - `CONTRIBUTING.md` 第 1–6 节，特别是第 3 节“补一个案例”
   - [同学任务清单](12-06%20同学任务清单.md) 的 B、C 两节
3. 准备教材全文检索：用网络学堂课程文件里的 Lehninger 第 6 版 PDF，运行一次下面的命令，以后就可以用 `python3 tools/textbook_grep.py "关键词"` 搜全文，结果带印刷页码。

```bash
python3 tools/textbook_index.py 教材.pdf
```

4. 本机预览：运行 `python3 tools/serve.py`，然后打开 <http://127.0.0.1:8765>。在“检验”模式里点开写好的 `warburg`（Warburg 效应）和 `g6pd_deficiency`（蚕豆病）两个示范案例，看看完成后的样子。

## 1. 共同规则

- **一个任务一个分支**，分支名见各任务。开始前先同步：

```bash
git switch main && git pull && git switch -c 分支名
```

- **案例只改 `data/cases.json` 里自己负责的那一条**，保留它的 `id` 和 `kind`。`fed_fasting`、`diabetes`、`ampk` 三条由 siyuanj 写，不要动。
- 做果糖小模块时，脚本会在两个共享文件里追加内容，属于正常情况：
  - `data/meta.json`：登记新模块；
  - `data/metabolites.json`：追加新代谢物。

  只允许追加，不改已有条目。发 PR 前运行 `git pull --rebase origin main`；有冲突时保留双方新增的部分。
- **不要改** `web/`、`tools/`、`data/stages.json`、`data/tracing.json`、`data/roots.json` 和别的模块的地图文件。
- `web/data.js` 和 `dist/` 由脚本生成，不手改、不提交。
- **内容以 Lehninger 第 6 版和课件为准。**
  - 每一步的 `ref` 都要能在教材里找到对应的图、表或页；页码用印刷页码（PDF 页码减 31）。
  - 教材没讲的不要写；自己推断的结论在文字里写明“推断”。
- **案例用到的反应必须已经在图上。** 代谢物编号在网页里点节点就能看到，也可以在 `data/metabolites.json` 里查。下面每个案例列出的编号都已核对在图上（果糖模块的除外，要你先加）。
- **完成标准**（每个任务都一样）：下面这条命令的最后一行是 `OK`，GitHub 上的检查变绿。

```bash
python3 tools/build.py --check --require-complete all
```

- **发 Pull Request**，一个案例一个 PR，做完一个发一个。siyuanj 合并。

## 2. 案例怎么写

以 `warburg` 为样板：

- `summary`：一两句话说清现象。
- `effects.reactions`：受影响的反应，值是 `up`（加快）、`down`（减慢）或 `block`（受阻）。只写确实会变的，不要把整条通路都标上。
- `effects.metabolites`：受影响的代谢物，值是 `up` 或 `down`。
- `steps`：4–6 步，按因果顺序讲：原因 → 直接作用的酶 → 上下游怎样变化 → 生理或临床后果 → 应用。
  - 每步有中英双语 `text`、`focus`（这一步要看的反应和代谢物，必须在图上）和 `ref`。
  - 英文与中文意思一致，不是逐字翻译也可以。
- `ref`（案例整体）：保留已有的出处，可以补充。
- 写完把 `status` 改成 `ready`，然后在浏览器“检验”模式里逐步点一遍，确认高亮的位置对。

一个案例只能有一组 `effects`。涉及多种药或多种病时，`effects` 按其中一种有代表性的写，其余在 `steps` 里逐个讲，并用 `focus` 指到各自的反应。

## 3. 任务（按建议顺序）

### B1 化疗药靶点：`chemotherapy`

- 分支：`b-chemotherapy`
- 出处：Fig. 22-46、Fig. 22-52、Fig. 22-53（第 920–924 页）
- 图上已有：
  - 反应 `TMDS`（胸苷酸合酶）、`DHFR`（二氢叶酸还原酶）、`GHMT2r`（丝氨酸羟甲基转移酶）、`DUTPDP`、`RNDR1`、`RNDR4`；
  - 代谢物 `dump`、`dtmp`、`dhf`、`thf`、`mlthf`。
- 要讲：
  - dTMP 合成需要胸苷酸合酶和 N⁵,N¹⁰-亚甲基四氢叶酸，二氢叶酸必须由 DHFR 再生；
  - 氟尿嘧啶变成 FdUMP，自杀性抑制胸苷酸合酶；
  - 甲氨蝶呤竞争性抑制 DHFR；
  - 为什么快速分裂的细胞最敏感，以及副作用。
- `effects` 建议按氟尿嘧啶写：`TMDS` 为 `block`；`dump` 升高，`dtmp` 降低。写之前对照 Fig. 22-53 核对。

### B2 他汀：`statins`

- 分支：`b-statins`
- 出处：Box 21-3、Fig. 21-34、Fig. 21-43、Fig. 21-44（第 861–872 页）；课程阅读材料《The origin of the statins》
- 图上已有：
  - 反应 `ACACT1r_copy1`、`HMGCOASi`、`HMGCOAR`（HMG-CoA 还原酶）；
  - 代谢物 `hmgcoa`、`mev__R`。
- 要讲：
  - HMG-CoA 还原酶是胆固醇合成的限速步骤；
  - 他汀与甲羟戊酸结构相似，是竞争性抑制剂；
  - 细胞内胆固醇下降 → SREBP 激活 → LDL 受体增多 → 血浆 LDL 下降；
  - 他汀的发现史（阅读材料）。
- 图上只画到甲羟戊酸，胆固醇本身不在图上，文字里说明。

### B3 呼吸链抑制剂与解偶联：`etc_inhibitors`

- 分支：`b-etc-inhibitors`
- 出处：Table 19-4（第 739 页）、Fig. 19-16、Fig. 19-21、Fig. 19-36
- 图上已有：
  - 复合体 I–IV：`NADH2_u10m`、`SUCDQm`、`CYOR_u10m`、`CYOOm`；
  - ATP 合酶 `ATPS3m`；ATP/ADP 转位酶 `ATPtm`；
  - 乳酸脱氢酶 `LDH_L`。
- 要讲，每种一步：
  - 鱼藤酮或安密妥（复合体 I）；
  - 抗霉素 A（复合体 III）；
  - 氰化物、CO、叠氮化物（复合体 IV）；
  - 寡霉素（ATP 合酶）；
  - 苍术苷（转位酶）；
  - 2,4-二硝基苯酚等解偶联剂（Fig. 19-21）；
  - 棕色脂肪的产热蛋白（Fig. 19-36）。
- `effects` 建议按氰化物写：
  - `CYOOm` 为 `block`；
  - 上游复合体和 `ATPS3m` 为 `down`；
  - 细胞转向无氧糖酵解，`LDH_L` 为 `up`。

### B4 单个酶缺陷的遗传病：`inborn_errors`

- 分支：`b-inborn-errors`
- 出处：Table 18-2（第 717 页）、Fig. 18-23（第 719 页）、Fig. 17-12、Box 17-2
- 图上已有：
  - 反应 `PAH`、`TYRTA`、`34HPPOR`、`HGNTOR`、`MACACI`、`FUMAC`、`MMMm`，以及尿素循环 `CBPSam`、`OCBTm`、`ARGSS`、`ARGSL`、`ARGN`；
  - 代谢物 `phe__L`、`tyr__L`、`hgentis`、`mmcoa__R`、`nh4`。
- 要讲，每种一步：
  - 苯丙酮尿症（PAH）；
  - 尿黑酸尿症（尿黑酸双加氧酶 `HGNTOR`）；
  - I 型酪氨酸血症（`FUMAC`）；
  - 甲基丙二酸血症（`MMMm`，B₁₂）；
  - 尿素循环酶缺陷造成高氨血症。
- `effects` 建议按苯丙酮尿症写：`PAH` 为 `block`；`phe__L` 升高，`tyr__L` 降低。

### B5 高果糖：`fructose`（含一个小模块）

先做小模块，再写案例；两者可以放在同一个分支 `b-fructose`。

- **小模块 `fructose`：**
  - 文件：`fructose` 的 spec、reactions、maps 三个文件。
  - 参数：位置 `dx 6600`、`dy 6000`；模型 `recon1`；生长步骤 1；通路编号 `glycolysis`。
  - 反应（已核对在 RECON1 里存在）：`KHK`（果糖激酶）、`FBA2`（醛缩酶 B，果糖-1-磷酸 → 磷酸二羟丙酮 + 甘油醛）、`TRIOK`（丙糖激酶）；可选 `FRUt1r`（果糖进入细胞）。
  - 出处：Fig. 14-11（第 560 页）。
  - 产物磷酸二羟丙酮和甘油醛-3-磷酸要接到主图同名节点上。
- **案例要讲：**
  - 肝里果糖经果糖激酶、醛缩酶 B 进入糖酵解，绕过 PFK-1 这个调控点；
  - 碳流不受 ATP、柠檬酸的反馈限制，更多流向脂肪酸合成（`ACITL`、`ACCOAC`、`KAS8` 已在图上）；
  - 课程阅读材料：高果糖玉米糖浆促进小鼠肠道肿瘤生长。
- **`effects` 建议：**
  - `KHK`、`FBA2`、`TRIOK` 和下半段糖酵解为 `up`；
  - `PFK` 不标；
  - 脂肪酸合成为 `up`。

### C1 核对 EC 编号（约半天）

- 分支：`c1-ec`
- 文件：只改主图和尿素循环反应注释里的 `ec` 字段，必要时改酶名。
- 先运行下面的命令。它把每个 EC 编号在 ExPASy 的正式名称列在我们写的酶名旁边，并标出不存在或已作废的编号。逐行比对，有错就改。

```bash
python3 tools/check_ec.py central urea_cycle
```

- 在 PR 里列出改了哪几条、为什么改。

### C2 核对调控（约半天）

- 分支：`c2-regulation`
- 文件：只改各反应注释里的 `regulation` 字段。
- 逐条打开 `ref` 指向的教材图，确认效应物和方向（激活/抑制）正确。教材里找不到依据的，在 PR 里列出，不要直接删。

## 4. 交付

- **PR 正文模板：**

```text
任务：B1 化疗药靶点（chemotherapy）
做了什么：写了 N 步……effects 标了哪些反应
出处：每一步分别来自教材哪张图/哪一页
校验：python3 tools/build.py --check --require-complete all 最后一行 OK；浏览器“检验”模式逐步点过
人工核对：哪些内容我对照教材看过；哪些我不确定
AI：用了什么工具和模型
```

- **AI 使用记录：** `docs/ai-log/ChristAmour8.md`，格式见 [docs/ai-log/README.md](ai-log/README.md)。每完成一个任务追加一段：用了什么工具和模型、关键提示词、AI 做了什么、你核对和修改了什么。
- **开头写一段“我负责的部分”**（3–5 行），报告的“成员与贡献”会直接引用。

## 5. 给 agent 的提示词

每次开一个任务时，把下面这段发给 agent，把「任务编号」换成 B1–B5、C1 或 C2：

```text
请先阅读仓库根目录的 AGENTS.md、README.md、CONTRIBUTING.md，然后阅读 docs/12-07 第二组任务说明（ChristAmour8）.md，完成其中的任务「任务编号」。
要求：
1. 按说明新建分支，只改该任务写明的文件；data/cases.json 只改我负责的那一条；不要改 web/、tools/ 和别的模块。
2. 内容以 Lehninger 第 6 版为准，每一步都要有教材图号或页码；教材没有讲的不要写，推断的内容写明“推断”。
   有教材索引时用 python3 tools/textbook_grep.py 查原文核对。案例里用到的反应和代谢物必须已经在图上。
3. 反复运行 python3 tools/build.py --check --require-complete all，直到最后一行是 OK；用 python3 tools/serve.py 在浏览器“检验”模式里逐步点一遍。
4. 把本次的提示词、你做了什么、我需要人工核对什么，追加到 docs/ai-log/ChristAmour8.md。
5. 提交并发 Pull Request，正文按说明第 4 节的模板。
完成后告诉我：写了哪些内容，每一步出自教材哪里，还有哪些地方不确定、需要我对照教材看。
```
