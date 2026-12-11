# 怎样往代谢网络里加内容

这份说明给组员和组员的 agent 用。原则只有一条：**校验脚本说 OK 才算做完**。脚本会检查化学计量是否配平、教材图号是否存在、字段是否齐全、模块是否重叠，所以不需要别人再验收格式和配平。

任务清单见 [docs/12-06 同学任务清单.md](docs/12-06%20同学任务清单.md)。

## 1. 准备

只需要 Python 3.9 以上，不用装任何包。

```bash
git clone https://github.com/siyuanj/biochem-metabolic-network.git
```

```bash
python3 tools/build.py
```

```bash
python3 tools/serve.py
```

然后用浏览器打开 <http://127.0.0.1:8765>。改完数据后重新运行 `python3 tools/build.py`，再刷新页面。

## 2. 加一个通路模块（五步）

仓库里的尿素循环是完整示范：[data/specs/urea_cycle.json](data/specs/urea_cycle.json)、[data/reactions/urea_cycle.json](data/reactions/urea_cycle.json)。照着做即可。

### 第 1 步：写 spec

在 `data/specs/` 下新建 `模块名.json`，写清楚有哪些反应、排成直线还是环。

```json
{
 "module": "urea_cycle",
 "name": "Urea cycle",
 "model": "recon1",
 "dx": 4400,
 "dy": 3300,
 "paths": [
  {"layout": "cycle", "center": [1100, 900], "radius": 450, "start_angle": 180, "clockwise": true,
   "reactions": ["OCBTm", "CITRtm", "ARGSS", "ARGSL", "ARGN", "ORNt3m"]},
  {"layout": "line", "end_at": "cbp_m", "direction": "right", "reactions": ["CBPSam"]}
 ],
 "main": {"CBPSam": ["nh4_m", "cbp_m"]}
}
```

- `model`：反应的化学计量、名称、分子式从这个模型里取。`recon1` 是人的模型，首次使用会自动下载。植物（叶绿体）用 `iRC1080`，乙醛酸循环用 `e_coli_core`。
- `reactions` 里写 BiGG 反应编号，按通路顺序排。编号可以在 <http://bigg.ucsd.edu> 搜，任务清单里已经列出核对过的编号。
- `layout`：`line` 是直线（`start`、`start_at` 或 `end_at` 三选一定位置，`direction` 取 right / left / up / down）；`cycle` 是环（给 `center` 或 `start_at`、`radius`；至少 2 条反应，2 条就是 A → B → A 的底物循环，例子见 [data/specs/gluconeogenesis.json](data/specs/gluconeogenesis.json) 里的 PFK-2/FBPase-2）。拐弯就写两条 `line`，第二条用 `start_at` 接在第一条的末端代谢物上。
- `main`：脚本会自动判断每个反应的主反应物和主产物。判断不了时它会报错并告诉你要补哪一个反应，按提示补 `"反应编号": ["主反应物", "主产物"]`。
- 模型里没有的反应（例如模型把多步合并成一步，而教材分开讲），在 spec 的 `reactions` 和 `metabolites` 里自己定义，写法见 [tools/new_map.py](tools/new_map.py) 开头的说明，照已完成的模块抄：[data/specs/oxphos.json](data/specs/oxphos.json)（呼吸链）、[data/specs/beta_oxidation.json](data/specs/beta_oxidation.json)（β-氧化）、[data/specs/glycogen.json](data/specs/glycogen.json)（糖原）。自己定义的反应同样要过配平检查。
- `dx`、`dy`：模块在大图上的位置，用任务清单分配的值。模块内坐标保持在 x 0–2100、y 0–2400 之内。

### 第 2 步：生成地图

```bash
python3 tools/new_map.py data/specs/urea_cycle.json --stage 6 --pathway aa_catabolism
```

`--stage` 是生长步骤编号（见 [data/stages.json](data/stages.json)），`--pathway` 是通路编号（见 [data/meta.json](data/meta.json) 的 `pathways`）。命令可以反复运行：地图会重新生成，已经填好的注释不会被覆盖。

如果更想手工画图：在 [Escher Builder](https://escher.github.io) 里载入模型画好、导出 JSON，然后用 `python3 tools/import_escher.py 地图.json --module 模块名 --model .cache/models/recon1.json --stage N --pathway ID --dx X --dy Y` 导入，后面的步骤相同。

### 第 3 步：填注释

第 2 步会在 `data/reactions/模块名.json` 里为每个反应生成一条带 `"todo": true` 的空注释，在 `data/metabolites.json` 里为新代谢物生成空条目。把它们填好，并删掉 `"todo": true`。

反应注释的字段：

| 字段 | 必填 | 说明 |
|---|---|---|
| `enzyme.en` / `enzyme.zh` | 是 | 酶的英文名和中文名，用教材的叫法 |
| `enzyme.short` | 否 | 图上显示的短名，例如 `PFK-1`；不填则显示英文全名 |
| `ec` | 酶促反应必填 | EC 编号，例如 `2.7.1.11` |
| `pathway` | 是 | 通路编号，决定颜色 |
| `stage` | 是 | 在第几步“长出来” |
| `key` | 否 | `true` 表示关键酶或调控点，图上带 ★ |
| `kind` | 否 | 转运写 `"transport"`，写了之后不要求 `ec` 和 `ref`；把多步合并成一步的反应（例如模型里的“剩下 6 轮 β-氧化”）写 `"lumped"`，不要求 `ec`，仍要求 `ref`，图上画成长虚线；不需要酶的自发反应（例如谷氨酸半醛自发环化）写 `"spontaneous"`，不要求 `ec`，仍要求 `ref`，图上画成短虚线 |
| `flip` | 否 | `true` 表示反应式按反方向显示（模型写的方向和通路走向相反时用） |
| `regulation` | 否 | 调控列表，每条有 `effector`、`effect`（`activate` / `inhibit`）、`mode`，可加双语 `note` |
| `note` | 否 | 一两句双语说明：`{"en": "...", "zh": "..."}` |
| `ref` | 酶促反应必填 | 教材出处，见下 |

`mode` 只能取：`allosteric`（变构）、`covalent`（共价修饰）、`hormonal`（激素）、`transcriptional`（转录）、`product`（产物抑制）、`substrate`（底物）、`sequestration`（隔离）。

`ref` 的写法只有这几种，脚本会核对图号在教材里是否存在：

- `"Fig. 18-10"`、`"Table 14-2"`、`"Box 14-1"`：Lehninger 第 6 版的图、表、框
- `"p. 892"` 或 `"p. 602-606"`：教材印刷页码
- `"Slides: Ch18 第 12 页"`：课件
- `"Reading: Fendt 2024"`：课程指定阅读材料

代谢物条目的字段：`label`（图上的短名，如 `G6P`）、`en`、`zh`、`formula`（已自动填好，不要改）。ATP、NADH 这类到处出现的辅因子加 `"currency": true`。

结构式：填好代谢物条目后运行 `python3 tools/structures.py fetch 编号1 编号2 …`，脚本从 BiGG 找到 ChEBI 条目，取与 `formula`（带电形式）完全一致的那个，写入 `chebi` 和 `smiles`；有并列候选时会打印出来，请看一眼选得对不对。要换成别的 ChEBI 条目，把 `chebi` 改成它再运行一次。几种特殊情况：
- 蛋白质、聚合物没有小分子结构，写 `"structure_note": {"zh": "…", "en": "…"}` 说明原因。
- 手写的 SMILES 加 `"smiles_source": "manual"` 和 `smiles_note`，说明从哪里改来。
- 脚本自动补过环上 N–H 的条目会带 `smiles_note`。

校验会核对每个 SMILES 推出的分子式与 `formula` 完全相同。没有结构式只给警告，不会让校验失败。

结构式方程里变化的原子由 `tools/changes.py` 自动标出，不用手填。加了新反应或改了结构式后，运行 `python3 tools/changes.py 反应编号` 看一眼标记是否合理（每行列出变化的原子及其对应原子）。转运、交换、合并（lumped）反应，以及画出的代谢物系数大于 3 的反应（如脂肪酸合酶的 7 个丙二酰辅酶 A）不标。结果缓存在 `.cache/changes.json`，代码或输入变了会自动重算。

### 第 4 步：校验

```bash
python3 tools/build.py --require-complete urea_cycle
```

把模块名换成你自己的。最后一行是 `OK` 才算完成；有错误时每一行都会说明是哪个反应、哪个字段、怎么改。

再运行 `python3 tools/check_ec.py 模块名`：它把每个 EC 编号在 ExPASy 酶数据库里的正式名称列在你写的酶名旁边，逐行看一眼两者是不是同一个酶。

### 第 5 步：看一眼，然后提交

运行 `python3 tools/serve.py`，在浏览器里切到“全图”，确认新模块出现、名称和箭头方向正常。然后新建分支、提交、发 Pull Request。GitHub 会自动再跑一次同样的校验，绿了就可以合并。

同一条反应只在一个模块里画和注释；如果两个人都注释了同一条反应，校验会报 `already annotated in ...`，后合并的一方删掉自己那条即可。

每个模块只改这几个文件，互不冲突：`data/specs/模块名.json`、`data/maps/模块名.escher.json`、`data/reactions/模块名.json`，以及 `data/metabolites.json`、`data/meta.json` 里属于自己模块的条目。

## 3. 补一个案例

案例在 [data/cases.json](data/cases.json) 里，`warburg` 和 `g6pd_deficiency` 是写好的示范。把一条 `"status": "todo"` 的案例补全后改成 `"ready"`：

- `effects.reactions`：受影响的反应，值为 `up`（加快）、`down`（减慢）或 `block`（受阻）
- `effects.metabolites`：受影响的代谢物，值为 `up` 或 `down`
- `steps`：一步步的解释，每步有双语 `text`、`focus`（这一步要看的反应和代谢物）和 `ref`
- 分阶段的案例（例如 `fed_fasting` 的饱食、空腹、长期饥饿）可以给某一步单独写 `effects`，格式同上：选中这一步时图上显示它自己的升降，没写的步骤沿用案例的 `effects`
- 案例用到的反应必须已经在图上；缺哪个通路，先等那个模块合并

校验命令同上：`python3 tools/build.py`。

## 4. 内容上的规矩

脚本查不了内容对不对，所以请守住这几条：

1. 反应、酶名、调控以 Lehninger 第 6 版和课件为准。教材没讲的调控不要写。
2. 每条调控都要能在 `ref` 给出的图或页里找到。AI 起草的内容，请打开教材那一页核对后再提交。
3. `ref` 里的页码是教材的印刷页码，等于 PDF 页码减 31（例如 PDF 第 619 页是印刷第 588 页）。图号是否存在可以在 [data/textbook_figures.json](data/textbook_figures.json) 里查。教材本身不进仓库。有教材 PDF 的话，先运行一次 `python3 tools/textbook_index.py 教材.pdf`，之后可以用 `python3 tools/textbook_grep.py "malonyl-CoA.{0,60}inhibit"` 在全文里搜索，结果带印刷页码。
4. 自己推断出来、教材没有直接写的结论，在 `note` 里写明“推断”。

## 5. AI 使用记录

作业要求详细说明 AI 的使用情况。每位组员在 `docs/ai-log/` 下维护一个自己的文件（例如 `docs/ai-log/zhangsan.md`），每完成一个任务追加一段：用了什么工具和模型、关键提示词、AI 做了什么、自己核对和修改了什么。格式见 [docs/ai-log/README.md](docs/ai-log/README.md)。

## 6. 交给 agent 的提示词

把下面这段连同任务清单里对应的任务一起发给 agent：

```text
请阅读仓库根目录的 CONTRIBUTING.md 和 docs/12-06 同学任务清单.md，完成其中的任务「<任务名>」。
要求：
1. 仿照 data/specs/urea_cycle.json 写 spec，用 tools/new_map.py 生成模块，位置和编号用任务清单给定的值。
2. 填写 data/reactions/<模块>.json 和 data/metabolites.json 中新增的条目。酶名、调控和出处以 Lehninger 第 6 版为准，
   每条调控都要有教材图号或页码；教材没有讲的不要写。
3. 反复运行 python3 tools/build.py --require-complete <模块>，直到最后一行是 OK。
4. 不要修改其他模块的文件，不要修改 tools/ 和 web/。
5. 把本次用到的提示词和你做的事情，追加到 docs/ai-log/<我的名字>.md。
完成后告诉我：新增了哪些反应、哪些调控分别出自教材哪张图、还有哪些地方你不确定。
```

## 7. 加同位素示踪的原子映射或预设

示踪数据都在 [data/tracing.json](data/tracing.json)，脚本是 `tools/tracing.py`，网页里的传播算法和它一致。

**原子编号**（`atoms`）：键是去掉区室后缀的代谢物编号。`"C": 6` 表示碳依次叫 C1…C6；也可以写名字列表，例如谷氨酰胺 `"N": ["Nα", "Nε"]`。只追踪一部分原子时加 `"partial": true`（如乙酰 CoA 只编号乙酰基）。对称分子用 `"sym"` 列出等价原子（琥珀酸 `[["C1","C4"],["C2","C3"]]`）。编号约定写在 `note` 里并给出教材出处。

**原子映射**（`maps`）：每个字母代表一个原子，先写碳，`:` 后写氮：

```text
"CSm": "oaa_m(abcd) + accoa_m(ef) -> cit_m(efbcda)"
"OCBTm": "cbp_m(a:b) + orn_m(cdefg:hi) -> citr__L_m(cdefga:hib)"
```

- 方向可以按反应式或按地图显示方向写，脚本会自动对齐；系数为 2 的代谢物写两次。
- 每个字母在两边各出现一次，而且元素相同；没有定义原子的代谢物（如 AMP）只能作为标记的来源或出口。
- 原子数必须等于分子式里的 C、N 数（`partial` 的除外）。没写映射的反应列在 `skipped` 里并说明原因。

**预设**（`presets`）：`label` 是起始标记，`off` 是默认关掉的反应，`expect` 是要自动核对的教材结论：

| 写法 | 意思 |
|---|---|
| `{"met": "akg_m", "first": ["C4"]}` | 第一次被标记时，被标记的恰好是这些原子 |
| `"via": "PCm"` | 第一次标记由这个反应带来 |
| `{"met": "urea_c", "labeled": true}` / `"never": true` | 最终会 / 不会被标记 |
| `{"met": "mev__R_c", "atoms": {"equal": ["C1","C3","C5"]}, "by": 10}` | 到第 10 步为止被标记的原子；也可用 `include`、`exclude` |
| `{"before": ["oaa_m", "co2_m"]}` | 前者比后者先被标记 |

糖异生、磷酸戊糖途径会把标记慢慢打散到所有碳上，所以教材答案一般用 `first` 或带 `by` 的写法，不要用最终状态。每条 `facts` 都要有 `ref`。

```bash
python3 tools/tracing.py
```

```bash
python3 tools/tracing.py glc1
```

第一条逐个检查预设，第二条打印某个预设每一步新标记的原子；也可以 `--label glc__D_c:C1 --off PCm` 做临时实验。

## 8. 补词根词缀

[data/roots.json](data/roots.json) 有三部分：`morphemes`（词素：`forms` 是拼写，`short` 是图上注音用的中英文短释义，`note` 是词源或用法，`ref` 是教材出处）、`terms`（酶名辨析，必须有教材出处）、`plain`（普通英文词，不拆）。

```bash
python3 tools/roots.py
```

它列出地图上还拆不开的词。新加通路后如果出现这样的词，补上缺的词素或把普通词放进 `plain`。同一个拼写只能属于一个词素，否则校验报错。没有 `ref` 的词源说明是 AI 起草的，核对时以词典或教材为准，核对后可以补上出处。

## 9. 加一条能量账

在 [data/ledgers.json](data/ledgers.json) 的 `routes` 里加一项：

- `reactions`：路线用到的反应 id；
- `boundary`：允许进出的物质（BiGG id，带区室），例如糖酵解是 `glc__D_c` 和 `pyr_c`；
- `basis`：系数取 1 的那个反应；
- `expect`：教材总式里的物质和系数，并在 `text`、`ref` 里写原文和页码；`expect_atp`：教材的 ATP 产量。

系数不用自己写：脚本求出让其他中间物全部抵消的系数（货币分子 ATP、NAD(H)、CoA、H₂O 等除外）。

```bash
python3 tools/ledger.py 路线id
```

它打印系数、总式和 ATP 当量。报“中间物消不掉”时，通常是漏了一个反应，或要把某个物质列为边界；报“不唯一”时，是多加了只交换货币分子的反应。比较总式时不计 H⁺ 和 H₂O，HCO₃⁻ 与 CO₂ 视为同一物质。

## 10. 补组织标注

[data/tissues.json](data/tissues.json) 每个组织有若干组，每组：

- `state`：`on`（教材写明的主要工作）或 `off`（教材写明缺少或很少）；
- 用 `pathways`、`compartments` 或 `reactions` 选反应；
- `why` 写原因，`ref` 写出处（必填）。

按 id 点名的反应优先于通路级标注，例如脂肪组织整体不做糖异生，但保留 PEPCK（甘油新生）。同一反应在通路级既 on 又 off 会报错。只写教材明说的：没有标注的反应在网页上淡化，不表示这个组织没有它。

## 11. 放一个独立页面

一个文件夹就是一个页面：`extras/<id>/`，`id` 只用小写字母、数字和连字符。文件夹里要有入口 HTML 和 `extra.json`：

```json
{"title": {"zh": "…", "en": "…"}, "summary": {"zh": "…", "en": "…"},
 "author": "你的 GitHub 用户名", "case": "相关案例 id（可省略）", "entry": "index.html"}
```

页面必须离线可用，不能从别的网站加载脚本、样式、图片或字体；普通链接可以保留。校验会逐个文件检查，并报出行号。本机预览：`python3 tools/serve.py`，然后打开 `http://127.0.0.1:8765/extras/<id>/index.html`。发布时整个文件夹原样复制到网站的 `extras/<id>/`。


## 12. 加一条友链

欢迎其他同学（同届或往届）把自己的代谢网络作品加进来。列表在 [data/peers.json](data/peers.json) 的 `works` 里，显示在网站的“友链”窗口和独立的友链页面 <https://siyuanj.github.io/biochem-metabolic-network/links.html>。不需要在本机装任何东西：在 GitHub 上打开 `data/peers.json`，点铅笔图标编辑（GitHub 会自动 fork），加一条，然后发 Pull Request。

```json
{
  "id": "your-handle",
  "year": 2026,
  "repo": "your-handle/your-repo",
  "repo_url": "https://github.com/your-handle/your-repo",
  "web_url": "https://your-handle.github.io/your-repo/",
  "tags": ["Single-file", "Quiz"],
  "summary": {"zh": "一句话介绍你的作品。", "en": "One sentence about your work."}
}
```

| 字段 | 必填 | 说明 |
|---|---|---|
| `id` | 是 | 唯一编号，小写，通常用 GitHub 用户名 |
| `year` | 是 | 课程年份，整数 |
| `repo`、`repo_url` | 是 | `用户名/仓库名` 和以 `https://` 开头的仓库地址 |
| `web_url` | 是 | 在线网页地址（`https://`）；没有就写 `""` |
| `tags` | 否 | 几个英文短标签 |
| `summary` | 是 | 中英文各一句，只写作品本身，不写成员姓名 |
| `notice` | 否 | 原作者的使用声明，中英文各一句 |

规矩：只收本课程的公开作品，只放链接和一句话，不转载别人的课件截图或内容。Pull Request 会自动跑 `python3 tools/build.py --check --require-complete all`，格式不对时它会指出是哪一条、哪个字段。
