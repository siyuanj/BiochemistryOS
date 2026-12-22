<div align="center">

# BiochemistryOS

**Metabolism as one network you can explore.**<br>
Grow it step by step, follow labeled atoms, and test it with diseases and drugs.<br>
代谢网络：长出来 · 看全貌 · 去检验

[![Open the live site](https://img.shields.io/badge/Open_the_live_site-0071E3?style=for-the-badge&logo=googlechrome&logoColor=white)](https://siyuanj.github.io/BiochemistryOS/)

[![pages](https://github.com/siyuanj/BiochemistryOS/actions/workflows/pages.yml/badge.svg)](https://github.com/siyuanj/BiochemistryOS/actions/workflows/pages.yml)
[![check](https://github.com/siyuanj/BiochemistryOS/actions/workflows/check.yml/badge.svg)](https://github.com/siyuanj/BiochemistryOS/actions/workflows/check.yml)
![No dependencies](https://img.shields.io/badge/dependencies-none-brightgreen)
![Works offline](https://img.shields.io/badge/works-offline-blue)
![Pull requests welcome](https://img.shields.io/badge/PRs-welcome-ff69b4)

[Live site](https://siyuanj.github.io/BiochemistryOS/) · [Single-file version](https://siyuanj.github.io/BiochemistryOS/metabolic-network.html) · [Classmates' works](https://siyuanj.github.io/BiochemistryOS/links.html) · [Contributing](CONTRIBUTING.md) · [中文说明](#中文说明)

<img src="docs/media/grow.gif" width="880" alt="The network growing step by step in the Grow app">

</div>

## About

BiochemistryOS is the comprehensive homework of a Biochemistry II course: one metabolic network covering carbohydrates, lipids, amino acids and nucleotides (Lehninger, *Principles of Biochemistry*, 6th ed., Part II), built as a web app that looks and works like a desktop. The map is the desktop; each way of reading the network is an app in the Dock.

<div align="center">

| 22 | 216 | 177 | 13 | 17 | 16 | 7 | 12 |
|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| modules | reactions | metabolites | growth steps | tracing experiments | diseases & drugs | cell types | PDB membrane proteins |

</div>

## Features

<table>
<tr>
<td width="50%" valign="top"><b>One network</b><br>Every pathway on one map. Click a metabolite and only what it connects to stays bright.<br><img src="docs/media/network.gif" alt="Clicking pyruvate and acetyl-CoA on the map"></td>
<td width="50%" valign="top"><b>Every reaction, explained</b><br>Enzyme, EC number, regulation with sources, the equation drawn in structures with the changing atoms marked, and word roots.<br><img src="docs/media/explain.gif" alt="Details window of phosphofructokinase-1"></td>
</tr>
<tr>
<td valign="top"><b>Watch it grow</b><br>The network starts empty and grows in 13 steps. Each step adds a pathway because of a need, then shows the conflict it brings and how regulation resolves it.<br><img src="docs/media/grow.gif" alt="The Grow app adding pathways step by step"></td>
<td valign="top"><b>Trace every atom</b><br>Put ¹⁴C or ¹⁵N on any atom and step forward, or backward to ask where it came from. 17 presets reproduce textbook problems and classic experiments.<br><img src="docs/media/trace.gif" alt="Tracing [1-14C]glucose step by step"></td>
</tr>
<tr>
<td valign="top"><b>It does the math</b><br>Net equations and ATP yields are summed from the network itself and checked against the textbook, such as 30–32 ATP per glucose.<br><img src="docs/media/count.gif" alt="Opening the energy ledger of glucose oxidation"></td>
<td valign="top"><b>Inside the cell</b><br>Reactions written where they happen in 7 cell types, with transporters and respiratory complexes traced from PDB structures, to scale.<br><img src="docs/media/cell.gif" alt="Switching cell types, then zooming into the hepatocyte mitochondrion"></td>
</tr>
<tr>
<td valign="top"><b>Ask what if</b><br>Pick a disease or a drug and see which reactions speed up, slow down or stop, step by step with textbook pages.<br><img src="docs/media/whatif.gif" alt="Walking through uncontrolled diabetes in the Stress-test app"></td>
<td valign="top" align="center"><b>Try it on your phone</b><br>Pinch to zoom, long-press for the menu; windows become a bottom sheet.<br><br><a href="https://siyuanj.github.io/BiochemistryOS/"><img src="docs/media/qr.png" width="240" alt="QR code for https://siyuanj.github.io/BiochemistryOS/"></a><br><sub>https://siyuanj.github.io/BiochemistryOS/</sub></td>
</tr>
</table>

## Checked by machine, sourced from the textbook

- 207 of the 216 reactions are element-balanced by script; the other nine involve light, carrier proteins (ferredoxin, thioredoxin, plastocyanin) or exchange with the outside, which have no formula.
- Every structure matches its molecular formula exactly; structures come from ChEBI, and the one written by hand says why.
- Every reaction cites a Lehninger page or figure; EC numbers are checked against ExPASy.
- Every tracing preset and energy ledger is checked against the textbook's answer.
- One command runs all of it, and GitHub Actions runs it on every push and pull request:

```bash
python3 tools/build.py --check --require-complete all   # the last line must be OK
```

## Run it locally

Python 3.9+ only, nothing to install.

```bash
python3 tools/build.py && python3 tools/serve.py   # then open http://127.0.0.1:8765
python3 tools/build.py --single                    # one HTML file: dist/metabolic-network.html
```

## Contributing

Pull requests are welcome, especially corrections against the textbook and links to classmates' works (`data/peers.json`). See [CONTRIBUTING.md](CONTRIBUTING.md) (in Chinese).

## Team

| GitHub | Part |
|---|---|
| siyuanj | Direction, architecture, most of the network, integration |
| gjt | Brainstorming, prototypes (blood-glucose model), course pathway tables, slides |
| quanshengjie604-beep | Plant pathways (photosynthesis, glyoxylate cycle, photorespiration); checked word roots and tracing |
| ChristAmour8 | Disease and drug cases, fructose module; checked EC numbers and regulation |

AI coding agents (mainly Claude Code) drafted much of the data, code and text. Scripts check the chemistry, every statement carries a textbook page or figure, and group members checked the EC numbers, regulation entries and tracing results. The newest content has been cross-checked against the textbook by a second, independent AI run, not yet by a person (report, Section 5.5). Each member's AI log is in [`docs/ai-log/`](docs/ai-log/).

## Credits

[Escher](https://escher.github.io) (map layout, MIT) · [BiGG Models](http://bigg.ucsd.edu) (RECON1, iRC1080, e_coli_core: stoichiometry and formulas) · [ChEBI](https://www.ebi.ac.uk/chebi/) (structures) · [RCSB PDB](https://www.rcsb.org) (membrane protein outlines) · [ExPASy ENZYME](https://enzyme.expasy.org) (EC names) · [SmilesDrawer](https://github.com/reymond-group/smilesDrawer) (MIT) · [Remotion](https://www.remotion.dev) (the opening film). Biochemical content follows Lehninger, *Principles of Biochemistry*, 6th ed., and the course slides, cited by page and figure.

---

## 中文说明

课程：生物化学(2)(英文)，李珍；网络学堂课程 ID `2026-2027-1152227000`。
作业：Comprehensive homework，截止 2026-12-14 23:59（北京时间）。个人的学生作业 ID 用 `learn inspect` 现场查询，不写入仓库。

### 目标

构建涵盖糖、脂、氨基酸、核苷酸的代谢反应网络：包含主要代谢物与关键酶、氧化与合成的协调调控、通路间联系；另交成员、贡献、创新方法、网络说明和 AI 使用说明。原文见 `资料/网络学堂/Comprehensive homework.docx`。

### 资料位置

- 作业原文：`资料/网络学堂/`（附件与页面说明）。
- 提交回执：`docs/提交回执/{日期}/`（上传的 PDF 副本、提交前后的 `learn inspect` 查询、提交清单）；含学号，已在 `.gitignore` 中排除，只留在本地。
- 课程课件、教材（Lehninger 6th）与阅读文献：`/Volumes/Work/课程/网络学堂/生物化学(2)(英文)/file/`（由 `learn download` 下载，约 300 MB，不纳入本目录）。
- 参考图 Fig. 15-1：教材第 588 页，即 KEGG map01100 总览图。

### 当前做法

代谢网络为本手，覆盖 Part II（Ch13–Ch23）；其上做“生长”（按需求分 13 步长出网络）和“扰动”（用病例检验网络）。详见 `docs/12-06 整体规划 网络+生长+扰动.md`。进展见 `docs/STATUS.md`。

成品是一个离线网页，名为 BiochemistryOS，界面仿 macOS 的桌面：地图是桌面；顶部菜单栏左边是标志菜单、当前应用名和“显示”“前往”“窗口”“帮助”四个菜单，右边是缩放、语言、搜索（⌘K）和时钟（点开是通知中心）；底部 Dock 放各个应用，每个图标下方带应用名标签，鼠标经过时图标放大。每个应用是一个窗口，左上角红黄绿三个按钮分别是关闭、最小化、最大化，窗口可以拖动和改变大小。菜单都能用键盘操作（↑↓ 选、←→ 换菜单、回车打开、Esc 关闭）；“帮助”里有入门说明和快捷键表（? 键直接打开）。

外观：菜单栏不透明；浮在地图上的一切（窗口、Dock、步骤条、图例、菜单、搜索、通知、悬停卡片）是液态玻璃，窗口用较厚的磨砂，长文字也看得清；手机上窗口变成底部抽屉（只露标题、半屏、全屏三档，拖动或轻扫顶部横条切换，点标题收起），仍是不透明的；地图按触屏习惯操作：双指捏合缩放、单指拖动、双击放大、双指轻点缩小、长按打开右键菜单，右侧另有放大/缩小/适应窗口按钮。在 Chromium 内核的浏览器里，Dock、步骤条和图例的边缘还会像透镜一样弯折下面的地图（SVG 位移滤镜作 `backdrop-filter`，见 `web/app.js` 的 liquid glass 一节）；其他浏览器只有磨砂玻璃。设置里的“降低透明度”或电脑的同名设置会把它们换回不透明。图例平时只有一行符号说明，通路和区室的颜色点“通路”按钮才展开。

同一份数据有五种看法，各是一个应用；同一时间只有一个在前，它决定地图显示什么：

- **生长**：从空白开始，每一步因为一个需求加入一条通路，并说明它怎样接入已有网络、带来什么冲突、调控怎样解决。
- **全图**：整张网络，可搜索、按通路筛选，点代谢物或酶看详情。窗口里另有五个页签，其中“词根”见下文：
  - **调控**：按效应物或激素（如 ATP、AMP、F2,6BP、柠檬酸、乙酰 CoA、胰岛素、胰高血糖素、AMPK 等）反查全网被激活（绿 ⊕）和被抑制（红 ⊖）的酶，在地图上同步高亮。
  - **找路径**：任意两代谢物间的最短代谢路径搜索（基于原子映射追踪碳骨架转移，跳过辅因子，可选“仅动物代谢”与“忽略反应方向”，附 6 条经典预设；也可右键代谢物设为起点或终点）。
  - **能量账**：由网络求出一条路线的总反应式和 ATP 当量，并与教材核对；底物循环、卡尔文循环和乙醛酸循环也在其中。
  - **组织切换**：肝、骨骼肌、脂肪、脑、红细胞各自的主要工作（✓）和缺少的反应（✕），每条附教材原因。
- **检验**：选一个病例或药物，看网络里哪些反应加快、减慢或受阻。
- **示踪**：给某个原子打上 ¹⁴C/¹⁵N 标记，按反应的原子映射逐步看标记走到哪里；17 个预设对应教材习题和经典实验（含卡尔文循环 ¹⁴CO₂ 固定与乙醛酸循环 [2-¹⁴C]乙酰 CoA），脚本会核对每个预设的教材结论。也可以逆向追，问“这个原子从哪里来”。
- **细胞**（键 8）：把反应写进一张细胞示意图的相应结构里：胞质的写在胞质，线粒体基质的写在基质，跨内膜的转运蛋白和呼吸链复合体排在内膜上，跨质膜的排在质膜上。有动物细胞、肝细胞、骨骼肌细胞、白色脂肪细胞、神经元、红细胞和植物（叶肉）细胞七种；有组织数据的细胞沿用组织切换的 ✓/✕，红细胞没有的线粒体和内质网画在旁边并划掉，动物细胞不写光合作用、乙醛酸循环和固氮等反应（各附教材原因）。区室取自代谢模型的标注。细胞和细胞器由程序按 `data/cells.json` 里的 `art` 画成矢量示意图（配色参照教材图 1-7），线粒体内膜的嵴、叶绿体的基粒等绕开文字摆放；反应写成“底物 → 产物”的反应式，酶写在箭头上。动物细胞膜上的呼吸链复合体 I、III、IV，ATP 合酶，ADP/ATP 载体，GLUT1 和 MCT1，以及植物叶肉细胞类囊体膜上的光系统 II、细胞色素 b₆f、光系统 I 和叶绿体 ATP 合酶，共 12 个膜蛋白（含仅在详情显示的复合体 II）画成按 PDB 实测结构描出的侧面轮廓（基质侧/叶绿体基质侧朝 N 侧，彼此大小按真实比例）；详情窗口里同一张轮廓按 1 px/Å 画出，附 PDB 编号、物种、方法和文献。

其他应用：

- **详情**：选中代谢物或反应时出现，底部可复制反应式、名称或链接。
- **资料**：课件覆盖清单、组员做的独立页面和“关于本机”。
- **文件**：把数据按数据文件分成文件夹，包括模块（每个模块再分文件夹，内含反应）、代谢物、生长步骤、案例、示踪实验、能量账、组织和组员页面，底栏显示对应的数据文件路径；最后一个文件夹“笔记”列出自己写的笔记（最新的在前，钉住的写明钉在哪里），右键可“在图上显示”或删除（通知里可恢复）。双击一项就在它所属的应用里打开；也可以把它拖到地图或 Dock 的应用图标上，例如把代谢物拖到“示踪”上，就会标记它的全部原子。
- **笔记**（键 7）：五种笔记——文字、清单（回车拆行、退格并行，显示完成进度）、图片（可粘贴或拖进来；大于 1600 px 或 400 KB 的图重新压成 JPEG）、手绘（三色三粗细、橡皮、撤销）、问答卡（点卡片翻面，“复习全部问答卡”逐张过；内置 16 张精选高频调控/病例问答卡，可一键导入且不覆盖已有笔记）；六种颜色，可按种类筛选和搜索。笔记可以钉在当前选中的代谢物或反应上：地图上出现便签标记，详情窗口列出钉在它上面的笔记；右键菜单里有“添加笔记”，把图片拖到地图上的代谢物上就新建一条钉在它上面的图片笔记。笔记只存在这台电脑浏览器的 IndexedDB 里，不上传；“导出”存成 JSON 备份，“导入”时逐条清洗，同一条笔记只用较新的版本替换。清除设置不会删除笔记。
- **友链**（键 9）：展示本课程大作业 “Since 2018” 的脉络时间线与 8 个已确认的同届及往届公开作品链接（含在线演示与源码仓库，只列仓库名、年份与简介，不含成员个人姓名与转载课件图）。同样的列表另有独立页面 `links.html`（`web/links.html`、`web/links.js`，读 `data.js`），页面和窗口里都有“欢迎 Pull Request”的入口：别的同学在 GitHub 上编辑 `data/peers.json` 发 PR 即可加入，字段见 CONTRIBUTING.md 第 12 节。
- **设置**：外观（浅色、深色或跟随系统；深色时地图颜色重新计算）、降低透明度、语言、Dock 放大、减少动效、每次显示开机画面、重排窗口、清除本机保存的偏好和窗口位置。
- **网页**：组员的独立页面在这个窗口里打开，网址带 `page=`；页面里的“返回代谢网络”链接会关闭这个窗口，不会在窗口里再套一层桌面。

各应用通用的功能：

- 分子式开关（地图标签加分子式；反应的详情窗口给出分子式方程和元素守恒检查）。
- 结构式：代谢物的详情窗口画出结构式，反应的详情窗口画出“结构式方程”（辅因子写在箭头上，酰基辅酶 A 简写为 R–CO–S-CoA），悬停提示附小图。结构取自 ChEBI 的 pH 7 带电形式，校验脚本逐个核对它与分子式完全一致；由页面内置的 SmilesDrawer 绘制，离线可用。结构式方程里用黄色圆点标出变化的原子（成键/断键、键级、H 数或电荷、构型、顺反改变，以及来自或去往辅因子的较小基团）；原子对应由 `tools/changes.py` 按“键变化最少”自动推断，是启发式结果，不代表反应机理。
- 词根词缀：详情窗口把英文名拆成带中文注音的词素（de-hydrogen-ase = 脱-氢-酶），并附 Box 16-2 等处的酶名辨析；点词素在图上高亮所有含它的名称，“全图”的“词根”页签里有词根表。
- 交互：选中后只保留与它直接相连的部分；悬停显示提示并突出邻居；详情窗口里的代谢物可点，“返回”回到上一个；搜索（⌘K 或 /）能找代谢物、酶、笔记、案例、示踪实验、能量账、应用和设置，回车打开最匹配的一项；选中状态写进网址，可直接分享。
- 右键菜单：地图上的代谢物和反应、窗口里的反应或代谢物标签、桌面空白处、Dock 图标和窗口标题栏各有自己的菜单（例如“从这里开始示踪”“看它在生长第 n 步出现”“复制反应式”）；窗口里的普通文字仍是浏览器自己的菜单，方便复制。
- 通知：复制、重排窗口等操作在右上角弹出通知，几秒后收起；点时钟打开通知中心，里面保留最近 30 条。

### 在线版

<https://siyuanj.github.io/BiochemistryOS/>（单文件版：[metabolic-network.html](https://siyuanj.github.io/BiochemistryOS/metabolic-network.html)）。每次推送到 `main`，`.github/workflows/pages.yml` 先跑与提交前相同的完整性校验，通过后自动发布。仓库已公开（2026-12-11），欢迎 Pull Request；仓库 2026-12-11 由 `biochem-metabolic-network` 改名为 `BiochemistryOS`，旧网址 `siyuanj.github.io/biochem-metabolic-network/` 由同名的跳转仓库自动转到新网址（路径和 `#` 后的状态都保留），PPT 上的旧二维码仍可用；网站只发布网页文件。发布时 `tools/stamp_assets.py` 给页面引用的 css/js 加上内容哈希（`?v=`），免得浏览器把新页面和缓存里的旧脚本混用。

### 怎样运行

只需要 Python 3.9 以上，不用安装任何包。

```bash
python3 tools/build.py
```

```bash
python3 tools/serve.py
```

然后打开 <http://127.0.0.1:8765>。要一个可以直接双击打开、发给别人的单文件：

```bash
python3 tools/build.py --single
```

结果在 `dist/metabolic-network.html`。

### 在 Mac 上自动截图、录制和测量渲染性能

`tools/report_figures.mjs`、`tools/promo_clips.mjs` 和 `tools/perf.mjs` 共用 `tools/headless_chrome.mjs`。它用独立的应用标识和临时用户目录启动 Chrome for Testing，避免 macOS 将日常浏览器的链接转给无头进程。

使用 Node 22 或更高版本。从 [Google 官方下载页](https://googlechromelabs.github.io/chrome-for-testing/) 下载对应芯片的 Stable 版 `chrome` 压缩包，解压到仓库的 `.cache/` 下，保留 `chrome-mac-arm64/` 或 `chrome-mac-x64/` 这一层目录。也可以把 `Google Chrome for Testing.app` 放在 `/Applications/`，或给以上三个工具传入 `--chrome` 和测试版的可执行文件路径。找不到测试版时工具会停止。

配置好默认路径后，运行 `node --test tools/headless_chrome.test.mjs` 可检查浏览器选择和异常退出时的清理行为。

### 仓库结构

| 路径 | 内容 |
|---|---|
| `data/maps/*.escher.json` | 各模块的地图，[Escher](https://escher.github.io) 格式，可在 Escher Builder 里打开修改 |
| `data/specs/*.json` | 用脚本生成地图时的输入（反应列表和排布方式） |
| `data/reactions/*.json` | 每个反应的注释：酶名、EC、通路、生长步骤、调控、教材出处 |
| `data/metabolites.json` | 代谢物的短名、中英文名、分子式，以及结构式（SMILES 和来源 ChEBI 编号） |
| `data/stages.json` | “生长”模式的 13 步 |
| `data/cases.json` | “检验”模式的案例 |
| `data/coverage.json` | 课件关键词清单，用来自动统计覆盖度 |
| `data/textbook_figures.json` | 教材图表编号到页码的索引，用来核对出处 |
| `data/tracing.json` | 示踪模式：代谢物的原子编号、反应的原子映射、教材预设及其预期结论 |
| `data/roots.json` | 词根词缀表和酶名辨析 |
| `data/ledgers.json` | 能量账：每条路线的反应、边界物质和教材总式 |
| `data/tissues.json` | 组织切换：各组织的主要工作和缺少的反应，附教材原因 |
| `data/cells.json` | 细胞视图：每种细胞的底图、区室在图上的位置、不写的通路及原因 |
| `data/proteins.json` | 膜蛋白的 PDB 编号、对应反应、定向锚点（哪段肽链在哪一侧，附理由）和由脚本算出的侧面轮廓 |
| `data/peers.json` | 友链窗口的数据：Since 2018 作业脉络时间线与已确认的同届/往届公开作品链接 |
| `data/meta.json` | 标题、通路和颜色、区室、模块位置 |
| `tools/build.py` | 校验全部数据并打包给网页 |
| `tools/tracing.py` | 原子映射的校验和标记传播；`python3 tools/tracing.py glc1` 打印某个预设的逐步结果 |
| `tools/roots.py` | 名称拆分和覆盖率统计；`python3 tools/roots.py` 列出还拆不开的词 |
| `tools/ledger.py` | 求能量账的系数、总反应式和 ATP 当量；`python3 tools/ledger.py tca` 打印一条路线 |
| `tools/tissues.py` | 解析和校验组织标注 |
| `tools/cells.py` | 校验细胞视图，按反应的区室分到各区域 |
| `tools/protein_shapes.py` | 膜蛋白轮廓：`fetch` 下载结构和 RCSB 跨膜注释到 `.cache/pdb/`，不带参数时按跨膜螺旋定膜法向、按锚点定 N 侧、投影描轮廓写回 `data/proteins.json`（只用标准库，判据写在文件开头）；`build.py` 校验它 |
| `tools/structures.py` | 从 BiGG/ChEBI 取结构式（`fetch`），核对 SMILES 与分子式（`check`） |
| `tools/changes.py` | 推断反应前后的原子对应，标出变化的原子；`python3 tools/changes.py HEX1 TALA` 打印映射供核查 |
| `web/vendor/` | 第三方脚本（SmilesDrawer 2.1.7，MIT），来源和哈希见其中的 README |
| `tools/new_map.py` | 按 spec 生成一个模块的地图 |
| `tools/import_escher.py` | 导入手工画好的 Escher 地图 |
| `tools/models.py` | 下载并缓存代谢模型（化学计量和分子式的来源） |
| `tools/serve.py` | 本机预览 |
| `tools/perf.mjs` | 渲染基准：用无头 Chrome 重放拖动、缩放、选中等手势，报帧时间、主线程耗时和内存；`node tools/perf.mjs --throttle 4 --web <旧版 web/>` 对比两个版本（需要 Node 22+ 和 Chrome） |
| `tools/check_ec.py` | 到 ExPASy 酶数据库查 EC 编号对应的正式名称 |
| `tools/textbook_grep.py` | 在本机的教材全文里搜索，结果带印刷页码（需要教材 PDF） |
| `web/` | 网页本体（原生 JavaScript，无依赖）；`web/data.js` 由 `build.py` 生成 |
| `extras/<id>/` | 组员独立完成的页面，各带一个 `extra.json`；校验后随网页一起发布，全图和案例里有链接 |
| `tools/extras.py` | 校验 `extras/` 下的页面（字段、入口文件、离线可用） |
| `report/report.src.md` | 最终报告（英文）的源文件：正文手写，数字和复述网络的各节由脚本从数据生成 |
| `tools/report.py` | 生成报告到 `dist/report/report.md`；姓名和学号读自不进 Git 的 `report/members.local.json`；`--final` 时还有 TODO 或缺姓名就报错 |
| `report/fig/`、`tools/report_figures.mjs` | 报告的插图（网页截图，1440×900、2 倍分辨率、浅色、英文）；网络有变化后先跑 `python3 tools/build.py`，再跑 `node tools/report_figures.mjs` 重截（需要 Node 22+ 和 Chrome）；`tools/report.py` 把正文引用的图复制到 `dist/report/fig/` |
| `report/paper/`、`tools/report_pdf.py` | 最终报告的 PDF 版（英文，ElegantPaper 模版，八张多 panel 图）：`report.tex` 是正文，`style.tex` 是图的样式，`figures/` 是各图的排版，`fig/` 是从页面抠出的透明底图形（整张图、生长快照、细胞）和页面算出的数据；图里的标注、矩阵、点阵、示意图和卡片由脚本从数据生成，没有直接放进去的截图。先跑 `node tools/report_figures.mjs --set paper` 截图，再跑 `python3 tools/report_pdf.py` 写出 `dist/report/BiochemistryOS-report.pdf`（需要 tectonic；`--final` 时有 TODO、缺姓名或缺字就报错；`--layout` 逐页列出标题、图表的位置和页底留白，改了正文或图之后用它核对分页）。方案见 `docs/12-11 报告PDF与多panel图方案.md` |
| `slides/`、`slides/build_deck.mjs`、`slides/update_deck.py` | 课堂汇报 PPT，同一份文字和截图生成两版：课件风格版 `dist/slides/BiochemistryOS.pptx`（白底，Times New Roman 加粗，蓝标题、红重点、绿次重点；封面、文字页、图页三种页型，画幅改为 16:9）和 Apple 浅色发布会版 `dist/slides/BiochemistryOS-keynote.pptx`（`--look course\|keynote` 只生成一版）；页上的数字生成时读自 `build.py --check`，姓名读自 `report/members.local.json`。截图：`node tools/report_figures.mjs --set slides`（写到 `slides/fig/`）；生成：`cd slides && npm install && node build_deck.mjs`（需要 Node 22+）。报告的图放进 PPT：`python3 tools/slide_figures.py` 把报告 PDF 的 8 张图（不带图注）和 23 个 panel 各导出成 300 dpi PNG，写到 `dist/slides/report-fig/`（需要先有 `dist/report/paper/`）。汇报用的那份 PPT 已在 PowerPoint 里手工改过，不再重新生成；更新它用 `python slides/update_deck.py 原件.pptx 新文件.pptx --film 720p宣传片.mp4`（需要 python-pptx）：只换数字、截图、二维码、网址和视频，加四页报告图，把版式的渐变背景改成纯白，其余原样保留；汇报用的成品是 `slides/BiochemistryOS-keynote-final.pptx`（内嵌 720p 宣传片，含成员英文姓名，2026-12-22 由项目负责人决定公开），其余生成的 PPT 和宣传片仍只放 `dist/` |
| `video/`、`tools/promo_clips.mjs` | 汇报开场的宣传片（64.8 秒，Apple 发布会风格，浅色）：片名、七个功能，片尾五个应用的图标变成宝石嵌进一只金色手套、中间点亮 Kernel、打响指后弹出二维码和署名；汇报实际放的是 `video/iw/` 重做片尾的 67.2 秒版（`dist/video/BiochemistryOS-Closeup.mp4`，三维手套，响指特写）；功能画面是网页本身的操作录像（开机、点代谢物、看反应详情、逐步生长、示踪、能量账、细胞、病例）。`tools/promo_clips.mjs` 用无头 Chrome 按帧推进页面时间来录像，网页自己的动画因此流畅且每次一致；`video/make_bgm.mjs` 合成低音量配乐；`video/render.mjs` 生成 `dist/video/BiochemistryOS-promo.mp4`（有配乐）和 `-silent.mp4`（无声）。数字与姓名同样读自 `tools/facts.mjs`。步骤见 `video/README.md`（需要 Node 22+、Chrome、ffmpeg） |

### 怎样加内容

见 [CONTRIBUTING.md](CONTRIBUTING.md) 和 [docs/12-06 同学任务清单.md](docs/12-06%20同学任务清单.md)。提交前运行：

```bash
python3 tools/build.py --check --require-complete all
```

最后一行是 `OK` 才能合并；GitHub Actions 会对每次推送和 Pull Request 跑同一条命令。

### 数据来源

- 主图的排布来自 Escher 的 `RECON1.Glycolysis TCA PPP` 地图（MIT 许可）；化学计量、名称和分子式来自 RECON1 模型。
- 其余模块用 `tools/new_map.py` 按 RECON1（或 BiGG 的其他模型）生成。
- 酶名、调控和出处以 Lehninger 第 6 版和课件为准。
