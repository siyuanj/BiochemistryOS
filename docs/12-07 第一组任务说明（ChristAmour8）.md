# 第一组任务说明：植物与独立页面（2026-12-07）

给 `ChristAmour8`。这份说明写给你和你的 AI agent，可以整份交给 agent 执行；最后一节有现成的提示词。

- **截止：2026-12-12 23:59（北京时间）**，最后一个 Pull Request 在此之前发出。作业本身截止 2026-12-14 23:59（北京时间）。
- **范围：** 你的任务和第二组、siyuanj 的任务互不依赖，只改下面列出的文件。
- **做得不理想怎么办：** 没通过校验的内容不会合并，网页上也不会出现，不影响别人。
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
   - `CONTRIBUTING.md` 第 1–6 节
   - [同学任务清单](12-06%20同学任务清单.md) 里你的任务（A10、A11、A12、C3、C4、D1）
3. 准备教材全文检索：用网络学堂课程文件里的 Lehninger 第 6 版 PDF，运行一次下面的命令，以后就可以用 `python3 tools/textbook_grep.py "关键词"` 搜全文，结果带印刷页码。

```bash
python3 tools/textbook_index.py 教材.pdf
```

4. 本机预览：运行 `python3 tools/serve.py`，然后打开 <http://127.0.0.1:8765>。

## 1. 共同规则

- **一个任务一个分支**，分支名见各任务。开始前先同步：

```bash
git switch main && git pull && git switch -c 分支名
```

- **只改任务写明的文件。** 有两个共享文件会被脚本自动修改，属于正常情况：
  - `data/meta.json`：登记新模块；
  - `data/metabolites.json`：追加新代谢物。

  只允许追加，不改已有条目。发 PR 前运行 `git pull --rebase origin main`；有冲突时保留双方新增的条目。
- **不要改** `web/`、`tools/`、别的模块的 `data/specs`、`data/reactions`、`data/maps` 文件，也不要改 `data/cases.json`、`data/stages.json`。
- `web/data.js` 和 `dist/` 由脚本生成，不手改、不提交。
- **内容以 Lehninger 第 6 版和课件为准。**
  - 每条调控、每个出处都要能在 `ref` 给出的图或页里找到。
  - 页码用印刷页码（PDF 页码减 31）。
  - 教材没讲的不要写；自己推断的结论在 `note` 里写“推断”。
- **完成标准**（每个任务都一样）：下面这条命令的最后一行是 `OK`，GitHub 上的检查变绿。

```bash
python3 tools/build.py --check --require-complete all
```

- **发 Pull Request**，标题写任务编号，正文按第 3 节的模板。siyuanj 合并。

## 2. 任务（按建议顺序）

### D1 血糖模型独立页（先做，约半天）

- 分支：`d1-glucose-model`
- 文件：只有 `extras/glucose-model/` 这个新文件夹。
- 内容：你们组员已经做好的原型 deliverables-en（肝细胞糖酵解 ⇄ 糖异生动力学模型，血糖 3–12 mM）。
- 步骤：
  1. 把原型的 `index.html`、`css/`、`js/`、`assets/` 原样复制进 `extras/glucose-model/`；`docs/parameter-sources.xlsx` 可以一起放（`docs/design-notes.docx` 不用放）。
  2. 页面必须离线可用：不引用外部网址、CDN 或字体服务。用浏览器直接打开 `extras/glucose-model/index.html` 检查一遍。
  3. 在页面顶部加一行醒目说明：“示意模型：参数为文献量级，不作生理预测。”英文版写 “Illustrative model: parameters are literature-scale estimates, not physiological predictions.”
  4. 新建 `extras/glucose-model/extra.json`：

```json
{
 "title": {"zh": "血糖与肝糖输出：糖酵解 ⇄ 糖异生模型", "en": "Blood glucose and hepatic glucose output: a glycolysis ⇄ gluconeogenesis model"},
 "summary": {"zh": "拖动血糖（3–12 mM），看肝细胞里糖酵解与糖异生共用的 7 步怎样改变净方向；可敲除酶或加药。", "en": "Drag plasma glucose (3–12 mM) and watch the seven shared steps of glycolysis and gluconeogenesis change their net direction in a hepatocyte; knock out enzymes or add drugs."},
 "author": "ChristAmour8",
 "case": "fed_fasting",
 "entry": "index.html"
}
```

  5. 原型 README 里的“已知简化与局限”保留在页面或 README 里。
- 网页入口已经做好（2026-12-07）：
  - `build.py` 会检查 `extra.json` 的字段、`entry` 文件存在、`case` 是已有案例；
  - 还会检查页面没有从别的网站加载脚本、样式、图片或字体。普通 `<a href="https://...">` 链接可以保留。
  - 通过后，发布时复制这个文件夹；全图概览、检验模式的案例列表和饱食/空腹案例里会出现链接。
  - 本机预览时运行 `python3 tools/serve.py`，页面地址是 <http://127.0.0.1:8765/extras/glucose-model/index.html>。
  - 校验报错时按提示把外部文件下载进文件夹，或改成本地引用。

### A10 光合作用与 Calvin 循环（最重要，约 1–1.5 天）

- 分支：`a10-photosynthesis`
- 文件：
  - `data/specs/photosynthesis.json`
  - `data/reactions/photosynthesis.json`
  - `data/maps/photosynthesis.escher.json`（由脚本生成）
- 参数：位置 `dx 6600`、`dy -3000`；模型 `iRC1080`；生长步骤 7；通路编号 `photosynthesis`。
- 反应编号（已核对存在）：
  - Calvin 循环：`RBPCh`、`PGKh`、`GAPDH_nadp_hi`、`TPIh`、`FBAh`、`BFBPh`、`TKT2h`、`FBA3hi`、`SBP_1`、`TKT1h`、`RPIh`、`RPEh`、`PRUK_1`
  - 光反应：`PSIIred`、`CBFC`、`PSIred`、`FNORh`、`ATPSh`
- 生成地图：

```bash
python3 tools/new_map.py data/specs/photosynthesis.json --stage 7 --pathway photosynthesis
```

- 排布建议：
  - Calvin 循环画成一个环，分三段：固定（rubisco）→ 还原（PGK、GAPDH）→ 再生；
  - 光反应画成一条横线放在环的上方，PSII → b6f → PSI → FNR，ATP 合酶在旁边。
- 注释要写清：
  - 光反应同时产生 ATP 和 NADPH（Fig. 19-58）；
  - Calvin 循环三个阶段（Fig. 20-4），以及每固定 3 个 CO₂ 用 9 ATP 和 6 NADPH（Fig. 20-14）；
  - rubisco 的机制和低效（Fig. 20-7）；
  - 光激活 Calvin 循环的酶，包括 FBPase、SBPase、PRK 的硫氧还蛋白调控（Fig. 20-19），写进相应反应的 `regulation`。
- **注意：** 这个模型里 RuBP、景天庚酮糖-1,7-二磷酸、质体醌、质体蓝素、光子没有分子式，涉及它们的反应脚本不做配平检查。这些反应请对照教材逐个核对配平，并在 PR 里列出你核对了哪些。

### A11 乙醛酸循环（约半天）

- 分支：`a11-glyoxylate`
- 文件：`glyoxylate` 的 spec、reactions、maps 三个文件。
- 参数：位置 `dx 0`、`dy 6000`；模型 `e_coli_core`；**生长步骤 8**；通路编号 `glyoxylate`。
- 反应：`ICL`（异柠檬酸裂解酶）、`MALS`（苹果酸合酶）；要画成完整的环，可以再用 `CS`、`ACONTa`、`ACONTb`、`MDH`。
- 注释要写清：
  - 为什么植物种子和微生物能由乙酰辅酶 A 净合成糖，而动物不能（Fig. 16-22、Fig. 16-24）；
  - 异柠檬酸在三羧酸循环与乙醛酸循环之间的分配调控（Fig. 16-25）。

### C3 核对词根词源（约半天）

- 分支：`c3-roots`
- 文件：只改 `data/roots.json` 里词素的 `note` 和 `ref`。
- 内容：73 条没有 `ref` 的词源说明是 AI 凭记忆写的。逐条用词典（如 Merriam-Webster、Online Etymology Dictionary）或教材核对：
  - 说错的改正或删去该句；
  - 能在教材找到的，把页码写进 `ref`。
- 在你的 AI 使用记录里列出核对过的词素 `id`、用的资料，以及改了哪几条。
- 列出全部词素：

```bash
python3 tools/roots.py
```

### C4 核对示踪预设（约半天）

- 分支：`c4-tracing-check`
- 文件：一般不改文件。发现预期与教材答案不符时，在 PR 或 issue 里写明预设名、教材页码和正确答案，由 siyuanj 修改。
- 内容：`data/tracing.json` 里有 15 个预设。逐个运行下面的命令，对照预设的 `source`（教材习题或页码），确认每一步新标记的原子与教材答案一致。

```bash
python3 tools/tracing.py 预设名
```

### A12 光呼吸（可选，有余力再做）

- 分支：`a12-photorespiration`
- 文件：`photorespiration` 的三个文件。
- 参数：位置 `dx 8800`、`dy -3000`；模型 `iRC1080`；生长步骤 7；通路编号 `photosynthesis`。
- 反应编号见任务清单 A12，教材 Fig. 20-20 至 Fig. 20-22。
- C4 途径只在 rubisco 加氧反应的说明里写一段，不画。

## 3. 交付

- **PR 正文模板：**

```text
任务：A10 光合作用与 Calvin 循环
做了什么：新增 N 条反应……
出处：每条调控分别来自教材哪张图/哪一页
校验：python3 tools/build.py --check --require-complete all 最后一行 OK
人工核对：哪些内容我对照教材看过；哪些我不确定
AI：用了什么工具和模型
```

- **AI 使用记录：** `docs/ai-log/ChristAmour8.md`，格式见 [docs/ai-log/README.md](ai-log/README.md)。每完成一个任务追加一段：用了什么工具和模型、关键提示词、AI 做了什么、你核对和修改了什么。
- **开头写一段“我负责的部分”**（3–5 行），报告的“成员与贡献”会直接引用。原型（Vision 4.2、血糖模型、两张通路表）如果是你做的，也写进去。

## 4. 给 agent 的提示词

每次开一个任务时，把下面这段发给 agent，把「任务编号」换成 D1、A10、A11、C3、C4 或 A12：

```text
请先阅读仓库根目录的 AGENTS.md、README.md、CONTRIBUTING.md，然后阅读 docs/12-07 第一组任务说明（ChristAmour8）.md，完成其中的任务「任务编号」。
要求：
1. 按说明新建分支，只改该任务写明的文件；不要改 web/、tools/、data/cases.json、data/stages.json 和别的模块。
2. 酶名、调控和出处以 Lehninger 第 6 版为准，每条调控都要有教材图号或页码；教材没有讲的不要写，推断的内容在 note 里写“推断”。
   有教材索引时用 python3 tools/textbook_grep.py 查原文核对。
3. 反复运行 python3 tools/build.py --check --require-complete all，直到最后一行是 OK；用 python3 tools/serve.py 在浏览器里看一遍。
4. 把本次的提示词、你做了什么、我需要人工核对什么，追加到 docs/ai-log/ChristAmour8.md。
5. 提交并发 Pull Request，正文按说明第 3 节的模板。
完成后告诉我：新增或修改了哪些内容，每条调控出自教材哪里，还有哪些地方不确定、需要我对照教材看。
```
