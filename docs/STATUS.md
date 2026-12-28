# STATUS

## 2026-12-28 09:48 EST · 优化移动端渲染流畅度与前端部署基础设施（Antigravity）

### 1. 这次做了什么
- 用户反馈：“然后 手机运行的时候 感觉有点卡 优化一下infra等”。
- **移动端交互与 SVG 渲染优化（`web/style.css`、`web/app.js`）**：
  - **覆盖层底部抽屉（Zero-Reflow Bottom Sheet）**：将 900px 以下的 `#windows` 改为覆盖在固定全屏 `#stage` 之上的 GPU 合成层（`translate3d(0, var(--sheet-dy), 0)`），拖动与吸附不再改变 SVG 视口尺寸，消除抽屉拖动触发整图重排；`#legend` 和 `#map-ctl` 通过 `--sheet-vis` 跟随可见高度，`fitTo()` / `keepInView()` 自动避开抽屉遮挡。
  - **手势零重排**：双指缩放（pinch/gesture）和镜头动画期间跳过中间帧的 `applyZoomStyle()` / `placeLabels()` 重算，手势结束后 60ms 统一补绘清晰标签；提高缩放样式节流阈值（`ZOOM_STYLE_MS = 200`）；`svgBox()` 在移动端同样复用 `ResizeObserver` 缓存；`pointermove` 中去除重复 DOM 写入。
  - **关闭移动端高开销特效**：在窄屏与触控设备（`@media (max-width: 900px), (pointer: coarse)`）上禁用覆盖 SVG 地图的 `backdrop-filter` 毛玻璃模糊（亮/暗主题均换用高不透明度纯净面板），并在 `refreshLens()` 中跳过 SVG 位移折射滤镜；给 `#stage` 和 `.panel` 增加 CSS `contain` 隔离。
  - **热路径数据结构与缓存优化**：`placeLabels()` 网格哈希改为整数键并缓存显隐/位置状态避免冗余 SVG 属性写入；`update()` 改用整数位掩码差异更新 DOM class、`renderLegend()` 与 `nbPins()` 增设无变化早退；`buildScene()` 改用 `DocumentFragment` 批量挂载；`buildCell()` 缓存最近 4 个已渲染细胞图（`cell.id|lang|dark`）。
- **加载与部署基础设施优化（`web/index.html`、`web/app.js`、`tools/build.py`、`tools/stamp_assets.py`、`.github/workflows/pages.yml`）**：
  - **按需懒加载 + 分帧绘制 SmilesDrawer**：`web/index.html` 移除首屏阻塞的 `vendor/smiles-drawer.min.js`（246 KB），改为首次展开结构式时按 `data-smiles` 异步加载（桌面端空闲预热，移动端首屏零下载解析），并将未缓存结构式按每帧 10ms 预算分片绘制；`tools/build.py` 的 `--single` 仍保留离线内联以保证单文件版完全可用。
  - **构建压缩与更快的 JSON 解析**：GitHub Pages 工作流（`.github/workflows/pages.yml`）加入 Node 22 + `esbuild@0.25.2` 压缩部署产物（`app.js` 455 KB → 294 KB，`links.js` 7.6 KB → 6.6 KB，`style.css` 99 KB → 79 KB）；`tools/stamp_assets.py` 将部署版 `_site/data.js` 改写为 `window.NETWORK_DATA=JSON.parse('...');`（保持 890 KB 体积并利用引擎原生 JSON 解析，仓库内 `web/data.js` 保持原样以兼容 `tools/report.py`），并同步覆盖 `data-smiles` 指纹校验。
  - **版本化 Service Worker 离线缓存**：`tools/stamp_assets.py` 自动生成 `_site/sw.js`（带 `?v=<hash>` 的静态资源与数据包走 cache-first，HTML 走 network-first 失败回退缓存，激活时自动清理旧版本缓存），`app.js` 仅在 `https:` 下注册；同步补充 `viewport-fit=cover` 与动态 `<meta name="theme-color">`。

### 2. 现在真实状态
- 门禁 `python3 tools/build.py --check --require-complete all` 末行 `OK`；`node --check web/app.js` 与 `tools/report.py` 数据加载均通过。
- 离线单文件版 `dist/metabolic-network.html` 在 Chrome for Testing 下打开 0 报错，`SmilesDrawer` 内联生效并正确绘制 PFK 结构式。
- 模拟线上 `_site`（esbuild 压缩 + `stamp_assets.py` 指纹与 `sw.js` 生成）在 Chrome for Testing 移动端配置（390×844、DPR 3、4× CPU 节流）下的前后实测对比：
  - **首屏冷启动**：`taskMs` 805.1 ms → **667.9 ms**，`loadWallMs` 653 ms → **580 ms**，首屏不再加载 `SmilesDrawer` 和折射滤镜。
  - **双指缩放（Pinch）**：`p95` 33.3 ms / `max` 50.1 ms / 8 帧掉帧 / layout 99.8 ms → **`p95` 16.7 ms / `max` 16.8 ms / 0 掉帧 / layout 2.2 ms**。
  - **底部抽屉拖动**：`max` 366.6 ms / 3 帧掉帧 / layout 90.4 ms → **`max` 16.8 ms / 0 掉帧 / layout 0 ms**。
  - **触控平移（Pan）**：`max` 33.3 ms / 1 帧掉帧 → **`max` 16.8 ms / 0 掉帧**。
  - **点选代谢物 ×10**：`p50` 31.2 ms / `max` 119.3 ms / 总计 415.5 ms → **`p50` 19.0 ms / `max` 43.7 ms / 总计 207.7 ms**。
  - **细胞视图二次切换**：首次 203.1 ms → 命中缓存 **39.7 ms**（约 5× 提速）。
- 桌面端回归测试（`node tools/perf.mjs --throttle 4 --runs 2`）：平移与窗口下平移均 0 掉帧（`max` 16.8 ms），滚轮缩放 `p95` 16.8 ms，点选 `p50` 14.1 ms，无性能回退。
- 已目视核对 4 张移动端截图（全图半屏、PFK 详情、细胞亮色、生长深色），布局、控件定位与深浅色主题均正常。

### 3. 卡在哪
- 无。

### 4. 还没验证的
- 真实手机（iOS Safari / Android Chrome）真机触控手感、Service Worker 二次访问离线缓存，以及推送后 GitHub Actions `pages.yml` 实际跑通情况。

### 5. 要用户定的
- 推送后可在手机上实测一次（建议刷新两次以触发新版 Service Worker 生效），如仍有特定页面或操作卡顿可继续定位优化。

## 2026-12-28 09:32 EST · 润色网站中英文文案，去掉 AI 腔并推送（Antigravity）

### 1. 这次做了什么
- 用户要求：“我发现我们有些文字太AI了 网站修改一下 比如什么先立规矩 这非常AI 把文字改的再流畅一些”“直接改网站就行 然后自动push”。
- 改动范围仅限网站数据与界面文案，未改动任何化学计量、酶编号、调控关系、教材引用、报告或 PPT：
  - `data/stages.json`：重写 13 步“生长”的全部中英文标题与五段正文，去掉“先立规矩”“把丙酮酸烧尽”“蛋白质也能烧，但氮有毒”“饿了要造糖”“存糖与取糖”“存得更密”“不打架”“空转”等口语化/模板化表达，改为流畅自然的生化表述。
  - `data/meta.json`：副标题由“代谢网络：长出来 · 看全貌 · 去检验”改为“代谢反应网络：构建 · 全图 · 检验”（EN：`Metabolic Network: Build · Explore · Verify`）。
  - `data/peers.json`：去掉“各展所长”“AI 协同的新一代网络”“涌现出”“早期开源先驱”等宣传腔。
  - `data/tracing.json`、`data/proteins.json`、`data/roots.json`、`data/cells.json`、`data/tissues.json`、`data/ledgers.json`、`data/cases.json` 及 4 条反应注释（`gluconeogenesis.json`、`nucleotide.json`、`ketone_bodies.json`、`glyoxylate.json`）：将面向开发者的字段说明、生硬翻译与口语化表达改写为清晰自然的读者说明，同时完整保留教材页码与“推断 vs 教材原文”的区分。
  - `web/app.js`、`web/links.js`：润色中英文 UI 文案（分幕标题由“第一幕 取能 / 第二幕 建造”改为“第一部分 · 分解产能 / 第二部分 · 生物合成”等；修正“快速上手”遗漏“细胞”应用及第 12 步空反应提示）。
- 重新运行 `tools/build.py` 生成 `web/data.js` 与 `dist/metabolic-network.html`。

### 2. 现在真实状态
- `node --check web/app.js && node --check web/links.js` 通过。
- 门禁 `python3 tools/build.py --check --require-complete all` 末行 `OK`，0 错误 0 警告。
- 用 `tools/headless_chrome.mjs` 启动 Chrome for Testing 访问 8 个视图（生长第 0/12 步、英文版、全图、示踪、细胞、友链弹窗、独立友链页），均 0 运行时异常，目视核对了关键视图截图。

### 3. 卡在哪
- 无。

### 4. 还没验证的
- GitHub Pages 线上构建部署结果（推送后自动触发 `pages.yml` 与 `check.yml`）；润色后的文案尚未经用户逐条审读。

### 5. 要用户定的
- 如需进一步微调某几处措辞或同步更新 README / 报告里的对应标题，可再告知。

## 2026-12-22 10:53 EST · 清理集群信息，公开汇报 PPT，推送（Claude）

### 1. 这次做了什么
- 用户决定：“换好并推送”“PPT也推送 单独给我看一下视频”。
- `docs/STATUS.md` 三处集群目录和 `video/iw/README.md` 五处 Slurm 账号换成占位符；真实值只留在本机 `docs/backup/uf-local.env`（Git 忽略）。旧章节只换了这三处字符串，其余文字未动。
- 汇报 PPT v4 原样放进仓库：`slides/BiochemistryOS-keynote-final.pptx`，README 的文件说明同步更新。
- 推送前把 8 个未推送的本地提交合并成一个，使集群信息不随历史公开。下面旧章节里的提交号（8a38da5、268da24、d09333a、b62aee7、ad67b17、98f9355 等）因此不在 GitHub 上，原提交保存在本机 `docs/backup/pre-squash-20261222-1055.bundle`。

### 2. 现在真实状态
- PPT 与 `dist/slides/BiochemistryOS-keynote-final-v4.pptx` 逐字节相同，22,442,277 字节，SHA-256 前缀 5511221f66ae。推送前检查：没有学号、邮箱、集群账号和本机路径；第 1、13 页有四位成员的英文姓名，文件属性里有最后编辑者姓名。
- 门禁 `python3 tools/build.py --check --require-complete all` 末行 `OK`。
- 完整视频、片尾视频和 Blender 工程仍只在本机 `dist/video/`，没有单独上传；PPT 内嵌的是 720p 版。

### 3. 卡在哪
- 无。

### 4. 还没验证的
- 没有在 PowerPoint 或 Keynote 里放映过；配乐没有人耳试听；教室设备未试。

### 5. 要用户定的
- 汇报限时多长，第 4、7、12、14 页隐藏哪几页；第 1、13 页一位成员的姓名写法是否统一。

## 2026-12-22 07:55 EST · 片尾特写版：宝石入槽加快，响指推近到手部；PPT v4（Claude）

### 1. 这次做了什么
- 用户要求：“运镜可以再优化一下 宝石进入的过程可以快一点 然后打响指的时候 更加聚焦一点”。
- 新增 `video/iw/closeup.py`、`closeup.sh`：在 Codex 的战甲版工程 a1 的副本上重排时间、重做后半段摄影机，另存为 a3；a1 只读。角色、动作、灯光不变。
  - 入槽：五颗宝石落在第 72–96 帧，每 6 帧一颗（原 90–126，每 9 帧）；中央宝石第 108 帧点亮（原 144）。
  - 响指：第 160–250 帧连续推近到拇指与中指的接触点，画面宽度约 0.51 收到 0.25（场景单位），f/2.8，脸和星空虚化；第 252–270 帧慢动作滑脱，第 270 帧响指位置不变，之后原速。
- `score.mjs`、`sound.sh`、`finish.sh`、`check.py`、`review.py`、`check_arm.py` 增加 `closeup` 模式，战甲版的参数不变。响指前旋律停下，只留三次低频心跳和摩擦声。
- 我的判断：总长保持 9.6 秒（全片 67.2 秒），省下的 1.2 秒给捏指和滑脱；重新渲染而不是裁切放大成片，以保住 1080p 清晰度。
- PPT 另存为 v4，只换第 2 页视频；v3 保留。

### 2. 现在真实状态
- UF 作业 56337302（28 个 CPU 分片，16 采样，252 帧，平均 19.8 秒一帧）、56337303（合成）、56337304（抽帧核对）全部 COMPLETED，走 burst QOS。
- `dist/video/`：`Thanos-Closeup.mp4` 288 帧 9.6 秒，`BiochemistryOS-Closeup-Finale.mp4` 432 帧 14.4 秒，`BiochemistryOS-Closeup.mp4` 2016 帧 67.2 秒，均为 1080p 30 fps H.264 加双声道 AAC，与 `.cache/snap-iw/a3/delivery/SHA256SUMS` 一致。`Thanos-Closeup.blend` 与 UF 端哈希一致，前缀 86c8a36a6ca9。
- 骨骼与宝石逐帧检查 252 帧通过；16 个时间点与渲染帧偏移均为 0，无相邻重复帧；响指声峰值晚 2.52 毫秒；两份二维码均可读。
- `dist/slides/BiochemistryOS-keynote-final-v4.pptx`：16 页，22.4 MB，`validate.py --original` 通过；与 v3 逐个部件比对，只有内嵌视频不同，且与 720p 文件逐字节相同。
- 门禁 `python3 tools/build.py --check --require-complete all` 末行 `OK`。

### 3. 卡在哪
- 本地提交没有推送：Codex 写的 STATUS 段落和 `video/iw/README.md` 含集群账号名与目录，公开仓库里目前没有这些信息。下一步：用户同意后换成占位符再推送。

### 4. 还没验证的
- 没有在 PowerPoint 或 Keynote 里放映过 v4；教室设备上的音量和颜色未试。
- 新配乐只核对了峰值、响度和对点，没有人耳试听；心跳声频率低，小音箱上可能听不清。

### 5. 要用户定的
- 是否把文档里的集群账号和路径换成占位符，再推送。
- 汇报限时多长，新加的四页（4、7、12、14）隐藏哪几页；第 1、13 页一位成员的姓名写法是否统一。

## 2026-12-22 06:48 EST · 汇报 PPT 换用战甲版视频，背景改成白色（Claude）

### 1. 这次做了什么
- 用户决定：视频直接用 Codex 做好的最后一版；背景改成白色（“我的codex做好视频了 你直接使用就可以了”“最后一份 然后 再修改一下 背景变成白色”）。
- 第 2 页内嵌视频换成 `dist/video/BiochemistryOS-Armor.mp4` 压成的 1280×720 版，播放时长同步改为 67200 毫秒。没有改动 Codex 的视频、工程和脚本。
- `slides/update_deck.py` 新增 `whiten()`：把四个版式的渐变背景图换成纯白，并去掉不再使用的两张背景图；若有页面自带背景则停下报错。
- 我的判断：“背景变成白色”指 PPT 页面背景，不是视频里的星空；另存为 v3，v2（宝石手套片尾、渐变背景）保留。
- 我此前做的原创角色试稿（未提交的 `video/blender/`）按用户的选择停用，源码移到本地 `.cache/catalyst/blender-src/`。

### 2. 现在真实状态
- `dist/slides/BiochemistryOS-keynote-final-v3.pptx`：16 页，22.8 MB（Git 忽略）。`validate.py --original` 通过；与换背景前的同一份逐个部件比对，只有四个版式及其关系文件变化，少了两张背景图。
- 内嵌视频与压好的文件逐字节相同：H.264 加 AAC，2016 帧，67.2 秒，15.0 MB。源片与 `.cache/snap-iw/a1/delivery/SHA256SUMS` 一致；720p 版最后一帧的二维码解码为 `https://siyuanj.github.io/BiochemistryOS/`。整片响度 −26.9 LUFS，峰值 −9.0 dBFS。
- LibreOffice 渲染 16 页，每页四角和上边缘取样均为白色，逐页看过无溢出或重叠。
- 门禁 `python3 tools/build.py --check --require-complete all` 末行 `OK`。

### 3. 卡在哪
- 无。

### 4. 还没验证的
- 没有在 PowerPoint 或 Keynote 里打开和放映过 v3；视频在教室电脑上的播放、音量和颜色未试。
- 第 2 页播放前显示的封面仍是影片第一帧（淡色渐变），白底上能看出一块浅色矩形。

### 5. 要用户定的
- 汇报限时多长：视频 67.2 秒，讲稿备注约 5 分钟，新加的四页（4、7、12、14）没有单独留时间。
- 第 1、13 页一位成员的姓名大小写与报告不一致，是否统一。

## 2026-12-22 03:54 EST · 战甲加速版交付（Codex）

- 用户要求的原装战甲与加速片尾已输出。我的判断是单独保留独立片、课程片尾和整片，使用 ad67b17 的代码。dist/video/ 下 Thanos-Armor.mp4 为 288 帧 9.6 秒、BiochemistryOS-Armor-Finale.mp4 为 432 帧 14.4 秒、BiochemistryOS-Armor.mp4 为 2016 帧 67.2 秒。可编辑工程 Thanos-Armor.blend 对应三维段，Thanos-Armor.png 为响指前定帧。没有改动课件和线上内容。
- UF 56316450 的 21 个 CPU 分片全部成功，共 252 张全幅图。56316894 导出并完整解码正式视频，通过 H.264 1080p 30 fps、双声道 AAC 检查。logs/export-56316894.log 记录短片第 270 帧对应 9 秒，附近声音峰值晚 2.54 毫秒，两份课程版二维码均读出项目地址。FFmpeg 提示缓冲队列积压，后续帧数和抽帧对齐验证通过。
- 56316895 验证 15 个时间点与渲染帧比对偏移均为 0，检查区间内无相邻重复缩略灰度帧。人工查看 .cache/snap-iw/a1/proof-0.jpg 和 proof-1.jpg，确认图标变形、宝石进入手套、拉远、转腕和响指衔接，画面为战甲与星云。正式输出与 .cache/snap-iw/a1/delivery/SHA256SUMS 一致。旧校服版的三份 MP4 也通过原校验文件的复核。
- 无阻塞，无须用户决定。尚未在课堂放映设备上验证音量与色彩。若要换节奏，先同步调整动作时间点、配乐和合成参数，再按 video/iw/README.md 重建。


## 2026-12-22 03:50 EST · 原版战甲与节奏调整（Codex）

- 用户决定取消校服，换回原来的造型并稍微加快。我的判断是沿用反馈后通过的 s13 转腕、表情、手套大小和连续拉远，恢复用户模型的金黑战甲、双臂及 v7 的星云布景。保留校服版，战甲版用 Armor 文件名。按 100 BPM 减一小节，12 秒压到 9.6 秒，保留第 264–287 帧的弹指与回弹原速。功能演示和二维码时长不变。
- 基于 b62aee7 的 main 提交 ad67b17。新增 video/iw/armor.py、armor.sh，调整合成、验收、音乐与说明。已自审曲线重采样、去遮罩和场景恢复、分片范围、配乐时间点与旧版输出隔离。静态完整性检查末行 OK。UF 仍用 /blue/<组>/<用户>/BiochemistryOS/catalyst-1222/iw，工作目录 a1。本地 .cache/snap-iw/a1/bake.sha256 与 export.sha256 记录版本，脚本、输入原片、v7、s13 和 a1 工程都与远端核对一致。
- UF 56316436 在 Blender 4.0.2 烘焙并试渲 12 帧。56316449 复读检查无缺失贴图，单机位和 21 根骨骼，252 帧关节和宝石跟随检查通过。56316513 重新编曲，56316841 以 640×360 占位序列测试 288、432、2016 帧并完成解码。dist/video/Thanos-Armor.blend 本地用 Blender 5.3.1 验证可读，摘要以 3b2395e3617d 开头。Thanos-Armor.png 来自第 259 帧，已目视核验。
- 等待 56316450 全幅渲染、56316894 导出和 56316895 抽帧验收。下一步检查正式 MP4、取回并核验哈希。未在课堂设备上放映。要用户决定的事项无。


## 2026-12-22 02:12 EST · 响指动画交付与验收（Codex）

- 用户要求五个应用变成宝石进入手套，镜头拉远，穿校服的灭霸打响指，无台词。按最后的手套方位反馈交付 s13。我的判断是同时保留独立短片、带二维码和署名的片尾、接回原功能演示的课程全片。没有改动旧宣传片、课件或线上网站。
- 本地 main 代码 d09333a，UF 目录 /blue/<组>/<用户>/BiochemistryOS/catalyst-1222/iw。56303618 完成 130 帧的手势预览。56303509 全部 21 个 CPU 任务完成，共 316 张 1080p 图。56303510 编码并完整解码三条视频通过。日志 logs/export-56303510.log 记录 H.264、30 fps、双声道 AAC，短片响指窗口音频峰值相对第 342 帧晚 2.54 毫秒。两个片尾二维码均读出项目网址。56303511 比对 15 个采样点，最小误差帧偏移均为 0，44 至 347 帧区间没有相邻完全相同的缩小灰度帧。已目视核对 .cache/snap-iw/s13/proof-0.jpg 和 proof-1.jpg 的应用过渡、拉远、侧目、捏指、释放和闪白。
- dist/video/ 下 Thanos-School.mp4 为 360 帧 12 秒，BiochemistryOS-School-Finale.mp4 为 504 帧 16.8 秒，BiochemistryOS-School.mp4 为 2088 帧 69.6 秒。三条片均通过 .cache/snap-iw/s13/delivery/SHA256SUMS 核对。Thanos-School.blend 和 Thanos-School.png 也核对 UF 原件一致。原始素材和运行产物不入 Git。
- 当前无阻塞。未在教室投影设备上测试，未对所有帧做逐三角面穿插检查。若后续改手势，先用 check_arm.py 和关键帧检查袖口、宝石与指腹，再渲染。要用户决定的事项无。


## 2026-12-22 02:05 EST · 校服版左腕、前臂与指尖（Codex）

- 用户反馈手套朝向不符合人体动作。自查发现原骨架把护臂和手掌绑在同一根前臂骨上，且捏指时会向反方向扭。我的判断是保留左手、0.81 倍护具及服装比例，按原模型腕关节位置分开手掌和护臂。以肩、肘、腕构成的平面为基准先展示手背，再转前臂露出指腹。袖口在肘部收拢，摄像机与指尖火花重新对齐。
- main 的 d09333a 提交了 video/iw 下的 arm_path.py、repose.sh、check_arm.py 和 README.md。项目静态检查末行 OK。UF 原目录下的 s10 完成 56302158、56302160、56302235，留在 s10/delivery-archive 对照。56303315 试渲 s11，修正了手指过横和开场露出面部的问题。56303372 试渲 s12 后发现绿宝石在转腕时悬空，56303417 核实底座相邻 80 个顶点均跟随拇指第一关节，已据此修正。
- 56303449 完成 s13 烘焙和 12 帧试渲，56303463 检查出 21 根骨骼、单机位、无外部贴图缺失，317 帧拇指和中指末节最近采样顶点距离约 0.27 毫米，342 帧约 26.04 毫米。56303573 逐帧验证 316 帧的腕关节层级、长度、移动和六个宝石落位，手腕相对前臂最大偏角 10.30 度以内，宝石落位后的中心偏差小于 0.12 毫米。这是动画场景单位下的采样结果，未作医学验证和全部网格的碰撞检查。
- 已核对 .cache/snap-iw/s13/bake.sha256 中 22 个制作脚本及工程的摘要。独立校验脚本 check_arm.py 另行同步验证。dist/video/Thanos-School.blend 的 SHA256 为 345b9357fd586990a5577b139beff8b6eecbffe1569b8f19f6b3c99128c6c9b8，本地 Blender 5.3.1 可读，定帧 Thanos-School.png 对应第 331 帧。
- 56303618 预览手势。56303509、56303510、56303511 负责全幅渲染、合成和复查，待回传新版视频后校验。暂时无额外阻塞。要用户决定的事项无。


## 2026-12-22 01:43 EST · 校服参考、布料与手套比例（Codex）

- 用户发来校服截图，并要求优化衣服僵硬和体型与手套的比例。截图留在 .cache/snap-iw/source/uniform-reference.png。我的判断是采用右图翻领、白肩、V 形红白嵌条，配合左图的皱眉和暖色教室。原始盔甲、早先宽版和旧背景都留作对比，不作为交付主片。
- 代码提交 268da24。新增 drape.py，给衣身、领口、袖子等写入抬臂、呼吸和回弹形态键，加入布面褶皱。手套和护腕围绕肘部缩至原倍率 0.81，头部为 1.045，同时校正指骨、摄影机、宝石和闪光。审查了相机连续性、顶点分组、衣领残甲、袖口穿插与关键帧。诊断中发现形态键范围输出沿用旧网格名，已修正并用 56302237 验证标签。项目完整检查末行 OK。
- 56301609、56301610 在收到参考图后撤销。56301754 和 56301939 试渲翻领版，56301983 复查；用户要求调整比例后撤销了尚未执行的 56301981 和 56301982。56302072 试渲布料与比例，56302114 复查 6 帧。56302161 验证 s10 单机位工程、动作和贴图，衣身和两只袖子的基础面数分别为 13888、14000、10304。源文件和运动脚本与 UF 端摘要一致，见 .cache/snap-iw/s10/scripts.sha256 和远端 s10/bake.sha256。此后仅诊断脚本 inspect_rig.py 的标签和单独评估脚本 review.py 有更新。工程 dist/video/Thanos-School.blend 的 SHA256 为 13228fc032c2f3e20455781b9e6e7bded8bc8e8a2bff1f8d7232a5d2cc5de850。
- 等待 56302158、56302160、56302235 依次渲染、编码和检查。尚未验证最终视频帧数和抽帧比对。要用户决定的事项无。

## 2026-12-22 01:34 EST · 深蓝校服与连续拉远（Codex）

- 用户要求提高建模质量和表情，参考「灭建国」校园短剧的效果，全程无台词。明确要深蓝运动外套，白色从肩头接到袖口，原先的上身太宽。镜头按用户要求从五个应用变宝石、落位，连续拉到穿校服的灭霸打响指。
- 我的判断是在教室中安排短暂停顿、侧目、眨眼、挑眉和不对称微笑，保留原项目配乐与音效。原盔甲版只留为中间工程及备份。更新 video/iw 下骨架、面部、校服、场景及合成脚本。本地 .cache/snap-iw 备份，UF 仍用上述 iw 目录。基线 8a38da5 加本次源码，18 个脚本的哈希已重新对比一致，详见 .cache/snap-iw/s6-check.sha256。
- 实测取消了旧排队作业 56300393。56300479 检查表情与拓扑，56300702 发现 Blender 4.0.2 不支持一项焊接参数，去掉后以 56300711、56300748、56300787 烘焙及复查。56300756 和 56300980 完成盔甲版 316 帧与编码，保存在 .cache/snap-iw/cinema。合成试跑 56300726、56300747、56300760 曾发现补帧长度和帧率冲突，显式设置 30 fps 后 56300781 通过。
- 56301082 量体，56301276 的初版太宽。56301426、56301454、56301489、56301574 分轮收肩、对白色拼接和连续运镜取景，改为直接读取动画曲线。56301597 核对 UV 岛，按完整头部边界去掉原盔甲残片。56301603 试渲 6 帧。56301611 重新打开 s6，44 至 359 帧只有一个摄影机，外部文件贴图缺失数为 0。dist/video/Thanos-School.blend 校验值前缀为 8d7cadb85640。校服版短片在 56301449 中发现同样的默认帧率问题，修正后 56301457 通过小尺寸合成检查。
- 阻塞与下一步为等待 56301609 完成正式渲染，再通过依赖作业 56301610 导出并复查。未验证最终成片的帧数、声画同步和二维码。要用户决定的事项无。

## 2026-12-22 01:16 EST · 上传模型的试渲与制作（Codex）

- 用户要求用新上传的 ThanosIW_Rig_V_T.blend 做响指动画。已将附件原样保存到 .cache/snap-iw/source，SHA256 为 20e3ba141f96138009c063116d50fadb7623fb7a53977b9c81284de84be7bb3d，UF 端复核相同。原工程和宣传片保留。
- 我的判断是在副本中用原网格和权重重建手部控制，分宝石归位、人物抬手和指尖特写三镜。自审了关节轴、控制器、逐帧相机、路径与任务分片。UF 目录为 /blue/<组>/<用户>/BiochemistryOS/catalyst-1222/iw。56300143 检查权重。Blender 4.0.2 读取较新版工程有提示，56300188 因原件缺少 givemechecker 调试纹理无法自动打包，关闭自动打包并移除该占位项。56300189、56300218、56300328、56300338 逐轮试渲，修正手指裁切、遮挡和对焦。56300339 完成 246、320 两帧全幅测试。
- dist/video/Thanos-Snap.blend 已取回，和远端 v5/Thanos-Snap.blend 哈希一致，前缀 74a3091c8fe1。Slurm CPU 数组 56300393 已提交。
- 阻塞与下一步为等待整段渲染后再编码。未验证整段画面连续性、声画同步及片尾扫码。要用户决定的事项无。

## 2026-12-22 00:55 EST · 课程片尾的模型选择（Codex）

- 用户决定：使用网上现成的灭霸模型，指定 [realcgi12 的 Blender 工程](https://www.cgtrader.com/free-3d-models/character/sci-fi-character/thanos-from-avengers-infinity-war)。不沿用我自行选择的 Catalyst 替代角色。保留原片、课件和另一会话的手部工程。
- 真实状态：基于 6fe2029 与未提交的 video/blender 源码试渲了替代角色。UF 工作区为个人 blue 目录下的 BiochemistryOS/catalyst-1222，试稿留在本地 .cache/catalyst-cut/。作业 56298285 输出 7 张检查图后因系统 FFmpeg 缺 libx264 失败，56298523 测了配乐，56298533 验证了独立 H.264 编码器和原始二维码。已取消尚未启动的 56298532，未生成新成片。项目 build.py 完整检查末行 OK。
- 阻塞与下一步：目前只有商品页链接，等用户上传模型和贴图后再检查手套、手指绑定与动画。不要继续渲染替代角色。
- 未验证：所选工程能否直接控制拇指与中指、指尖接触与遮挡、合成与播放效果。
- 要用户决定的事项：无。所需素材见上。

## 2026-12-22 00:35 EST · 汇报 PPT 更新：数字、截图、视频、网址，加四页报告图（Claude）

### 1. 这次做了什么
- 用户把 `BiochemistryOS-keynote-final.pptx`（12 页，已手工改过）下载到本机（“已下载好了”），接着做 12-21 要求的“修改一下 … 报告里面的一些图也可以放进去”。
- 新增 `slides/update_deck.py`（python-pptx）：读原件、写新文件，只改列出的地方；每处旧文字必须恰好出现一次，否则停下不写。
  - 数字读自 `tools/facts.mjs`：15→22 个模块，189→216 个反应，152→177 个代谢物，元素配平 180→207，示踪题 15→17，预期结果 53→61，能量路线 11→13，膜蛋白 8→12；讲稿备注里的同一批数字一起改。
  - 7 张网页截图、二维码、第 2 页内嵌视频（换成 64.8 秒新片，1280×720）及其播放时长、网址文字和超链接。
  - 新增四页，每页带英文讲稿和图片替代文字：第 4 页共享代谢物（图 5a、5b、5c），第 7 页调控矩阵（图 4a），第 12 页糖尿病时间线（图 6c），第 14 页 AI 流程与核对（图 8 的三个 panel）。
- `node tools/report_figures.mjs --set slides` 重拍 `slides/fig/s2`–`s8`；`slides/fig/qr.png` 换成 `docs/media/qr.png`；`slides/build_deck.mjs` 的网址改成新地址。
- `tools/slide_figures.py`：导出时去掉 panel 字母和 “(Figure 8)”“as in Figure 2” 这类只在报告里有意义的字样；改用 pdftocairo 出透明底；两次排版和转图并行。
- 我的判断：选图 4a、5、6c、8（用户此前说好看的几张），各跟在内容对应的那一页后面；原件不覆盖，新文件加 `-v2`；PPT 含成员姓名，不进 Git。

### 2. 现在真实状态
- 新文件 `dist/slides/BiochemistryOS-keynote-final-v2.pptx`：16 页，17.4 MB（Git 忽略）。原件副本在 `.cache/ppt-20261222/received/`，SHA-256 前 16 位 `3f4a01b2539760fc`，未改动。
- pptx 技能的 `validate.py --original` 通过；与原件逐页比对 XML：原有 12 页顺序不变，差别只有上面列出的数字、网址和视频时长；包内没有旧网址。
- 内嵌视频与压好的 720p 文件逐字节相同：H.264 加 AAC，1944 帧，64.81 秒。最后一页的二维码解码为 `https://siyuanj.github.io/BiochemistryOS/`。
- 16 页用 LibreOffice 渲染后逐页看过，没有文字溢出或重叠；LibreOffice 缺中文字体，第 6、15 页的中文在预览里显示为空白或方框，原件同样如此。
- `python3 tools/slide_figures.py` 末行 `OK`（8 张图、23 个 panel）；门禁 `python3 tools/build.py --check --require-complete all` 末行 `OK`。

### 3. 卡在哪
- 无。

### 4. 还没验证的
- 没有在 PowerPoint 或 Keynote 里打开过新文件，也没有放映过；视频在教室电脑上的播放、手机扫码仍未试。
- 讲稿备注的时间安排（0:20–4:25，共约 5 分钟）没有给新加的四页留时间，也没有算 64.8 秒的视频。
- 图 4a、5 的小字是按报告版面排的，投影上能否看清没有试过。
- 第 14 页图里写着“人工核对之后新增的内容，作者核对 pending”，与报告一致；这部分人工核对还没做。

### 5. 要用户定的
- 汇报限时多长：时间不够时隐藏新加四页中的哪几页。
- 第 1、13 页一位成员的姓名大小写与报告不一致，是否统一。

## 2026-12-21 23:35 EST · 宣传片加宝石手套片尾；报告图导出给 PPT；PPT 待取回（Claude）

### 1. 这次做了什么
- 用户要求：“我刚刚把PPT发送到slack里面了 修改一下 然后更新视频 报告里面的一些图也可以放进去”；片尾“5个图标像复仇者联盟的无限宝石一样 然后装到灭霸的手套里面 … 视频最后显示这几个功能变成宝石 然后进入灭霸的手套 然后打响指 弹出我们的二维码”。
- 宣传片片尾（`video/`）：
  - 新增 `src/scenes/Gauntlet.tsx`（216 帧，3 小节）：标题 “Five apps. One network.”，网页 Dock 里五个应用的图标（Grow、Atlas、Stress-test、Trace、Cell）弹出后变成切面宝石，升到顶部；金色手套从下方升起；宝石按半拍一颗飞进拇指和四指的槽位；五条光线汇到手背，中间的 Kernel 宝石点亮；手套发光、轻抖，中指下折、拇指回弹，冲击环和彩色碎片，画面变白。
  - `src/scenes/Outro.tsx` 改写（144 帧）：从白屏淡出，二维码卡片带回弹弹出、六色碎片散开；左边片名、四人姓名、课程名、网址。
  - 新增 `src/Glove.tsx`（手套）、`src/Gem.tsx`（宝石）、`src/gems.ts`（五个应用的颜色和图标路径，图标照抄 `web/app.js` 的 ICONS）。
  - `make_bgm.mjs`：配乐延长到 27 小节；每颗宝石落位一声上行钟音（F5、A5、C6、D6、F6），Kernel 点亮一个和弦，响指前一段渐强，响指是一声短促的高频噪声加低频闷响；琶音和低音延到第 24.5 小节，片尾钟音挪到第 25–26 小节。
  - `render.mjs`：每次渲染都重新生成配乐（保证配乐长度跟片长一致），并从 `docs/media/qr.png` 复制二维码到 `video/public/qr.png`（`video/.gitignore` 排除）。
  - `src/Promo.tsx`、`src/Root.tsx`：时间线加 Gauntlet，全片 1764 帧改为 1944 帧。
  - 先重录了 7 段网页录屏（`node tools/promo_clips.mjs`），顺带验证 12-17 换过的 Chrome for Testing 启动器整段录制可用。
- 报告图导出给 PPT：新增 `tools/slide_figures.py`，用报告自己的构建目录（`dist/report/paper/`）和 LaTeX preview 包，把 8 张图（去掉图注）和 23 个 panel 各排成一页，再用 pdftoppm 转成 300 dpi PNG，写到 `dist/slides/report-fig/`（Git 忽略）。
- `README.md`、`video/README.md` 同步。
- 我的判断：
  - “5 个图标”取报告图 1c 和 Dock 里的五个应用；手套上第六个槽位放 Kernel（图 1a 的 “BiochemistryOS (Kernel)”），表示五个应用读同一个网络。
  - 手套、宝石都是自己画的 SVG，片中不出现漫威的图片、角色名、片名或音乐，只借“宝石装进手套、打响指”这个梗。
  - 片长由 58.8 秒变 64.8 秒；前面七段功能没删减。
  - 宝石配色：Grow 绿、Atlas 蓝、Stress-test 红、Trace 橙、Cell 紫、Kernel 黄。
  - 打响指只做了简化表现（中指缩短表示下折、拇指转动），没有画逐帧的手指动画。

### 2. 现在真实状态
- 成片（2026-12-21 23:26 EST 渲染，ffprobe 实测）：1920×1080，30 帧每秒，1944 帧，64.8 秒；有声版 31.0 MB（另有 AAC），无声版 28.4 MB；两版画面流 MD5 相同（1e2030ec3dfb07e414ababc9e40ad259）。blackdetect 0 处黑帧。配乐整体 −23.9 LUFS（原来 −23.7），true peak −9.7 dBFS；分段峰值：正片 −10.8、宝石钟音 −12.6、响指 −10.5 dBFS。
- 片尾最后一帧（第 1943 帧）的二维码用 jsqr 1.4.0 解码，结果是 `https://siyuanj.github.io/BiochemistryOS/`。片尾 360 帧按半尺寸渲染逐段看过（图标、变宝石、飞入、光线、发光、下折、闪白、二维码卡片、署名）。
- 重录的 7 段录屏帧数与场景要求一致（152、188、332、152、116、188、116），用时 2 分 22 秒，结束后没有残留的测试浏览器；`web/data.js` 重新生成后与仓库一致。新旧录屏的亮度 PSNR 约 34–36 dB：差别是网页菜单栏的时钟（旧 “Fri, Dec 11 09:37 AM”，新 “Mon, Dec 21 11:19 PM”）和新版浏览器的字形渲染，内容逐帧对照一致（抽看 grow 第 249 帧）。
- `npx tsc --noEmit` 和 `npx eslint src`（video/）无报错。
- `python3 tools/slide_figures.py`：31 秒，写出 fig1–fig8 和 fig1a–fig8c 共 31 张 PNG（例如 fig4a 1994×1595、fig8 1994×964），末行 `OK`；图 4a、5a、6c、8 看过，与 PDF 一致。图里不含成员姓名（`figures/*.tex` 里 `\member` 0 处）。
- 门禁 `python3 tools/build.py --check --require-complete all`（23:32 EST）末行 `OK`。
- 旧成片和旧录屏备份在 `.cache/backup-20261221-gauntlet/`（Git 忽略）。

### 3. 卡在哪
- PPT 文件没拿到：Slack 私信里的 `BiochemistryOS-keynote-final.pptx`（2026-12-22 12:12 北京时间发出，14.2 MB）超过 Slack 连接器 10 MB 的读取上限；Claude in Chrome 扩展连续两次显示未连接；应用内置浏览器打开的是 Stanford Slack 登录页，账号密码只能由用户输入。下一步：用户在 Slack 里下载这份文件到“下载”文件夹（或在内置浏览器里登录 Slack），再按第 5 项改 PPT。

### 4. 还没验证的
- 新片尾没有人耳试听，没有在教室电脑和投影上播放过；二维码没有用手机对着屏幕扫过。
- 打响指的动作是否一眼看得出是“打响指”，需要人看一遍成片判断。
- 新片 64.8 秒，超出最初定的 30–60 秒范围。
- PPT 还没改：两版 PPT 的数字、截图、网址和二维码仍是 12-10 的旧版。

### 5. 要用户定的
- 把 Slack 里那份 PPT 下载到本机（或在内置浏览器里登录 Slack）。

## 2026-12-17 22:30 EST · macOS 无头浏览器隔离（Codex）

### 1. 这次做了什么
- 用户要求查明后台 Chrome 的来源并防止它截走外部链接。12 月 10 日 13:12:53 的 Antigravity 临时测试 `verify_ui.mjs` 创建了 `biochem-verify-` 用户目录。13:12:58 的步骤 282 记录了变量 b 重复声明导致的异常。原脚本在成功路径才关闭浏览器，异常退出后无头进程留在后台。排查时未发现定时启动该脚本的配置。
- 我的判断是同时隔离应用标识和进程生命周期。本地提交 `e6f4144` 将 `perf.mjs`、`promo_clips.mjs`、`report_figures.mjs` 接到 `tools/headless_chrome.mjs`，更新了项目规则、README、AI 记录。仓库外原会话的 `verify_ui.mjs`、`verify_p2_browser.mjs` 也已改用同一个启动器。旧副本在本机 `.cache/chrome-isolation-Pgxrnxba/backup/`，未改动测试历史记录。

### 2. 现在真实状态
- macOS 27.0、Node v26.10.0。Google 官方 Chrome for Testing 159.0.8154.112 装在本地 `.cache/chrome-mac-arm64/`，下载包 SHA-256 为 `5e17989f49537c43cc79c976d395f59fdae24d3e5c819922fd7ead662d9ad743`。无头工具只使用临时配置。自审和交叉审查后补了重复信号与连接断开时的清理。
- `node --test tools/headless_chrome.test.mjs` 通过 5/5，覆盖拒绝日常 Chrome、抛错、连接断开、SIGTERM、SIGKILL。22:28 EST 两个浏览器并行时，文本编辑中的 HTTPS 链接在日常 Chrome 打开，结束后无残留测试进程。未改 macOS 默认应用。
- 两份临时脚本各生成 7 张、1 张图，均报告 0 个运行时错误。`report_figures.mjs --only fig1` 生成 2880×1800 PNG，`promo_clips.mjs --probe` 正常返回和故意抛错两种情况已检查，`perf.mjs` 指定普通 Chrome 被拒绝。核查文件在本地 `.cache/chrome-isolation-Pgxrnxba/`。`python3 tools/build.py --check --require-complete all` 最后一行 `OK`。仅做本地提交。

### 3. 卡在哪
- 无。清除项目缓存后按 README 重新安装 Chrome for Testing。

### 4. 还没验证的
- 本次只验证浏览器启动、网页加载和回收，未重做课程内容核对、全片录制或完整性能基准。SIGKILL 可留下临时目录，测试确认浏览器退出。其他项目独立启动日常 Chrome 的行为不受此处限制。

### 5. 要用户定的
- 无。

## 2026-12-12 01:45 EST · 报告 PDF 已提交到网络学堂（Claude）

### 1. 这次做了什么
- 用户决定：对“`docs/STATUS.md` 和 AI 日志里那两行组员姓名要不要换成 GitHub 名”回答“就这样吧”，保持原样；并要求“帮我提交”。
- 提交（按 thulearn-cli 的流程，命令在用户的 Terminal 面板里运行，因为沙箱读不到 Chrome 会话）：
  - 提交前只读查询：账号是第一作者本人；课程 ID 与 README 一致；作业 Comprehensive homework 只有一项，状态“未交”，截止 2026-12-14 23:59（北京时间）；作业目录里的 `.xszyid` 与现场查到的学生作业 ID 一致。
  - 文件：`dist/report/BiochemistryOS-report.pdf`（第四版，2026-12-12 01:09 EST 生成，即发给用户看的那一份），先复制到 `docs/提交回执/2026-12-12/`，上传的是这份副本，文件名不变。
  - `learn submit` 调用一次，作业正文留空，退出码 0。
  - 提交后只读回查，并把服务端附件下载下来比对。
- 改动的文件：`.gitignore`（排除 `docs/提交回执/`）、`README.md`（资料位置加一行）、`docs/ai-log/siyuanj.md`。
- 我的判断：文件名不改（此前各章作业的文件名带姓名，这次没有带；PDF 首页有四位成员的姓名和学号）；回执含学号，放在被忽略的目录里。

### 2. 现在真实状态
- 网络学堂（回查时间 2026-12-12 01:44 EST）：Comprehensive homework 状态“已交”，列表 `zyListYjwg`；附件 `BiochemistryOS-report.pdf`；服务端提交日期 2026-12-12 14:44（北京时间），在截止前约 2 天 9 小时；尚未批改。
- 附件核对：服务端下载 3423887 字节，SHA-256 `dc49a8f014785770e02bfd10f5e14caca3f10598d6721801225526b3ea17ca45`，与本地副本一致（`matches_local=true`，`verification.passed=true`）。
- 提交前对 PDF 的检查：13 页、A4、20 个字体全部内嵌；四位成员的中文名、英文名和学号都能在 PDF 文字里找到；没有 `??` 和 TODO；生成后 `report/paper/`、`tools/report_pdf.py` 没有更新的改动。
- 回执：`docs/提交回执/2026-12-12/`（`记录.md`、`提交清单.json`、`提交前查询.json`、`提交后回查与附件哈希.json`、`提交命令输出.log`、PDF 副本），只在本地。

### 3. 卡在哪
- 无。

### 4. 还没验证的
- 其余三位组员是否要各自用账号再交一份（页面写“每人独立完成一份作业”）；这次只交了第一作者账号的一份。
- 老师是否接受只交 PDF、网页以链接形式给出；没有问过。
- 上一节列出的内容核对项（“双功能蛋白”一句、引言的概括、英文名拼法、图 6c 小标题）在提交时仍未人工核对；截止前可以重新提交覆盖。
- 同一课程还有 Ch25（截止 2026-12-14 23:59）和 Questionaire（截止 2026-12-31 23:59）两项“未交”，不属于本项目，这里只记一笔。

### 5. 要用户定的
- 是否通知其余组员各自提交同一份 PDF。

## 2026-12-12 01:25 EST · 报告 PDF 第四版：图表挪回各自小节，调整分页（Claude）

### 1. 这次做了什么
- 用户要求：先让我“看看文件”，我逐页看完后列出排版问题并提出方案；用户回复“好，调整排版”。
- 改动（只动排版，正文文字和数字不变）：
  - `report/paper/report.tex`：每张图的声明从小节正文之后挪到小节标题之前；图 1、2、5、6、7、8 和表 1 放页底（`[!b]`），图 3 放页顶（`[!t]`），图 4 单独一页（`[!p]`）；表 1 改 8.5 pt、行距收紧、两列加宽；日期并入课程一行。
  - `report/paper/style.tex`：正文行距 1.16 改 1.10（图内用 `\AtBeginEnvironment{figure}` 保持 1.16）；段间距 0.35em 改 0.3em；图注行距 1.02；`\section`、`\subsection` 上下间距略减；图文间距 12 pt 改 10 pt；首页标题上方的空白去掉；禁止段落单独一行落在页顶或页底；单独一页的图顶端对齐。
  - `report/paper/figures/`：`fig1/2/5/6/7/8.tex` 改放置参数；`fig4.tex` 改 `[!p]`；`fig2.tex` 的 2b 示意图纵向放大（y 由 1.3 cm 改 1.55 cm），填掉底部空白；`fig6.tex` 五处间距共减约 6 pt。
  - `tools/report_pdf.py`：图 4 矩阵行高 0.31 cm 改 0.37 cm，占满一页；新增 `--layout`，逐页列出标题、图表位置和页底留白。
  - `README.md`、`docs/12-11 报告PDF与多panel图方案.md`（“第四版的变更”）、`docs/ai-log/siyuanj.md` 同步更新。
- 我的判断：
  - 图放页底而不是页顶：这样读起来是“小节标题、头几行、图、其余正文”，图在自己的小节里面。
  - 图各占 60%–77% 页高，一页排不下“图加整节正文”，所以每节的后半段正文在下一页续完。
  - 行距、段距等的收紧是为了让每节标题和它的图排进同一页；没有删改任何句子。
  - 最后一页只有参考文献（页数仍是 13）；没有再压成 12 页。
  - 图 2a 中间几个通路名仍偏挤、图 7b 的 panel 标题与植物细胞一栏不完全对应，这两处没动。
- 更正：上一轮向用户汇报“第 6、7、9 页底部各空约 15%”是我估错的，按当时的渲染图量是 5%–6%。

### 2. 现在真实状态
- `python3 tools/report_pdf.py --final --layout`（2026-12-12 01:1x EST）：`wrote dist/report/BiochemistryOS-report.pdf (13 pages; the text without figures is about 3679 words)`，最后一行 `OK`。逐页清单（位置是占版心高度的百分比，图表按图注首行计）：

| 页 | 页底留白 | 内容 |
|---|---|---|
| 1 | 0.0% | Introduction 73% |
| 2 | 1.8% | Results 11%，2.1 16%，Figure 1 90% |
| 3 | 2.0% | 2.2 11%，Figure 2 92% |
| 4 | 2.2% | 2.3 26%，Table 1 52% |
| 5 | 0.3% | Figure 3 60%，2.4 75% |
| 6 | 2.1% | Figure 4 88% |
| 7 | 0.7% | 2.5 22%，Figure 5 91% |
| 8 | 1.3% | 2.6 18%，Figure 6 90% |
| 9 | 2.0% | 2.7 16%，Figure 7 90% |
| 10 | 3.8% | Discussion 16%，Methods 70% |
| 11 | 4.3% | Use of AI tools 25%，Figure 8 89% |
| 12 | 3.4% | Data and code availability 34%，Author contributions 49% |
| 13 | 73.3% | References |

- `dist/report/paper/report.log` 里 `Overfull` 0 处；PDF 文字里没有 `??`。
- `python3 tools/build.py --check --require-complete all`：最后一行 `OK`。
- 13 页都按 100 dpi 渲染成图片看过。
- 这次改动新增的行里没有成员的姓名、英文名和学号（脚本对 `git diff` 的新增行核对，12 个字符串，0 处）。
- 提交 `8826485` 已推送到 `origin/main`；GitHub 上该提交的 `check` 和 `pages` 两个运行都是 success，线上首页返回 200（2026-12-12 01:3x EST）。PDF 只在本地 `dist/report/`。

### 3. 卡在哪
- 无。

### 4. 还没验证的
- 用户还没看第四版。
- 分页依赖现在的正文长度：正文、图注或图的高度一变，某张图可能掉到下一页，改后要用 `--layout` 重新看。
- 表 1 的 8.5 pt 字在纸面上是否够大，没有打印看过。
- 图 6b 的 “Table 19-5; p. 759”：查了 `data/ledgers.json`，是两条分开的出处（表 19-5 和第 759 页），不是说表在第 759 页；第 759 页的原文没有对。
- 顺带发现（不是这次引入的）：公开仓库里有一位组员的中文姓名，共 7 行，都是同一个人：其本人的 `docs/ai-log/quanshengjie604-beep.md` 5 行、`docs/STATUS.md` 旧章节 1 行、`docs/ai-log/siyuanj.md` 1 行（提交 `6d9a65f`，2026-12-10）。学号在已跟踪的文件里 0 处。
- 上一节列出的几项仍未验证：“双功能蛋白”一句、引言的概括、英文名拼法、图 6c 小标题、正文生化表述未重新对教材。

### 5. 要用户定的
- `docs/STATUS.md` 和 `docs/ai-log/siyuanj.md` 里那两行组员姓名要不要换成 GitHub 名（其本人的日志里是自己写的）。
- 上一节的三项仍待定：英文名拼法和作者栏、是否每人各交一份、何时用 `learn` 提交。

## 2026-12-11 13:29 EST · 报告 PDF 第三版：按期刊文章改写，去掉防御性写法（Claude）

### 1. 这次做了什么
- 用户要求：检查报告的风格，按正式期刊文章的风格来写，不要出现防御性写作。
- 改动（`report/paper/report.tex` 全文重写，内容和数字不变）：
  - 结构改为期刊文章：Abstract、1 Introduction、2 Results（2.1–2.7）、3 Discussion、4 Methods、5 Use of AI tools、Data and code availability、Author contributions、References。
  - 小节标题去掉“(requirement 1)”一类的标注；作业五项要求的对应位置只在首页灰框里列一行。
  - 教材页码改为带编号的引用（如 `[1, pp. 574–575]`）；新增 9 条参考文献。
  - 删掉或改写的防御性写法：“as the assignment suggests”“it is meant to be opened”“A network earns trust when…”“not simulated… labeled as one”“not from our judgment”“The comparison stops at one point”“Anything the AI wrote from memory was treated as unverified”“The AI made mistakes, and the checks caught them”“No panel is a screenshot”，以及 AI 认错同学的那件事。“Simplifications and limits” 一节并入 Discussion 和 Methods，按范围陈述。
  - 引用的中文提示词改为英文译文两例；完整记录仍指向 `docs/ai-log/`。
- 改动（图）：`figures/fig1.tex`–`fig8.tex` 的图注和 panel 标题改成正式写法；图内文字只改措辞（如 “Switched on by” 改 “Activated by”，“nothing written from memory counts until it is checked” 改 “every statement is verified before publication”，“Content of the last two days / open” 改 “Content added after manual review / pending”）。图 6a 关于柠檬酸编号的说明从图内移到图注（`tools/report_pdf.py` 的 `TRACE_FACTS`）；图 6c 的小标题改写（`CASE_HEADS`）。
- 我的判断：
  - 哪些算防御性写法：替读者预设质疑再辩解的句子、强调“不是什么”的句子、过程性的自我证明。
  - 保留一句事实陈述：人工复核之后新增的内容已由脚本和另一次 AI 交叉核对，人工复核待做（正文一句，图 8b 一行）。这是现状，没有删。
  - Author contributions 和 Data availability 不编号；Data availability 放在 Author contributions 之前，成员一节仍在正文之后。
  - 参考文献用 Nature 的写法，作者超过五人写第一作者加 et al.。
  - 新增一句生化内容：胰高血糖素和胰岛素通过 PFK-2/FBPase-2（同一双功能蛋白的两种活性）起作用，引 Fig. 15-19。

### 2. 现在真实状态
- `python3 tools/report_pdf.py --final`（2026-12-11 13:29 EST 前后）：`wrote dist/report/BiochemistryOS-report.pdf (13 pages; the text without figures is about 3675 words)`，最后一行 `OK`；`report.log` 里超宽行 0 处。页数由 12 变 13，多出的是引言和参考文献。
- `python3 tools/build.py --check --require-complete all`：最后一行 `OK`。
- 参考文献核对：7 条期刊论文用 Crossref API 按 DOI 核对了作者、题目、期刊、卷和页码；LabOS 用 arXiv API 核对了题目、第一作者和年份（共 33 位作者）；教材按 6th edition 2013 年版写。
- 新引用的教材图号在 `data/textbook_figures.json` 里查过：Fig. 15-1（p. 588）、Fig. 15-19（p. 606，Regulation of fructose 2,6-bisphosphate level）、Table 19-5（p. 760）。
- 13 页都渲染成图片看过；首页、图 3、图 6、图 8 另放大看过。
- 改动的文件里没有成员的姓名、英文名和学号。
- 提交 `2cd9278` 已推送到 `origin/main`；GitHub 上该提交的 `check` 和 `pages` 两个运行都是 success，线上首页返回 200。PDF 只在本地 `dist/report/`。

### 3. 卡在哪
- 无。

### 4. 还没验证的
- 用户还没读第三版。
- “双功能蛋白”这个说法来自 AI 对教材的记忆，只核对了图号存在，没有对教材原文。
- 引言里对传统代谢图和基因组尺度模型的概括是 AI 写的，没有出处。
- 引言引的 “Chs. 15 and 23” 是按章名判断的，没有逐页核对。
- 图 6b 显示的出处是数据里的 “Table 19-5; p. 759”，而索引里 Table 19-5 在 p. 760；没有查 p. 759 指的是正文还是页码写错。
- 上一版列出的几项仍未验证：英文名拼法、图 6c 小标题、正文生化表述未重新对教材。

### 5. 要用户定的
- 无新增；上一节的三项（英文名拼法和作者栏、是否每人各交一份、何时用 `learn` 提交）仍待定。

## 2026-12-11 13:00 EST · 报告 PDF 第二版：去掉带框截图，改成提取元素加标注（Claude）

### 1. 这次做了什么
- 用户要求（看完第一版后）：作者栏用英文名，下面写学号；Team and contributions 放到后面；图里不要“外面套一个彩色边框的截图”，把关键部分提取出来独立呈现，旁边加图标、注释或逻辑关系；4a、5a、6c、图 8 好看；标题太随意，要有学术感。
- 我的判断：
  - 用户第 3 点说的是“截图放进色块”的那些 panel，所以所有截图 panel 都换掉；用户点名好看的 4a、5a、能量账和图 8 保持不变。
  - 用户消息的第 5 点是空的，“类似这种”的示例图没有收到，按文字理解执行。
  - 标题定为 “BiochemistryOS: An Integrated and Validated Network of Carbohydrate, Lipid, Amino Acid and Nucleotide Metabolism”。
  - 英文名是我按拼音写的（名在前、姓在后），写在不入库的 `report/members.local.json` 的 `name_en`，需要本人确认拼法。
- 改动：
  - `report/paper/report.tex`：新标题；作者栏为英文名加学号；Team 一节移到 AI 一节之后（现为第 4 节）；“This report” 一段改写；附录 B 注明 LabOS 的 arXiv 编号 2510.14861。
  - `tools/report_figures.mjs`：截图可以透明底（`clear`）；只导出数据不截图（`dataOnly`）；导出各通路在整张图上的位置（`titles`）；细胞图只留图形不留文字（`cellArt`）；整张图里“同一代谢物画两次”的虚线调淡。
  - `tools/report_pdf.py`：新增生成器 `gen_mapfig`（整张图加排版的通路名）、`gen_switch`（两种激素的开关）、`gen_cells`（带引线标注的肝细胞和另外三种细胞）；重写 `gen_trace`（碳原子画成圆点）、`gen_paths`（路径画成一条带站点的线）、`gen_case`（病例时间线）。
  - `report/paper/figures/fig1.tex`–`fig7.tex`、`style.tex`：按下表重排。
  - `report/paper/fig/`：删掉 17 张旧截图，现有 12 张透明底图形、1 张结构式、1 张二维码和 3 个 JSON。

| panel | 第一版 | 现在 |
|---|---|---|
| 1b | 桌面截图 | 画出来的桌面示意图（菜单栏、地图、窗口、Dock），四个编号在下面解释 |
| 1c | 五张缩略截图 | 五个应用各一个图标、一个问题 |
| 2a | 整张图截图 | 透明底的整张图，通路名由脚本排在各自位置 |
| 2b | PFK-1 局部截图 | “一个反应怎么画”的示意图，各部分带引线说明 |
| 3a | 六张带框截图 | 六张透明底快照放在一张白卡上，用箭头连起来 |
| 3c | 讲解卡加截图 | 五个问题排成一条，各配图标 |
| 4c | 两张激素截图 | 两种激素各一条因果链：信号 → PFK-2/FBPase-2 → F2,6BP → PFK-1/FBPase-1 → 糖原 → 结果 |
| 5b、5c | 路径截图加代谢物链 | 路径画成带站点的线，按通路着色，底色标出细胞器 |
| 6a | 示踪截图加路线 | 每个代谢物画成一排碳原子，带标记的涂色 |
| 6c（原 6d） | 病例截图加卡片 | 六步时间线，每步列出变快、变慢的酶和代谢物 |
| 7a | 肝细胞截图 | 肝细胞图形加引线标注，各区室的反应数按通路列出 |
| 7b | 三张细胞截图 | 三种细胞各一栏：图形、作用、能做和不能做的事 |

### 2. 现在真实状态
- `python3 tools/report_pdf.py --final`（2026-12-11 13:00 EST 前后运行）：`wrote dist/report/BiochemistryOS-report.pdf (12 pages; the text without figures is about 3033 words)`，最后一行 `OK`。
- `python3 tools/build.py --check --require-complete all`：最后一行 `OK`。
- `node tools/report_figures.mjs --set paper` 从头重跑一遍，16 个文件（二维码以外的全部）重新写出，之后 PDF 仍是 12 页。
- `dist/report/paper/report.log` 里超宽行 1 处，0.63 pt（附录 A 的命令行），低于脚本的报错阈值。
- 12 页都渲染成图片看过；图 1、2、5、7 另放大看过。
- 本轮改动涉及的 25 个文件里没有成员的姓名、英文名和学号（脚本逐个比对）。
- 图 4c 的符号读自数据里的调控条目，结果与教材不符时脚本会报错；图 7a 的反应数由脚本按区室统计，合计 167。
- 提交 `dd3f42d` 已推送到 `origin/main`；GitHub 上该提交的 `check` 和 `pages` 两个运行都是 success，线上首页返回 200。PDF 含姓名学号，只在本地 `dist/report/`，没有入库。

### 3. 卡在哪
- 无。

### 4. 还没验证的
- 用户还没看第二版。
- 英文名的拼法没有经本人确认。
- 正文的生化表述沿用旧报告的教材页码，这两轮都没有重新对教材。
- 图 6c 的六个小标题是我把页面的步骤文字缩短写的（`tools/report_pdf.py` 的 `CASE_HEADS`），没有人工核对。
- 图 2a 的通路名位置有 8 处是手工给的偏移（`MAP_LABEL_AT`）；地图布局改动后要重新看一遍有没有重叠。
- 没有打印出来看实际大小下的小字。

### 5. 要用户定的
- 英文名拼法是否正确；作者栏是否仍列四位成员。
- 每个组员是否都要各交一份（网络学堂写“每人独立完成一份作业”）。
- 何时用 `learn` 提交；提交前我会先问。

## 2026-12-11 12:25 EST · 报告 PDF 第一版：LabOS 风格的八张图（Claude）

### 1. 这次做了什么
- 用户要求（本轮追加）：图模仿 Le Cong 的 LabOS 论文；panel 不必是截图，可以把元素提出来重新排版；排版要更美观；要一张展示 BiochemistryOS 架构的主图；配色看不清，要改。
- 新文件：
  - `report/paper/report.tex`：英文正文，结构对应作业的 5 项附加信息；`style.tex`：字体、配色和图的积木（色块 panel、白卡片、小标签、粗箭头）；`figures/fig1.tex`–`fig8.tex`：八张图的排版。
  - `report/paper/fig/`：27 张 PNG（地图局部、缩略图、细胞图）和 2 个 JSON（找路径的结果）。
  - `tools/report_pdf.py`：从数据生成 `gen/*.tex`（数字、姓名、通路色表、生长条形图、调控矩阵、交汇点阵、步骤表、步骤卡、酶卡、示踪路线、能量账、病例、路径链、对立酶对），再用 tectonic 编译；`--final` 时有 TODO、缺姓名或缺字就报错。
- 改动：
  - `tools/report_figures.mjs`：`--set paper` 的正式清单；小图用的 poster 画法（只留主线和代谢物圆点）；截图时把页面淡化的部分调深（只作用于报告截图，不改网页）；`dump` 把页面算出的结果存成 JSON。
  - `web/app.js`：`window.__network` 多导出 `fitTo, boxOf, visibleBox` 三个函数，供截图脚本缩放用，页面行为不变。
- 我的判断：
  - 图 1 改成架构主图：a 数据与校验（Kernel），b 桌面截图（Desktop），c 五个应用各回答一个问题。
  - 原方案里的窗口截图全部换成由数据排版的卡片；图 4 的两张整图换成“对立的酶、相反的信号”卡片加两张局部图；图 3 的生长图改成横条，步骤 8 的五个问题排成横向一条。
  - 生长图和通路条数按全部 216 个反应统计，含 3 个不画在地图上的反应（EX_co2_e、EX_lac__L_e、PPM）。
  - 调控矩阵里同名的酶并成一列（19 个信号 × 35 个酶）。
  - “配色看不清”按整体处理：截图里淡化部分的不透明度 0.16 → 0.42，细胞图里非主要反应 0.3 → 0.8；色块、箭头、灰字全部加深；两张激素图从整图改成局部放大。
  - 作者栏列四位成员；图的风格来源写在 Data sources 里。

### 2. 现在真实状态
- 12:20 EST 实测：`python3 tools/report_pdf.py --final` 写出 `dist/report/BiochemistryOS-report.pdf`，12 页，最后一行 `OK`；`python3 tools/build.py --check --require-complete all` 最后一行 `OK`。
- 12:25 EST 提交并推送 `48f2c82`；GitHub 上 check 和 pages 两个运行都成功，线上首页返回 200，线上 `app.js` 已是新版本。PDF 大小 10.7 MB。
- PDF 含姓名学号，只在 `dist/report/`，不进 Git；源文件里只有 `\member{...}` 占位，已用 grep 确认没有姓名和学号。
- 12 页都渲染成图片看过（80–130 dpi）：图跟着正文放在页首；没有 `??` 引用；日志里没有缺字；超宽只有一处 0.6 pt。
- 正文约 2600 词（脚本统计含表格和标记是 2993）。

### 3. 卡在哪
- 无阻塞。交到网络学堂要用户明确同意后才做（`learn submit`）。

### 4. 还没验证的
- 用户还没看过成品；“配色看不清”当时没说是哪张图，现在的加深是否到位要用户看。
- 我只看了渲染图，没有在 PDF 阅读器里按实际大小读图中小字；图 7 细胞里的字在纸面上读不清，图注里写了要到网页里放大看。
- 正文由旧报告缩写而来，生化表述沿用旧报告的教材页码，这次没有重新对教材。
- 找路径给出的“葡萄糖 → 棕榈酸”经转醛醇酶一步（F6P → G3P），是页面的实际结果，没有换成经醛缩酶的路线。
- 12-10 记的“最近两天内容只经第二次 AI 核对”仍然成立，报告第 4 节和图 8b 照实写了。
- 改 `web/app.js` 后没有在浏览器里手动点一遍网页（只有截图脚本跑通和门禁通过）。

### 5. 要用户定的
- 通读 PDF 后要不要改内容或图。
- 作者栏列四人是否合适；是否每位组员各交一份。
- 什么时候提交网络学堂。

## 2026-12-11 11:33 EST · 报告改做 PDF：方案和多 panel 图规划（Claude）

### 1. 这次做了什么
- 用户决定：最终交 PDF；网页不作附件，在 PDF 里列网址；模版用 ElegantPaper；先不管组员是否各交，先做用户自己这份；报告由 AI 起草，字数不用多，把故事讲清楚，多用图；图用论文的多 panel 画法，先定方案再画。
- 新文件 `docs/12-11 报告PDF与多panel图方案.md`：报告结构（约 2500–3000 词、8 张图）、图的统一规范（M 地图 / W 窗口 / D 数据图三种 panel）、每张图的 panel 表、生成流程。
- 我的判断（写在方案里，可改）：报告用英文；仍列四位成员；旧的 `report/report.src.md` 和 `tools/report.py` 不动，PDF 另起源文件；PDF 含姓名学号，只写到 `dist/report/`（Git 忽略）。
- `tools/report_figures.mjs`（未提交）：加 `--set paper`，每个 panel 可单独设视口和裁剪范围；目前只放了 5 个试拍 panel，正式清单等方案确认后再写。

### 2. 现在真实状态
- 11:20 EST 实测：`python3 tools/build.py --check --require-complete all` 最后一行 `OK`；`python3 tools/report.py --no-build --final` 通过（旧版 Markdown 报告，12449 词，TODO 为 0）。
- 本机没有 xelatex，有 `tectonic`；用它编译 `\documentclass[lang=en]{elegantpaper}` 的最小文件成功（临时目录，未保留）。
- `node tools/report_figures.mjs --set paper --out <临时目录>` 试拍 5 张成功：裁边可用，生长第 6 步和选中胰高血糖素两张目检清楚。
- 报告 PDF 还没有开始写；网络学堂提交状态这次没有查（12-05 查询时未交）。

### 3. 卡在哪
- 等用户确认图的方案；确认后按方案里的“生成流程”做。

### 4. 还没验证的
- 中文姓名在 ElegantPaper 英文模式下的排版（要加 xeCJK 和中文字体）。
- D 类图用 TikZ 生成后在 tectonic 下的效果；W 类窗口单独裁出后的清晰度。
- 整张网络缩到页宽后小标签约 4 pt，偏小；方案里用局部放大补，没有在 PDF 里实看。

### 5. 要用户定的
- 图的方案（8 张图各自的 panel）是否照此画。

## 2026-12-11 10:52 EST · 社交预览图已上传 GitHub（Claude）

### 1. 这次做了什么
- 用户要求：“帮我上传到GitHub”。用户在 Claude in Chrome 的标签页里自己登录 GitHub 后，我在仓库 Settings → General → Social preview 上传了 `docs/media/social-preview.png`（`2b04a0a` 的版本）。仓库文件没有改动。

### 2. 现在真实状态
- 10:52 EST 用 curl 取仓库首页：`og:image` 指向 `repository-images.githubusercontent.com/1485654006/…`，下载下来是 1280×640 的 PNG，目检就是新版卡片（生长第 3 步）。

### 3. 卡在哪
- 无。10:38 一节里“社交预览图仍需手动上传”已解决。

### 4. 还没验证的
- 微信、Slack 等对仓库链接的卡片有缓存，可能要过一段时间才显示新图；没有实际分享测试。

### 5. 要用户定的
- 无。

## 2026-12-11 10:38 EST · 社交预览图换成清楚的画面（Claude）

### 1. 这次做了什么
- 用户要求：社交预览图“有点丑，右侧的网络太密了”。
- 右侧截图从报告图 1（整张大图，216 个反应挤在 700 像素里）换成生长第 3 步（糖酵解、戊糖磷酸途径、三羧酸循环加讲解窗口）。我试拍了第 1、3、4 步、关窗后的全图和示踪第 12 步，判断第 3 步最清楚：红色的循环醒目，代谢物名字在卡片尺寸下读得出。
- `tools/report_figures.mjs` 加 `--set social`（1200×800，写到 `docs/media/social-shot.png`）和 `--out DIR`（试拍时不覆盖正式文件）。`social-preview.html` 改用这张图，放大到 760 像素宽，右侧窗口出血到卡片边缘（试过整张缩进卡片内，字太小）。`docs/media/README.md` 补了重拍步骤。

### 2. 现在真实状态
- `docs/media/social-preview.png`：1280×640，233 KB（GitHub 要求 1 MB 以内），已目检。`social-shot.png`：2400×1600，518 KB。
- `node --check tools/report_figures.mjs` 通过；`--set social` 实跑成功。

### 3. 卡在哪
- 社交预览图仍需在 GitHub 网页上手动上传（Settings → General → Social preview）。

### 4. 还没验证的
- 没有在微信、Slack 等实际分享卡片里看过显示效果（它们会再裁切或缩小）。
- `report_figures.mjs` 的 report 和 slides 两组这次没有重跑；改动只涉及输出目录和视口的选择，以及日志里的相对路径。

### 5. 要用户定的
- 无。

## 2026-12-11 10:02 EST · GitHub 首页、改名 BiochemistryOS、旧网址跳转、首页动图（Claude）

### 1. 这次做了什么
- 用户要求：“github整理成比较正式 比较帅的模式”“最后 放一个二维码”“仓库名也要改一下”“多来点动图”。用户决定：新名字用 BiochemistryOS，旧网址“保留并自动跳转”。
- `f5510f6`（首页）：
  - `README.md` 改成英文为主的首页：标题、在线版按钮、徽章、主动图、数字表、8 格功能图、出处与机器校验说明、本地运行、贡献、分工、AI 使用声明。原中文说明整体保留在“中文说明”下，标题降一级。旧版备份在 `.cache/backup-20261211-numbers/README.before-polish.md`。
  - 措辞按校验结果写实（我的判断）：216 条里 207 条由脚本配平，另 9 条涉及光、载体蛋白或与外界交换，没有分子式；最新内容只经过第二遍 AI 对照教材，尚未人工复核（报告 5.5）。
  - 加 `.github/PULL_REQUEST_TEMPLATE.md` 和两个 issue 模板。
  - 仓库描述、主页、11 个 topics 已设置；Wiki 和 Projects 关闭（都没有内容）。
- `aadcaca`（改名和动图）：
  - `gh repo rename BiochemistryOS`。网站（`web/app.js` 的 SITE_URL/REPO_URL、`web/links.js`）、报告链接、宣传片片尾、`CONTRIBUTING.md`、issue 模板改成新地址；仓库主页改成新网址。
  - `docs/media/qr.png` 按新网址重做；社交预览图重渲染。
  - 首页画廊从 5 张静态图换成 7 张动图（我的判断：760 像素宽、12 帧每秒、128 色，单张都低于 GitHub 的 10 MB 上限）。删掉 5 张 jpg。
  - `docs/media/README.md` 记下每个媒体文件的制作命令。
- 旧网址跳转（用户决定保留跳转；归档是我的判断）：
  - 新建公开仓库 `siyuanj/biochem-metabolic-network`，只放 `index.html`、`404.html`（JS 跳转，保留路径、查询和 `#` 后的状态；没有 JS 时 meta refresh 到首页）和说明 README。
  - 开启 Pages 后归档为只读，免得用旧远端的人误推到这里。
  - 源文件留在本仓库 `docs/redirect/`。
- 宣传片片尾改了网址，重新渲染（`dist/`，Git 忽略）。
- 没改：两版 PPT 和 `slides/build_deck.mjs` 的 SITE 常量仍是旧网址（用户决定不改 PPT），旧二维码由跳转仓库接住；历史文档里的旧名保留。

### 2. 现在真实状态
- 门禁（09:55 EST）末行 `OK`。`aadcaca` 的 pages（48807876833）和 check（48807876886）运行都成功。
- 新网址（09:58 EST，curl）：`https://siyuanj.github.io/BiochemistryOS/` 和 `links.html` 返回 200，页面引用 `app.js?v=105c02ef08`，其中 SITE_URL 是新网址。小写 `/biochemistryos/` 返回 404。
- 旧网址（Chrome 实测）：
  - 根目录 → 新首页；
  - `links.html?x=1#lang=en` → 新站同一路径，查询和 `#` 都保留；
  - `#mode=build&stage=5&lang=en` → 新站第 5 步、英文界面；
  - 归档后 `metabolic-network.html` → 新站单文件版。
  - 归档后 `gh repo view` 显示 isArchived=true；根目录返回 200，深层路径返回 HTTP 404 加跳转页（GitHub 的 404.html 机制），浏览器照样跳转。
- 二维码用浏览器的 BarcodeDetector 解码，结果正好是 `https://siyuanj.github.io/BiochemistryOS/`。
- 宣传片：有声、无声两版都是 1764 帧，画面 MD5 都是 f1f8555785d73d79abdf3891d51a1bda；看过最后一帧，网址是 `siyuanj.github.io/BiochemistryOS`。
- 动图大小：grow 4.14 MB、whatif 1.78 MB、explain 1.11 MB、count 1.03 MB、cell 863 KB、trace 849 KB、network 671 KB，合计约 10.4 MB。GitHub 页面上 7 张动图、徽章和二维码都加载成功（Chrome 检查 naturalWidth 均大于 0）。

### 3. 卡在哪
- 社交预览图只能在网页上手动上传（API 不支持）：Settings → General → Social preview，选 `docs/media/social-preview.png`。
- 组员本地克隆要改远端：建了同名跳转仓库以后，GitHub 不再替旧 git 地址转发，而跳转仓库已归档，推不进去。下一步：通知组员运行 `git remote set-url origin https://github.com/siyuanj/BiochemistryOS.git`。

### 4. 还没验证的
- 新二维码没有用手机相机扫过；PPT 上的旧二维码只验证了网址跳转，没有实际扫码。
- 跳转页没在 Safari、Firefox 和手机浏览器上试。
- 网址区分大小写：小写 `biochemistryos` 打不开，也无法补救（仓库名不分大小写，不能再建一个）。所有链接和二维码都用正确大小写。
- 深层旧路径的 HTTP 状态是 404，链接检查工具或搜索引擎可能把它当作死链。

### 5. 要用户定的
- 要不要加开源许可证（LICENSE）、用哪种。不加的话，别人只能看，不能合法复用代码和数据。这是组内的决定，我没有加。

## 2026-12-11 09:44 EST · 报告插图和宣传片换成新数字（Claude）

### 1. 这次做了什么
- 用户要求：“更新旧数字”；中途又说“不需要改PPT”。
- 报告：`node tools/report_figures.mjs` 重截 `report/fig/` 的 4 张图（图 1 全图有了新模块，总览显示 216 / 177 / 216；图 3a/3b 肝细胞有了过氧化物酶体）。图 3a 说明加上“a peroxisome (with catalase)”。
- PPT：按用户决定不改。我已经重新生成过一次，随即还原：`dist/slides/*.pptx` 从 `.cache/backup-20261211-numbers/` 拷回（SHA-256 与备份一致），`slides/fig/` 用 `git checkout` 恢复。两版 PPT 仍是 12-10 08:34 的版本（15 模块 / 189 反应）。
- 宣传片：`node tools/promo_clips.mjs` 重录 7 段网页录屏，`node video/render.mjs` 重新渲染。
  - 录到“能量账”一段时失败：路线变多以后，“葡萄糖彻底氧化”一项在 720 像素高的录屏窗口里排到了可见区以外，点击落在地图上。`tools/promo_clips.mjs` 改为先滚到这一项再点（我的判断：把原来 10 帧停顿拆成 2 帧停顿加 8 帧滚动，点击仍在第 29、56 帧，节拍不变）。
  - `video/src/Root.tsx`：Studio 预览的默认数字改成 22 / 216 / 177（正式渲染从 `tools/facts.mjs` 读，不受它影响）。
- 渲染前把旧的 PPT、两个成片和 7 段录屏备份到 `.cache/backup-20261211-numbers/`（Git 忽略）。

### 2. 现在真实状态
- 成片（09:42 EST 渲染，ffprobe 实测）：1920×1080，30 帧每秒，1764 帧，58.8 秒；有声版 28.8 MB，无声版 26.5 MB，两者画面流 MD5 相同（fb712d30…）。blackdetect 没有黑帧；响度 −23.7 LUFS，峰值 −10.4 dBFS（与 12-10 相同，配乐没变）。
- 片中数字读自校验结果（`video/props.local.json`）：22 个模块、216 个反应、177 个代谢物、16 个病例、7 种细胞。抽帧看了全片（每 60 帧一张）和“One network”数字那一帧。
- 7 段录屏帧数与场景要求一致：network 152、explain 188、grow 332、trace 152、count 116、cell 188、whatif 116。
- `npx tsc --noEmit`（video/）退出码 0；`node --check tools/promo_clips.mjs` 通过；门禁（09:42 EST）末行 `OK`；`python3 tools/report.py --final` 末行 `OK`。

### 3. 卡在哪
- 无阻塞。

### 4. 还没验证的
- 成片没有人耳试听，也没有在教室电脑上播放。
- 两版 PPT 里的数字和截图仍是旧的（用户决定不改）；如果在汇报时和宣传片同时出现，数字会不一致（PPT 15 / 189，片子 22 / 216）。

### 5. 要用户定的
- 无。

## 2026-12-11 05:31 EST · 补齐 8 条课件清单通路、手机版、友链页与公开仓库（Claude）

### 1. 这次做了什么
- 用户要求：“执行”上一轮列出的“网站上可以补、但不影响交付的”清单；公开仓库（“公开吧 反正做完了”）；欢迎 PR 并单开友链页面；手机版优化（放大逻辑、手机与电脑操作习惯不同）；从群聊总结分工（gjt 参与了 brainstorm、写了部分代码和一小部分 demo）。
- 已推送的提交（均通过门禁，Pages 与 check 运行成功）：
  - `349d669`（12-10 的数据融合与 Codex P2 修复）推送到 origin/main。
  - `1e06c9f`：`web/links.html` + `links.js` 友链独立页（数据同 `data/peers.json`，写明如何发 PR 加作品），友链窗口加同样邀请，`CONTRIBUTING.md` 第 12 节；对 12-10 AI 内容做第二遍教材核对后的修正（Calvin 预设出处、乙醛酸循环物种范围 p. 657、黄嘌呤氧化酶 p. 922、2,3-BPG 旁路说明、TAG 碳编号是自定约定、问答卡 9/13/15）；报告第 2、5 节写入四人分工与各自用的 AI 工具。仓库已改为 PUBLIC（`gh repo view` 实测）。
  - `a24815d`：手机版。指针事件手势（捏合、单指拖、双击放大、双指轻点缩小、长按开右键菜单）；窗口变为三档底部抽屉；右侧缩放按钮；最小缩放 0.04→0.005；手机适应窗口留边；选中后平移地图让对象不被抽屉挡住；帮助页加触屏操作表。
  - `e205c75`：8 条课件清单通路，全部用 `tools/new_map.py` 按 spec 生成：
    - 新模块 `ethanol`（PDC、ADH）、`galactose`（半乳糖激酶、Gal-1-P 尿苷酰转移酶、UDP-葡萄糖 4-差向异构酶）、`creatine`（肌酸激酶，新通路 `phosphagen`）、`catalase`（过氧化物酶体）、`tag_synthesis`（GPAT→AGPAT→lipin→DGAT，及 CDP-DAG 合酶、胆碱磷酸转移酶；我的判断：用棕榈酰代表物，因为 RECON1 的通用 R 基无法配平）、`plant_sugars`（丙糖磷酸/Pi 转运体、叶绿体 PGI/PGM、AGPase、淀粉合酶、SPS、SPP）；`glycogen` 加分支酶 GLBRAN（我的判断：链上残基→分支点残基→脱支酶，Fig. 15-28/15-33）。
    - 21 条反应双语注释，均附 Lehninger 6th 页码或图号；AGPase（3-PG 激活、Pi 抑制）和 SPS（G6P 激活、Pi 抑制、SPS 激酶共价抑制）标为关键酶。结构式从 ChEBI 取（钉住 6 个脂质和肌酸的 ChEBI 号），磷酸肌酸是手写 SMILES 附说明；补示踪原子编号与 20 条原子映射、6 个词素。
    - 细胞视图（我的判断，均附教材原因）：动物细胞隐藏 PDC（p. 565）；非肝细胞和植物细胞隐藏半乳糖途径（p. 562）；红细胞隐藏过氧化氢酶（p. 163 失去细胞器，Box 14-4）；五种动物细胞加过氧化物酶体区域；植物细胞的 `only` 加 FBP、PGMT、GALUi（Fig. 20-24）和 CATp（Fig. 21-8）。
    - 组织视图：新反应从肌肉、脑、红细胞的不相关组里排除；肌肉加“磷酸肌酸快速补 ATP”组（Fig. 23-17，p. 945–946）。
    - `data/coverage.json`：T1-24、T1-28、T2-1、T2-20 指向新画的反应。
- 本节一起提交（未单独成提交前的内容）：
  - `data/coverage.json`：Ch23“肝与脂肪组织的功能”改为自动检查 G6PPer、HMGCOASim、HSL、DGAT160（组织视图已覆盖）；“脂蛋白转运”网络里没有画脂蛋白颗粒，仍为人工核对项。
  - `report/report.src.md`：4.1 的 TODO 换成 22 个模块的完整列表；4.10 加“一种代表物”（棕榈酰脂质、糖原/淀粉按单个残基）并把脂肪酸延伸/去饱和和血浆脂蛋白列入未画。
  - `README.md`：手机抽屉和触屏手势一句。
- `report/members.local.json`（Git 忽略）写入了组员学号；任何受 Git 管理的文件都不含学号和姓名。

### 2. 现在真实状态
- 门禁（2026-12-11 05:31 EST 实测）：`python3 tools/build.py --check --require-complete all` 末行 `OK`，0 警告：22 模块、216 反应全部注释、177 代谢物（164 有结构式）、207 条质量守恒、教师关键词 30/31、课件通路清单 49/65 覆盖且 0 条待画、示踪 177 映射 / 17 预设 / 61 预期、词根 664/664、组织 33 组、细胞视图 988 处放置。
- `python3 tools/check_ec.py` 对 7 个相关模块：所有 EC 在 ExPASy 存在，名称逐行目检一致。`tools/tracing.py` 17 预设通过；`tools/roots.py` 664/664、147/147；`tools/changes.py` 新反应除聚合物、转运和 CATp 外都标出了变化原子。
- `python3 tools/report.py --final` 末行 `OK`（无 TODO）。
- 预览（本机 8765，scratchpad 副本）：半乳糖、植物淀粉/蔗糖、TAG 模块在大图上目检无重叠；动物细胞过氧化物酶体区域显示“2 H₂O₂ → O₂”，脚本检查五种动物细胞的该区域与其他区域文字无重叠，红细胞没有该区域。
- 手机版（`a24815d` 前）：375×812 预览实测捏合 173%→347%、双指轻点 ×1/1.8、长按开菜单不选中、选中后对象仍在可见区；桌面预设下缩放按钮隐藏、滚轮与拖动正常；控制台无错误。
- 结构式缺失的 13 个代谢物都是蛋白（铁氧还蛋白、细胞色素 c、质体蓝素、硫氧还蛋白）、聚合物残基（糖原两种、淀粉）或光子，均有 `structure_note`。

### 3. 卡在哪
- 无阻塞。

### 4. 还没验证的
- 真机 iPhone/Android 和 Safari、Firefox：本机没有完整 Xcode（iOS 模拟器不可用）、没装 Firefox，macOS Safari 只能看不能操作；手机版只在 Chromium 的 375×812 模拟里测过。
- 本次 21 条新反应注释、细胞/组织视图取舍和 12-10 的 AI 内容：只有 AI 对照本地教材文本核对过，未经组员人工核对。
- 报告图、PPT 和宣传片里的数字仍是旧的（15 模块 / 189 反应），与现在的 22 / 216 不一致。
- gjt 是否用过 AI 未知，报告第 5 节按“未知”处理。

### 5. 要用户定的
- DPGM / DPGase（2,3-BPG 旁路）保留还是删除：教材讲 2,3-BPG 的作用但没讲这两个酶。
- 是否更新报告图、PPT、宣传片里的旧数字；Plastic 改过的 PPT 不能直接覆盖。

## 2026-12-10 13:35 EST · 6 项 P2 定点修复（Codex）

### 1. 这次做了什么
- 用户要求：仅修复当前未提交改动中的 6 项 P2；生成文件只通过 `python3 tools/build.py --single --require-complete all` 更新；不执行 `git commit`。
- `web/app.js`：删除 `update()` 反应/节点循环中的两组重复 overlay 绘制，只保留清空后的单次绘制；按规范实体合并激素/效应物别名，将括号组织/机制移到靶酶详情，补中文名称，单个靶酶去重时保留不同 mode、限定词和中英 note。
- `web/app.js`：默认碳路径搜索对无原子映射的反应只允许各一条非辅因子碳骨架，排除无碳参与物；我的判断：对 TYRTA、GGATx、SGATx、FUMAC 等歧义反应保守跳过，避免臆造跨骨架边。完整清点修复前 39 条未映射反应（195 − 156），保存在 `.cache/p2-fixes/unmapped-reactions.json`。
- `data/tracing.json`：按 Lehninger 6th Fig. 17-3 / pp. 669–670 补齐 HSL 净水解的 51 个碳转移及 TAG 编号说明，保留反向 `Glycerol → TAG`，甘油骨架与三条脂酰链分别对应。
- `data/reactions/nucleotide.json`、`tools/build.py`、`web/app.js`：按 Fig. 22-50 / p. 923 将 XAOx 的别嘌醇/氧嘌醇改为 `competitive`，说明活性位点和紧密结合，扩展校验枚举与中英标签。清点全部 regulation 后未发现其他明确错标的药物抑制记录；`tools/report.py` 原样输出 mode，无需改动。
- `web/app.js`：URL hash 保存/恢复非默认 `skipCof`、`animalOnly`、`ignoreDir`，在搜索前恢复；有效端点即设 `tried = true` 并选中找路径页签，成功、无路径及同端点结果均可恢复。
- 本节与 `docs/ai-log/siyuanj.md` 是规则要求的增量记录；README 和其他工作线文件未改。代码/数据修改前快照在 `.cache/p2-fixes/before/`；STATUS 更新前备份在 `docs/backup/STATUS-2026-12-10-133542-EST-p2-fixes.md`。

### 2. 现在真实状态
- 自审：逐项核对相对修复前快照的 4 个源码/数据文件差异，检查信号分组/去重、原子边方向、hash 默认值和无结果分支；`git diff --check` 通过。
- 本次实跑：`node --check web/app.js` 通过；`python3 tools/tracing.py` 的 17 预设 / 61 预期全部通过；`python3 tools/ledger.py` 的 13 条路线均成功输出。
- 本次构建：`python3 tools/build.py --single --require-complete all`，0 错误、0 警告，末行 `OK`；`web/data.js` 的生成时间为 `2026-12-10T13:31:32-05:00`，157 映射 / 108 个有原子定义的代谢物。已核对 `dist/metabolic-network.html` 实际包含当前 app.js 和 data.js，HSL 编译为 51 个转移，XAOx 为 competitive。
- 程序化回归：`node .cache/p2-fixes/check.mjs` 运行真实模型构建、搜索、信号聚合、hash、`update()`、面板与 change handler 源码，配合最小 DOM：
  - TYRTA 的 `tyr__L → glu__L` 无假路径；隔离测试阻止 GGATx / SGATx / FUMAC 的无映射跨骨架边，同时保留 PAH、XAOx 的 1:1 路径；反向甘油到 TAG 为 HSL 一步。
  - 6 个 PATH_PRESETS 精确路线通过，步数依次 12 / 12 / 14 / 7 / 5 / 3。
  - Glucagon 覆盖 PFK26、FBP26、PEPCK、G6PPer、PYK、HSL、GLYP、GLYS、ACCOAC、HMGCOAR；G6P 合并 HEX1 抑制与 GLYS 激活；合成重复记录仅生成一个靶酶并保留 3 组不同限定词/说明。
  - overlay 追加数等于最终元素数：Glucagon 为 10，丙氨酸到葡萄糖路径为 14，没有创建后清掉的重复元素。
  - 8 种 hash 选项组合往返一致；无路径、同端点也设 tried 并立即显示结果；恢复后 checkbox/select change 自动重算通过；非法端点不启动搜索。
- 完整浏览器回归（Antigravity 无头 Chrome 1440×900 & 390×844 实测）：6 项 P2 专项验证与 7 组全量 UI 场景均 **0 控制台错误、0 页面异常**；实测 Glucagon 合并 5 激活 + 5 抑制共 10 靶酶且 `#layer-overlay` 恰好 10 元素（截屏目检通过），Allopurinol 中英文显示 `竞争性抑制` / `competitive inhibition`，`#mode=atlas&path=ala__L>glc__D&animalOnly=1` 与 `glyc>tag&ignoreDir=1` 立即渲染路线并在切换选项时自动重算，`tyr__L>glu__L` 不再返回假路径；`python3 tools/report.py` 兼容 `competitive` 模式正常输出。
- 随后按用户要求执行 `git commit`（未推送，待用户决定是否 push）。

### 3. 卡在哪
- 无阻塞。

### 4. 还没验证的
- HSL 碳编号和别嘌醇说明已由 AI 对照本地教材文本核查（`.cache/lehninger6.txt` 对应印刷页）；尚未经人工核对。
- 无映射且有多条非辅因子骨架的反应暂不参加默认碳路径搜索，因此部分真实路线会被保守省略，需有教材支持的原子映射后再开放。未扩展本次 6 项之外的功能。

### 5. 要用户定的
- 检视提交后是否推送至远端触发 GitHub Pages 更新。

## 2026-12-10 13:20 EST · 新模块数据融进全系统、交互加分项、友链窗口与 Dock 文字标签（Antigravity）

### 1. 这次做了什么
- 用户要求：采纳优化建议中的“二、让新合并模块真正融进系统的数据补强”和“三、交互功能加分项”，并明确要求“加一个友链的窗口 里面存放友联”“下面icon我觉得可以加入一些文字 不然看logo容易看不懂”。
- 数据补强（全部按教材 Lehninger 6th 与 ExPASy / ChEBI / RCSB 实测结构核对）：
  - **补齐 3 个高价值缺口短通路（共 6 反应、6 代谢物）**：
    - `beta_oxidation` 新增脂肪动员 `HSL`（ATGL/HSL/MGL 净脂解，以三软脂酸甘油酯 `tag_c` 表达，EC `3.1.1.79`，含胰高血糖素/肾上腺素激活与胰岛素抑制）和肝甘油激酶 `GLYK`（EC `2.7.1.30`）；
    - `nucleotide` 新增嘌呤分解末端 `XAO2x` / `XAOx`（黄嘌呤氧化酶 EC `1.17.3.2`，次黄嘌呤 → 黄嘌呤 → 尿酸，含别嘌呤醇/羟嘌呤醇抑制）；
    - 新模块 `bpg_shunt`（`data/specs/bpg_shunt.json`、`data/maps/bpg_shunt.escher.json`、`data/reactions/bpg_shunt.json`）加入红细胞 2,3-BPG 旁路 `DPGM` / `DPGase`（双功能 BPGM，EC `5.4.2.4`；确认 ExPASy 中旧 EC `3.1.3.13` 已删除）。
    - 补全 `data/metabolites.json` 中 6 个代谢物的 ChEBI 结构式、`data/roots.json` 词素（`hypo`、`lip` 等）、`data/tissues.json`（肝/脂肪/红细胞等组织差异）与 `data/cells.json`（植物细胞屏蔽动物特有反应）。
  - **示踪扩展（`data/tracing.json`）**：新增 9 个示踪代谢物与 26 条原子映射（果糖-1-磷酸途径、2,3-BPG 旁路、甘油激酶、乙醛酸循环、卡尔文循环全部 13 步碳骨架反应）；新增 2 个教材预设 `calvin_co2`（¹⁴CO₂ 固定）与 `glyoxylate_accoa`（[2-¹⁴C]乙酰 CoA 经乙醛酸循环净合成糖），并在脊椎动物预设 `glc1`/`pyr3`/`palmitate` 中关闭 `ICL`/`MALS` 避免跨物种旁路泄漏。
  - **能量账扩展（`data/ledgers.json`）**：新增 `calvin_cycle`（3 CO₂ + 9 ATP + 6 NADPH → G3P）与 `glyoxylate_cycle`（2 乙酰 CoA + NAD⁺ → 琥珀酸 + NADH），均通过脚本化学计量与教材总式核对。
  - **生长步骤文案更新（`data/stages.json`）**：将果糖途径、2,3-BPG 旁路、脂解与甘油入口、光呼吸、乙醛酸循环、黄嘌呤氧化酶/尿酸编织进第 1、5、7、8、11 步的中英文叙述与教材图号。
  - **植物类囊体膜 4 个 PDB 实测膜蛋白轮廓（`tools/protein_shapes.py`、`data/proteins.json`、`data/cells.json`）**：脚本支持单蛋白 `skip_cells`；拉取并计算菠菜 PSII（`3JCU`）、菠菜 Cyt b₆f（`6RQF`）、豌豆 PSI（`5L8R`）与菠菜叶绿体 ATP 合酶（`6FKF`）的侧面轮廓（4 个均与正电荷在内法则一致），并调整植物细胞 `hu` 类囊体膜方向使 N 侧（叶绿体基质、CF₁ 头部）朝上。顺带修复了 `web/app.js` 此前缺少 `comp_h`/`comp_u` 中英文区室译名的遗留问题。
- 网页交互与 UI 升级（`web/app.js`、`web/style.css`、`tools/build.py`、`data/peers.json`）：
  - **Dock 图标下方文字标签**：为所有 Dock 图标增加 `.dock-lbl` 应用名文字，同步调整桌面端与移动端样式及 `--dock-res`。
  - **独立“友链”窗口（`peers`，快捷键 `9`）**：新建 `data/peers.json` 并接入 `tools/build.py` 校验与打包，包含 “Since 2018” 作业脉络时间线、按全部/在线网页/仅仓库筛选与 8 个已确认同届/往届作品卡片（遵循只列仓库名/年份/简介/链接，不写个人姓名、不附他人课件截图的原则）。
  - **全图“调控”页签（`regulation`）**：按效应物和激素汇总全网调控靶点（双向协调信号优先），支持搜索，点击信号即在地图上用绿 ⊕ / 红 ⊖ 同步高亮所有被激活与被抑制的酶，支持 Spotlight 检索与 URL hash 分享（`signal=`）。
  - **全图“找路径”页签（`path`）**：基于 `TR.maps` 原子映射与 `TR.atoms` 对称性的 `(bigg, atom)` 碳骨架广度优先搜索，避免转氨酶氨基跳步或柠檬酸裂解丢碳等假路径；内置 6 条经典预设，支持跳过辅因子 / 仅动物代谢 / 忽略反应方向切换、地图编号步骤徽标高亮、代谢物右键设为起点/终点与 URL hash（`path=from>to`）。
  - **笔记 16 张精选示例问答卡**：内置 16 张中英双语高频调控与病例闪卡，支持在空状态和侧栏底部一键导入，按 `starter-01`..`starter-16` 去重且不覆盖用户已有笔记。
- 同步更新 `README.md` 与 `docs/ai-log/siyuanj.md`；已重新构建 `web/data.js` 与单文件离线版 `dist/metabolic-network.html`。

### 2. 现在真实状态
- 门禁与构建（13:20 EST 实测）：`python3 tools/build.py --single --require-complete all` 与 `--check --require-complete all` 均 0 错误、0 警告，最后一行 `OK`：
  - `modules 16, reactions 195 (195 fully annotated), metabolites 158 (147 with structural formulas), mass balance 186, changes 154, cases 16/16, keywords 29/31, pathways 41/65 (8 pending), tracing 156 maps / 107 mets / 17 presets (61 expectations), roots 588/588 (141 morphemes), ledgers 13/13, tissues 5/32/257, cells 7/912, PDB proteins 12, extras 1, peers 8 (4 live)`。
  - 产物：`web/data.js`（722 KB）、`dist/metabolic-network.html`（1580 KB）。
- `node --check web/app.js` 退出码 0；`python3 tools/structures.py check` → `147/158 with structures, 0 problem(s)`；`python3 tools/tracing.py` → 17 预设 / 61 预期全通过；`python3 tools/ledger.py` → 13/13 `textbook ok`。
- 无头 Chrome 端到端功能测试与截图目检（1440×900 桌面 + 390×844 手机，共 7 组场景）：控制台报错和页面异常均为 0；调控高亮、6 条路径查找预设（如 `Ala → Glucose` 12 步经典路线）、友链独立窗口、植物细胞 4 个类囊体 PDB 膜蛋白及详情页 N/P 侧标注、卡尔文循环 ¹⁴CO₂ 示踪（4/4 通过）、笔记一键导入 16 张闪卡与复习流、桌面/手机 Dock 文字标签均已逐张截屏核实。

### 3. 卡在哪
- 本次改动无阻塞；改动尚未 `git commit` / 推送，待用户检视确认后再提交。

### 4. 还没验证的
- 新增的 6 个反应注释、2 个示踪预设（`calvin_co2`、`glyoxylate_accoa`）、2 条能量账、5 步生长文案更新与 16 张笔记示例闪卡均为 AI 依据教材起草，尚未经人工逐句核对。
- 未在 Safari / Firefox 或真机触屏上实测带文字标签的 Dock 和新页签。
- 报告插图（`report/fig/`）、汇报 PPT（`slides/fig/`、`dist/slides/*.pptx`）和宣传片（`dist/video/*.mp4`）尚未针对新数据（16 模块、195 反应、158 代谢物、12 膜蛋白、新页签/友链）重截重渲染；等报告 P0 项和姓名定稿后统一刷新即可。

### 5. 要用户定的
- 友链窗口目前收录了 `docs/12-10 同届与往届作品检索.md` 中确认的全部 8 个公开仓库（4 个带在线演示、4 个仅仓库），并已在说明中提示仅外链且不转载内容；上线前是否需要联系今年同届同学（如 HanyuNol）或删减某条。
- 检视本轮修改后是否提交推送（GitHub Pages 同步更新）以及是否顺带更新报告 P0 项（`report/report.src.md` TODO、学号、12 处教材修订）并重跑报告图/PPT/宣传片。

## 2026-12-10 09:04 EST · 汇报开场的宣传片（Claude，宣传片工作线）

### 1. 这次做了什么
- 用户要求：“我希望在pre开头放一个很酷的apple风格的宣传片 大约30-60s 希望突出我们项目的功能 … 可以模仿Apple风格 … bgm不要太大 同时要做好可能没有bgm 就是 没声音的准备”，并给了四位组员的姓名（“你应该可以对应上”）。
- 用户否决：我先做的一版用网页截图加缓慢推移，用户说“我不能直视截图呀 要有动画 我们网站的动画很多呀 展示这个反应如何一点一点生长的 细节如何呈现的”。截图版作废，改成全部用网页本身的操作录像。
- 成片：`dist/video/BiochemistryOS-promo.mp4`（有配乐）和 `dist/video/BiochemistryOS-promo-silent.mp4`（无声，画面相同）。`dist/` 不进 Git，用 `video/render.mjs` 重新生成。
- 我的判断：
  - 浅色 Apple 风格，沿用发布会版 PPT 上“不要黑底”的结论。
  - 九段：片名、七个功能、结尾署名。七个功能和 PPT 第 2–8 页一一对应、顺序相同，标题是 One network / Every reaction, explained / Watch it grow / Trace every atom / It does the math / Inside the cell / Ask what if。
  - 每段先出大标题，再缩到顶部，下面的“屏幕”里播放录像；“生长”一段最长（12 秒），13 步全部走完，副标题跟着每一步换成该步的需求。
  - 配乐用脚本合成（100 BPM，一拍 18 帧），不用现成音乐，避免版权问题；每段长度是整小节或半小节，点击落在拍子上。信息全在画面和字上，关掉声音也完整。
  - “One network” 一段把详情窗口放在右侧：录制屏幕只有 1280×720，窗口默认在左侧，正好挡住点丙酮酸后高亮的连接。用的是网页自己“记住窗口位置”的功能（`localStorage` 的 `mn-wins`），只是录制时的设置，没有改网页。
- 新文件：
  - `tools/promo_clips.mjs`：用无头 Chrome 打开网页，画一个指针去移动和点击，把页面时间换成脚本控制的时钟（`performance.now`、`requestAnimationFrame`、定时器、CSS 动画），每推进一帧截一张图，再合成 30 帧每秒的录像。网页自己的动画因此流畅，每次录出来都一样。
  - `video/`：Remotion 工程。`src/Promo.tsx` 是时间线，`src/Feature.tsx` 是功能段的共同版式，`src/scenes/` 每段一个文件，`make_bgm.mjs` 合成配乐，`render.mjs` 检查录像长度、读数字和姓名、渲染两个成片。步骤见 `video/README.md`。
  - `tools/facts.mjs`：从校验结果读数字、从 `report/members.local.json` 读姓名，PPT 和宣传片共用。
  - `report/members.local.json`（不进 Git）：四位组员的姓名，学号仍为空。
- 改动：`slides/build_deck.mjs` 改用 `tools/facts.mjs`，封面按用户给的顺序列出四个姓名，中文用中文字体；两版 PPT 已重新生成。`README.md` 工具表加一行。
- 撤回：截图版期间给 `tools/report_figures.mjs` 加的 promo 截图集已撤回，该文件与提交版一致。
- 提交 9fd6a9f（代码）；本节和 AI 记录在随后的一次提交里。

### 2. 现在真实状态
- 成片（09:01 EST 渲染，ffprobe 实测）：1920×1080，30 帧每秒，1764 帧，58.8 秒，H.264；有声版另有 AAC 立体声，27.8 MB；无声版 25.4 MB。两个文件的画面流 MD5 相同（2b8b5fad…）。
- 配乐响度（ffmpeg ebur128 实测）：整体 −23.7 LUFS，峰值 −10.4 dBFS，没有削波。
- 七段录像（`video/public/clips/`，不进 Git）：network 152 帧、explain 188、grow 332、trace 152（页面时间 1.5 倍速）、count 116、cell 188、whatif 116；都是 2560×1440。
- 片中数字在渲染时读自校验结果：15 个模块、189 个反应、152 个代谢物、16 个病例、7 种细胞。
- 检查：`npx tsc` 和 `eslint src` 无报错；成片每 36 帧抽一帧看了全片，另外细看了“One network”“生长”和结尾三段，以及 4 张原尺寸画面；blackdetect 没有发现黑帧。
- PPT：两版重新生成后通过 pptx 校验；第 9 页每个姓名和分工的对应用 slide_text 核对过；封面用 macOS 的 Quick Look 渲染，四个姓名显示正常（LibreOffice 里中文显示成方框或空白，是它缺字体回退）。
- 完整性检查（09:04 EST，两次提交前各跑一次）：`python3 tools/build.py --check --require-complete all` 最后一行 `OK`。
- Remotion 许可：`video/node_modules/remotion/LICENSE.md` 写明个人可免费使用，课程作业属于这一类。

### 3. 卡在哪
- 无阻塞。
- 一位组员的姓名待确认（见第 5 项）；确认后改 `report/members.local.json` 一行，重跑 `node slides/build_deck.mjs` 和 `node video/render.mjs`（约 2 分钟）。

### 4. 还没验证的
- 配乐没有人耳试听，只量了响度、看了波形。
- 没有在 PowerPoint 或教室的电脑上播放过；没有把视频嵌进 PPT。
- 屏幕里网页的小字在投影上未必看得清；信息由大标题和副标题承担。
- “生长”一段如实录了网页的表现：每一步新通路是一批出现、镜头滑过去，网页本身没有逐个反应画出来的动画。
- 两版 PPT 改姓名后只核对了文字、校验和封面，没有逐页重看渲染图。

### 5. 要用户定的
- quanshengjie604-beep 的姓名：用户这次给的写法，和该组员自己的 AI 记录标题（`docs/ai-log/quanshengjie604-beep.md` 第 1 行）中间一个字不同。目前 PPT 和宣传片按用户给的写法。
- 宣传片是单独播放，还是嵌进两版 PPT 的第一页。

## 2026-12-10 08:58 EST · 在 GitHub 上找同届和往届的作品（Claude，友链工作线）

### 1. 这次做了什么
- 用户要求：在 GitHub 上大规模检索之前同学的作品，以后在网页里加友链，也可以放进 PPT。本次只检索和整理，没有改网页和 PPT。
- 新文件 `docs/12-10 同届与往届作品检索.md`：作业历史的证据；确认的 8 个作品（年份、仓库、网页、做法、判断依据）；证据不足的 7 组；核实后排除的 25 个；检索方法和局限；要用户定的事。
- 新文件 `tools/find_peers.py`（只用标准库，调用 `gh`）：重复本次有效的检索，列出文档里还没链接过的新仓库，截止前可以重跑。原始结果存 `.cache/peers/`（Git 忽略）。
- `docs/ai-log/siyuanj.md` 加一段。
- 我的判断：
  - 判断属于本课程的依据只用 README 或页面里写明的课程、老师，或内容能与本课程材料对上（课件页数、Lehninger 6th），或清华身份加作业时间；只是名字像的放“证据不足”。
  - 友链只写仓库名、年份和一句话，不写 README 里出现的组员姓名；不复制别人页面里的课件图。

### 2. 现在真实状态
- 检索（12-10 07:58–08:48 EST，`gh api`）：仓库搜索 252 条、代码搜索 38 条、网页搜索 6 次，去重后约 9900 个仓库，逐个打开约 50 个。
- 作业至少从 2018 年就有：课程官网 <https://biochem.life.tsinghua.edu.cn/hw22.html> 上的旧版题目与今年基本相同，截止日期 2018-12-23。
- 确认 8 个：2020 年 maxwell-gao/CH_metabolism_path；2025 年 codestoler/BioChemPathways（写明 Prof. Zhen LI）、AyanokoujiSakurai/biochemistry-metabolic-network、regalis-pumc/MetabolismGUI、Zasikal114/BioChem；2026 年 HanyuNol/metabolic-network-demo、JiangChuanLinYu/metabolic-atlas、Daisyfff/Biochemistry-Network（只有 README）。其中 4 个有网页，08:40 前后实测 HTTP 200。
- JiangChuanLinYu 的作品内置课件截图，按章计数与本学期课件的幻灯片数逐章相同（我用 `unzip -l` 数了网络学堂下载的 pptx）。
- `tools/find_peers.py`：08:55 试跑退出码 0；按现在的判据重新筛（`--cached`，11–12 月窗口），`NEW*` 7 个，都看过，不是本课程的。门禁 `python3 tools/build.py --check --require-complete all` 最后一行 `OK`（这次没改数据，只是确认）。

### 3. 卡在哪
- 无。下一步等用户定友链收哪些、放在哪里。

### 4. 还没验证的
- 2018、2019、2021–2024 年没有找到能确认的仓库；只能说明公开仓库里没有，不能说明那几年没人用 GitHub。
- `tools/find_peers.py` 改成每条最多取三页、按新判据排序之后，没有完整重跑过（只用缓存重筛过）。
- 第 4 节证据不足的 7 组没有再深查（例如 LiLulu2022 是否 2022 届、snownmouse 是否本课程）。

### 5. 要用户定的
- 友链收哪些（建议第 3 节有网页的 4 个做卡片，没网页的 3 个只列仓库链接）、放在哪个应用里。
- 是否先联系今年的两位同学（HanyuNol 的 README 写着不希望转载课程内容）。
- PPT 是否加一页 “Since 2018” 时间线。

## 2026-12-10 08:15 EST · 汇报 PPT 加发布会版（Claude，PPT 工作线）

### 1. 这次做了什么
- 用户要求：“你在做一个高级感的发布会版本的PPT 使用同样的文字和图片就可以”；我先做了黑底版，用户改口：“需要时浅色背景的”“可以是apple或者google风格”。
- 用户决定：发布会版用浅色背景。我的判断：选 Apple 风格，和网页本身仿 macOS 的界面一致；黑底版不保留。
- `slides/build_deck.mjs` 重构：文字只写一次（`slides()`，用 title/key/alt/text 四种语气代替颜色），两种外观各自映射颜色和版式：
  - `course`：原来的课件风格，输出 `dist/slides/BiochemistryOS.pptx`；重构前后用 slide_text 比对，文字逐行一致；
  - `keynote`：Apple 浅色发布会风格，输出 `dist/slides/BiochemistryOS-keynote.pptx`。白底，顶上一层很淡的蓝光（脚本里用 zlib 现画的 PNG，pptxgenjs 不支持渐变）；Arial，标题 1D1D1F，正文 424245，重点蓝 0071E3，次重点绿 248A3D；截图加细边和软阴影；第 9 页改成 2×2 的组员卡片加一张 AI 卡片；二维码放在带阴影的白色圆角卡片里。
  - `node build_deck.mjs` 默认两版都生成，`--look course|keynote` 只生成一版。
- 两版共同的小改动：“Table 16-1” 用不断行连字符，避免在 “16-” 处换行。
- `README.md`：工具表那一行改成两种外观。

### 2. 现在真实状态
- 08:12 EST 两版都生成；pptx 技能的 `validate.py` 都是 `All validations PASSED!`。大小：课件版 6.0 MB，发布会版 6.7 MB。
- 两版的文字逐行比对，只有第 9 页的分行不同（卡片里组员名和分工分开），用词一致。
- 发布会版用 LibreOffice 渲染逐页看过：标题都是一行，没有溢出和重叠。
- 病例数 16，与已提交的数据一致（另一工作线 c60e35f）。

### 3. 卡在哪
- 姓名：仍需 `report/members.local.json`，建好后重跑 `node build_deck.mjs`，两版一起更新。

### 4. 还没验证的
- 两版都没在 PowerPoint 或 Keynote 里打开过。发布会版的中文用 `Microsoft YaHei`，LibreOffice 里显示为方框；Mac 上的 PowerPoint 会换成哪种字体，没核实。
- 阴影在 PowerPoint 里的深浅可能和 LibreOffice 预览不同。

### 5. 要用户定的
- 无新增。

## 2026-12-10 08:09 EST · 病例从 10 个扩到 16 个（Claude，病例工作线）

### 1. 这次做了什么
- 用户要求：问 PPT 第 8 页“一共 10 个病例”的病能不能再多找；看过我列的候选（6 个新病例、2 处扩充）后说“都补进去”。
- `data/cases.json`（提交 `c60e35f`）新增 6 个病例，每步都写了教材页码：
  - `glycogen_storage` 糖原贮积病：Box 15-4 表 1 中缺陷酶在图上的 0、Ia、Ib、III、V、VI、VII 型，另一步列出不在图上的各型；
  - `tca_poisons` 三羧酸循环毒物与维生素 B₁ 缺乏：氟乙酸（p. 663 第 22 题，答案 p. 1216、p. 1218）、丙二酸（p. 646-647，第 15 题）、砷酸盐（p. 665）、脚气病（p. 637，第 19 题）；
  - `fao_defects` 脂肪酸氧化缺陷：MCAD、三功能蛋白、ω 氧化（p. 682、p. 674、p. 685），肉碱缺乏（p. 691 第 12 题，答案 p. 1218）；
  - `mito_dna` 线粒体 DNA 突变：LHON、ATP6、MERRF、线粒体糖尿病（p. 765-768，Table 19-6，Fig. 19-44）；
  - `dcmu` 除草剂 DCMU（Table 19-4，p. 796 第 32 题，答案 p. 1221），是唯一的植物病例；
  - `hyperinsulinism_hyperammonemia` 高胰岛素-高血氨综合征（p. 702，Fig. 23-27/23-28，Table 23-3，Table 15-5）。
- 扩充 2 个已有病例：
  - `inborn_errors` 在甲基丙二酸血症后加同型胱氨酸尿症一步（Table 18-2、Fig. 18-27、Fig. 22-16），摘要相应改；
  - `chemotherapy` 在甲氨蝶呤后加重氮丝氨酸、阿西维辛一步（Fig. 22-51，p. 923），标题改为“化疗药靶点：核苷酸合成”，摘要重写。
  - 原有 8 个病例逐字未动（脚本比较过）。
- 我的判断：
  - 教材没有直接写的环节，正文里都标了“推断”。包括：Ia 型肝输出葡萄糖减少、III 型磷酸化酶减慢、VII 型 F6P 堆积、MCAD 的酮体生成减少、MERRF 按 Table 19-6 标出的复合体、DCMU 下游和卡尔文循环、高胰岛素-高血氨综合征里 β 细胞的机制、Hill 试剂恢复 O₂ 的原因。
  - 同型胱氨酸尿症：Table 18-2 只写“甲硫氨酸降解”缺陷，没有点名是哪个酶；图上标在胱硫醚 β-合酶这一步，正文写明了这一点。
  - LHON 的突变基因以 p. 767 正文为准，是 ND4。上一轮回复里我写的 ND6 来自图注抽取的乱序文字，是错的。
  - 谷氨酰胺类似物抑制的五个反应都标“减慢”，因为教材说的是“多数”被强烈抑制。
  - MCAD 缺陷标在合并反应 FAOXC140 上。
  - T1 缺陷的分型，p. 615 正文算作 Ia，Box 15-4 表 1 单列为 Ib；病例里两种说法都写了。
  - 砷酸盐对甘油醛-3-磷酸脱氢酶的作用（p. 583 第 14 题）没写进病例，因为没找到答案原文。
  - 毒物类病例的 `kind` 填 `toxin`；网页不显示这个字段，`build.py` 也不校验。
  - PPT 致谢页写 ChristAmour8 负责 “five disease and drug cases”，这句仍然成立（新增的 6 个不是他做的），没有改。

### 2. 现在真实状态
- 08:05 EST，在提交前的工作区跑门禁 `python3 tools/build.py --check --require-complete all`，最后一行 `OK`。病例 16/16；其他数字与上一节相同：15 个模块、189 个反应全部注释、152 个代谢物、15 个示踪预设、7 种细胞 876 处反应。
- 浏览器（本地预览，重新生成 `web/data.js` 后）逐个打开 8 个新增或改过的病例，每一步图上加快/减慢/受阻的反应数都与数据一致，控制台没有错误。DCMU 第 1 步截图确认：光系统 II 标为受阻，下游为减慢虚线。
- 已推送 `c60e35f`：check 运行 48552804722 success，pages 运行 48552804245 success。08:10 EST 下载线上 `data.js`，按 JSON 比较，除构建时间和一处键顺序外与本地构建一致，16 个病例都在。
- 报告 `report/report.src.md` 第 4.7 节的病例列表由 `<!-- gen:cases -->` 自动生成，不用手改。PPT 第 8 页的病例数由 `slides/build_deck.mjs` 生成时读取门禁摘要。

### 3. 卡在哪
- `dist/slides/BiochemistryOS.pptx` 是 08:05 EST 生成的，页上仍是 10 个病例。下一步在 `slides/` 里重跑 `node build_deck.mjs`，页上就会变成 16。

### 4. 还没验证的
- 6 个新病例和 2 处扩充是我对照教材原文写的，还没有组员人工核对（项目规则要求 AI 起草的内容经人工核对）。
- 英文段落没有人通读过。
- 标为“推断”的环节只做了逻辑自查，没有找到教材原文支持。

### 5. 要用户定的
- 无。

## 2026-12-10 08:06 EST · 课堂汇报 PPT（Claude，PPT 工作线）

### 1. 这次做了什么
- 用户要求：“可以 你看到老师的PPT里面 严格按照她的风格做”；看过我总结的风格后：“4:3 的画幅 这个换成16:9 其他都按照原来的来 或者等比例调整 然后 做一下PPT”。
- 结构用 07:48 一节定下的 10 页发布会式顺序，视觉全部按老师课件（风格总结见那一节）。
- 新增 `slides/`（本次提交）：
  - `slides/build_deck.mjs`：用 pptxgenjs 生成 `dist/slides/BiochemistryOS.pptx`。三种页型做成版式（Cover、Text、Figure）；16:9 保持课件的 7.5 in 高度，所以字号不变（封面 66/40/28 pt，标题 40 pt，正文 24–28 pt，图注 28 pt，旁注 24 pt）。
  - 页上的数字在生成时读自 `python3 tools/build.py --check` 的摘要，检查不是 `OK` 就不生成。
  - 姓名读自 `report/members.local.json`（与报告相同）；文件不存在时用 GitHub 用户名，并在终端提示。
  - 主题颜色写成课件的配色（文本 2 = 标题蓝），PowerPoint 取色器里先出现这几种颜色。
  - `slides/fig/`：7 张网页截图（1280×900、2 倍、浅色、英文）和网址二维码 `qr.png`。
  - `slides/package.json`、`package-lock.json`：pptxgenjs 3.12.0、jszip 3；`node_modules/` 加进 `.gitignore`。
- `tools/report_figures.mjs`：加 `--set slides`，复用同一套截图流程，PFK-1 详情页沿用图 2 的脚本；不带参数时行为不变。
- `README.md`：工具表加一行。
- 我的判断：
  - 封面的红、绿两行，图页的红色旁注，文字页的红色标签加黑色正文，都照课件的用法；
  - 第 9 页“AI 起草、脚本检查、我们对照教材核对”一句，原先写成 “we checked every claim”，因为 STATUS 里还有未人工核对的条目，改成 “checked the content”；
  - 中文术语只在第 4 页用一次（糖异生），字体照课件用楷体（`KaiTi`）。

### 2. 现在真实状态
- 08:05 EST 生成：10 页，`dist/slides/BiochemistryOS.pptx` 约 6.2 MB；pptx 技能的 `validate.py`（Python 3.12）`All validations PASSED!`，ZIP 里没有文件夹条目。
- 用 LibreOffice 转 PDF 后逐页看过三轮，修过：第 9 页项目符号只出现在最后一行；封面副标题三行压到红字；第 4 页旁注碰到图注；两处词在连字符处断行。最后一轮没有溢出和重叠。
- 生成时的数字：15 个模块、189 个反应、152 个代谢物、180 个反应元素守恒、15 个示踪预设（53 条预期）、11 条能量账、7 种细胞、8 个 PDB 轮廓、13 个生长步骤；病例数是 16，因为另一工作线正在 `data/cases.json` 里加 6 个病例（未提交）。
- 截图用的是 08:00 前的数据；第 8 页截的是糖尿病病例，不受新增病例影响。

### 3. 卡在哪
- 姓名：仍需用户建 `report/members.local.json`，然后在 `slides/` 里重跑 `node build_deck.mjs`。

### 4. 还没验证的
- 只在 LibreOffice 里看过，没有在 PowerPoint 或 Keynote 里打开。LibreOffice 没有楷体，第 4 页的“糖异生”显示成方框；PowerPoint 里应换成系统的楷体或其他中文字体，没核实。
- 第 9 页举的 CAT I 例子，报告 3.11 节里仍是错的写法（12-08 核对文档 A15，等用户决定是否改报告）。
- 第 8 页“16 diseases and drugs”取决于另一工作线的病例最后是否提交。
- `npm audit` 报 pptxgenjs 依赖的 image-size 有高危漏洞（处理恶意 JXL/HEIF/ICNS 图片时死循环）；这里只读我们自己的 PNG，没有升级。

### 5. 要用户定的
- 姓名是否写全名、是否加学号（建议 PPT 上只写姓名）。

## 2026-12-10 07:58 EST · 合并组员 PR #15–#22，按教材修正（Claude，原会话加一个分出的子会话）

### 1. 这次做了什么
- 用户要求：“我看我同学都PR了 看看”。我检查了 8 个开放的 PR 并汇报了问题。
- 用户决定：“可以 这些问题你直接解决吧qsj不用人工核对 你直接进行就可以”。因此 8 个 PR 全部合并，不再等权圣杰（quanshengjie604-beep）补人工核对，核查中发现的问题都由本工作线修掉。
- 合并（8215e4e，已推送）：本地按 #15 → #22 顺序 `--no-ff` 合并。冲突两处，都是两侧保留：
  - `docs/ai-log/ChristAmour8.md`：两个 PR 都新建了这个文件；保留先合并的一侧，把另一侧的任务段追加在后面（共 7 段：B1–B5、C1、C2）。
  - `data/meta.json`：果糖模块与三个植物模块的条目都保留。
- 8bf3e9d 果糖-1-磷酸途径只在肝（Fig. 14-11，p. 561：肝走果糖激酶，肌肉和肾走己糖激酶）：
  - `tools/tissues.py` 新增 `except` 字段，用于在通路组或区室组里排除个别反应；第一遍解析时校验它。
  - `tools/cells.py` 允许 `hide` 与 `only` 同时使用。
  - `data/tissues.json` 在肝新增一组 KHK、FBA2、TRIOK；肌肉、脑、红细胞的糖酵解组排除这 3 个反应。
  - `data/cells.json` 在肌细胞、脂肪细胞、神经元、红细胞、植物细胞中隐藏这 3 个反应。FRUt1r 属于转运通路，不受影响。
- 227d523 消除合并后门禁的 25 条警告（07:48 一节提到的那些）：
  - 植物细胞补类囊体膜（hu）、过氧化物酶体与线粒体（mx）、过氧化物酶体与叶绿体（xh）三处区域；过氧化物酶体改成单独的椭圆；
  - `data/roots.json` 补 10 个词素（cis、per、phot、chlor、plast、cyan、glyox、system、some、on），并调整 oxid、plain；
  - 补 8 个代谢物的结构式；pq、pqh2 写明分子式。
- 1b36254 植物模块和 C2 提出的问题，逐条对照教材原文修正：
  - 光合作用：
    - ATPSh 引用 p. 786–788，并说明每个 ATP 按 4 个 H⁺ 计（p. 787）；
    - BFBPh 的 pH/Mg²⁺ 效应改为变构调控（p. 811）；
    - RBPCh 加 rubisco 活化酶，并写入夜间抑制物（p. 804）；
    - FNORh、FBA3hi、PRUK_1 改用教材里的酶名；
    - CBFC、PSIIred、TPIh 改正引用页码。
  - 光呼吸：
    - GLYCOXx 写明 H₂O₂ 由过氧化物酶清除（p. 814、p. 840）；
    - GCS_SHMTm 改名为甘氨酸脱羧酶复合体加 SHMT；
    - HPYRRx 注明教材称它为 α-羟酸还原酶；
    - RBCh_1 的引用扩到 p. 818；
    - GGATx 注明“氨基供体是谷氨酸”取自模型，教材没有写。
  - 乙醛酸循环：CS 的说明写明本模块是大肠杆菌版本、画在胞质；植物里位于乙醛酸循环体，脊椎动物没有这条旁路（p. 657）。
  - 代谢物：glyc__R 的中文名改为 D-甘油酸。
  - C2 的 4 处：
    - GLUDym 加 p. 702；
    - G6PPer 加 p. 610、Table 15-5、Fig. 15-24；
    - RNDR4 补写 ATP 和少量 dATP 在底物专一性位点上的作用（p. 919）；
    - HEX1 的说明改为“己糖激酶 I、II”（p. 602）。
- b1b151a 示踪预设对照书后答案（qsj 的 C4 表）：
  - glu_urea：Ch. 18 #16 的答案里鸟氨酸不带标记，所以预设关闭鸟氨酸 δ-转氨酶（ORNTArm，p. 892），并加 5 条检查：
    - 鸟氨酸（线粒体、胞质两处）都不带标记；
    - 瓜氨酸只在 Nω 带标记；
    - 精氨酸只在 Nω1、Nω2 带标记；
    - 天冬氨酸在 N、C1、C4 带标记。
  - glc1 与 propionate：答案编号与本网站编号不同，各写一条对应说明。答案的柠檬酸 C-4 是本网站的 C2；答案的 [3-¹⁴C]琥珀酰 CoA 是本网站的 C2。
  - triose：加检查“磷酸二羟丙酮首先在 C3 带标记，经 TPI”。qsj 表里说“题答直接指出 DHAP C1”，与书后答案不符：答案原文写的是 DHAP C-3，与本网站编号一致。
  - palmitate：加一条说明，指出葡萄糖带标记是原子的去向，不是生成量（Fig. 16-7）。
  - gln_amide：加检查“到第 2 步时，IMP 恰好在 N3、N9 带标记”。
- 我的判断：
  - 乙醛酸循环模块的区室保留 `_c`，只在说明里交代；
  - 光系统 I 沿用模型里的 photon680 编号，不改；
  - glu_urea 选择关闭 ORNTArm，而不是保留开放网络，因为这样与教材答案一致，且与 glc1 关闭 PCm 的做法相同。

### 2. 现在真实状态
- 07:56 EST 在 b1b151a 跑门禁 `python3 tools/build.py --check --require-complete all`：最后一行 `OK`，0 条警告。
  - 15 个模块，189 个反应（全部注释）；152 个代谢物，其中 141 个有结构式。
  - 180 个反应验证了元素守恒，149 个标出变化原子。
  - 病例 10/10。
  - 示踪：15 个预设、53 条预期，全部通过（`python3 tools/tracing.py`）。
  - 词根 562/562，139 个词素；47/106 条说明引用教材。
  - 细胞视图 7 种细胞，876 处反应。
- 推送到 origin/main：8215e4e..b1b151a，包含另一会话的 7b3f72c（只改了 STATUS）。Pages（run 48550723818）和 check（run 48550723860）都是 success。线上 `data.js` 与本地构建按 JSON 解析后只差 `build.generated` 时间戳；字节不同是因为 `changes` 里的键顺序：本地读的是排序过的缓存，CI 是现算的。
- GitHub 上 PR #15–#22 均显示 MERGED（合并时查询）。

### 3. 卡在哪
- 本工作线没有新的阻塞。报告定稿仍卡在 07:48 一节写的姓名学号和 4 处 TODO。

### 4. 还没验证的
- TPIh 与 Fig. 20-9 的对应只核实了 p. 804 的文字（说 Fig. 20-9 中有对应的糖酵解步骤），没在图里逐步确认。
- “glycine decarboxylase” 这一说法在教材中只在 p. 644 出现（指向 Fig. 20-22），p. 814 正文写的是甘氨酸转为丝氨酸的反应。
- glu_urea 关闭 ORNTArm 后的网页效果没有在浏览器里看。它与 glc1 的 `off` 字段走同一条代码，门禁和 `tools/tracing.py` 都通过。
- 合并后报告的图 1 和植物细胞截图还没重截。
- 用户在原会话问过“What if? 病例能否多找一些”，本节没有处理。

### 5. 要用户定的
- 无

## 2026-12-10 07:48 EST · 完成度检查；汇报 PPT 的讲法（Claude，只讨论）

### 1. 这次做了什么
- 用户要求：问“我们这个项目是不是基本完成了”；接着说“需要做一个简单的汇报PPT”，问逻辑和故事怎么讲。
- 只读检查，没有改数据、代码和报告。只写了这一节。
- PPT 讲法，用户决定（按讨论顺序）：
  - 否决：按“问题 → 需求、冲突、调控”的课题汇报式故事线。
  - 否决：讲“我们如何设计这个 OS”的分层架构和原理。用户原话：“OS的发布会上 没有人说原理 都是介绍功能和设计的”。
  - 采用：发布会式，一页一个功能，一句话加一张大图。
  - 否决：外观类内容（液态玻璃、Dock、全键盘操作、手机适配）。用户原话：“毕竟是学术的课堂汇报 这样的属于偏题”。
  - 我的判断：同理，搜索、拖拽、右键菜单、链接分享、离线单文件、笔记也不上 PPT；只讲和生化内容有关的功能。
  - 否决：“One more thing” 页。用户原话：“后面的没有到one more thing的程度”。细胞视图改作普通的一页。
  - 用户决定：PPT “严格按照”老师课件的风格做。我看了 `Introduction (Part II)`、`Ch16`、`Ch23`、`Summary-I` 四份（LibreOffice 转 PDF 后看图，并读 XML 核对颜色和字体），总结如下，等用户确认：
    - 4:3（10 × 7.5 in），纯白底，母版没有装饰、页眉页脚、logo 或页码；
    - 全部 Times New Roman 加粗，中文术语用括号注在英文后（宋体或楷体）；
    - 颜色：标题蓝 `3333FF`，正文黑，重点红 `FF0000`，次要重点绿 `00CC00` / `00B050`；
    - 三种页型：章节封面（蓝色大字加黑色标题，偶有红、绿一句话）；文字页（蓝色标题居中，常是两三行的完整论点句，下接左对齐 28 pt 黑色要点，关键词标红）；图页（教材图占满，下方居中一句蓝色图注，图旁红色短句或红框标重点）；
    - 习惯：红色 “*****” 标重点，“---” 连接解释，步骤标签红色写在左上，ΔG 数值黑色粗体。
- 当前提议的结构（我的提议，等用户确认）：BiochemistryOS 开场 → One network（全图和数字）→ Every reaction, explained（反应详情：酶、EC、调控、教材页码、结构式方程、元素守恒、词根）→ Grow（生长，糖异生与糖酵解空转为例）→ Trace（示踪）→ Count（能量账）→ Inside the cell（细胞视图、组织、PDB 轮廓）→ What if?（病例）→ Built by four. Powered by AI.（分工与 AI 使用）→ Available today（网址、二维码）。

### 2. 现在真实状态
- 07:38 EST 在 HEAD 8215e4e 跑门禁 `python3 tools/build.py --check --require-complete all`，最后一行 `OK`：15 个模块、189 个反应（全部注释）、152 个代谢物、病例 10/10、15 个示踪预设、11 条能量账、7 种细胞 883 处反应。
- 同一次门禁有 25 条警告，来自刚合并的植物模块：植物细胞 8 个反应（区室 hu、mx、xh）没有区域；11 个代谢物没有结构式；十几个植物词汇的词根没拆。
- `python3 tools/report.py --final`：`not final`。`report/members.local.json` 不存在，4 个人的姓名学号空着；生成稿里 4 处 TODO（组员贡献两段、4.1 节新模块、第 5 节组员 AI 使用）。
- 并发：07:37 EST 另一个会话重新合并 PR #15–#22 并推送；07:47 EST 它又提交了 8bf3e9d（未推送），工作区里 `data/cells.json`、`data/metabolites.json`、`data/roots.json`、`data/specs/photosynthesis.json` 有它未提交的改动，看起来在处理上面的警告。本会话没有碰这些文件。

### 3. 卡在哪
- 报告定稿：姓名学号要用户建 `report/members.local.json`；4 处 TODO 可以从 `docs/ai-log/` 的“我负责的部分”填。

### 4. 还没验证的
- 网络学堂页面写“完成方式 每人独立完成一份作业”：是否每个组员都要各交一份，没确认。
- 上面 25 条警告在另一会话改完后是否消失，没核对；图 1 和植物细胞要在那之后重截。

### 5. 要用户定的
- PPT 是否按上面的结构做，语言暂定英文。
- 报告 12 处出入和 L1–L5 怎么处理（沿用 12-08 一节）。

## 2026-12-08 22:36 EST · 膜蛋白按 PDB 实测结构画轮廓（Claude）

### 1. 这次做了什么
- 用户要求：“然后 有些蛋白的可以 使用真实的结构 进行示意”。我提议在细胞视图里把膜蛋白的胶囊换成按 PDB 结构算出的侧面轮廓，只存轮廓数据，并问能否下载 8 个结构文件。
- 用户决定：“可以 下载吧”。
- 下载：8 个 mmCIF 从 files.rcsb.org 下到 `.cache/pdb/`（Git 忽略）。另用 RCSB 的 GraphQL 接口取了这 8 个条目的元数据和跨膜片段注释，存成 `ID.rcsb.json`。没有下载 OPM 自己的文件。
- 提交 397956f：
  - `tools/protein_shapes.py`（新，只用标准库）：`fetch` 下载；不带参数时计算轮廓并写回数据文件。判据写在文件开头：
    - 膜法向取跨膜螺旋的公共轴，倾斜超过 40° 的螺旋不计；
    - 一个“锚点”（已知在哪一侧的亚基或肽段）定 N 侧，正电荷在内规则和原子多的一侧只作旁证；
    - 视线取最宽的一面；
    - 原子投影到 1 Å 网格，膨胀 8 Å、腐蚀 5 Å，填掉小于 150 Å² 的洞，再描边、简化（1.5 Å）。
  - `data/proteins.json`（新）：8 个蛋白的 PDB 号、对应反应、锚点及理由，以及脚本算出的轮廓和来源（标题、物种、方法、分辨率、文献）。
  - `tools/build.py`：校验这个文件并打包进页面。`tools/cells.py`：文件说明加一段。
- 提交 bc04338（`web/app.js`、`web/style.css`）：
  - 动物细胞里，7 个膜蛋白画成轮廓，横跨所在的膜：复合体 I、III、IV，ATP 合酶，ADP/ATP 载体，GLUT1，MCT1。基质侧或胞质侧朝里，弧形膜（红细胞）上按切线旋转。
  - 所有轮廓用同一比例（0.026 px/Å × 字号），彼此大小按真实比例。
  - 放不下名字的小蛋白，名字写在它内侧旁边。
  - 图例加一项。
  - 详情窗口加“蛋白质结构（PDB）”一节：按 1 px/Å 画轮廓和膜带，附 PDB 链接、物种、方法、分辨率、尺寸和文献 DOI。复合体 II（1ZOY）只在详情里出现，因为 SUCDQm 在网络里是基质反应，不在膜上。
- 提交 f833f89：
  - README：细胞视图说明加一句，数据表和工具表各加一行。
  - 报告 3.7 节加 “Real protein shapes” 一条；4.2 节读法、3.10 节和附录 B 补上 PDB 来源。
  - 重截图 3a、3b，图 3b 图注说明轮廓。
- 我的判断：
  - 锚点：
    - 复合体 I：NDUFS1（75 kDa），基质；
    - 复合体 II：SDHA，基质；
    - 复合体 III：核心蛋白 1，基质；
    - 复合体 IV：COX5A，基质；
    - ATP 合酶：α 亚基（F1），基质；
    - ADP/ATP 载体：TM1–TM2 之间的基质环（残基 40–65）；
    - GLUT1：TM6–TM7 之间的胞内螺旋结构域（210–265）；
    - MCT1：TM6–TM7 之间的胞内环（196–258）。
  - ADP/ATP 载体原先用 N 端做锚点，但 N 端算出来在膜带里（−3.2 Å），所以改用基质环。
  - ATP 合酶的视角从最宽的一面转 80°。在这个角度，F1 下的柄显出“颈”，和教材图 19-25 的画法一致。九个角度都看过。
  - 植物细胞保留胶囊：这些结构都是动物蛋白（人、牛、猪）。写在 `skip_cells` 里。
  - GLUT1 的名字注明“代表 GLUT 家族”：肝、神经元、肌肉的转运体分别是 GLUT2、GLUT3、GLUT4，我们统一用 GLUT1 的结构。

### 2. 现在真实状态
- 脚本输出（22:30 EST）：

  | 蛋白 | PDB | 尺寸 (Å) | 计入的跨膜片段 | K+R N:P | 原子数 N:P |
  |---|---|---|---|---|---|
  | 复合体 I | 5XTD | 277 × 216 | 72/78 | 144:83 | 47265:18330 |
  | 复合体 II | 1ZOY | 87 × 128 | 5/6 | 12:4 | 7654:826 |
  | 复合体 III | 5XTE | 147 × 169 | 24/26 | 64:25 | 21329:11879 |
  | 复合体 IV | 5Z62 | 117 × 131 | 29/29 | 35:22 | 7089:7570 |
  | ATP 合酶 | 6ZPO | 137 × 238 | 23/29 | 20:26 | 35457:3866 |
  | ADP/ATP 载体 | 1OKC | 59 × 68 | 3/6 | 15:4 | 1469:785 |
  | GLUT1 | 4PYP | 63 × 79 | 12/12 | 16:6 | 2011:1458 |
  | MCT1 | 6LZ0 | 75 × 112 | 13/13 | 17:7 | 1498:2502 |

  - 正电荷在内规则 8 个里 7 个与锚点一致。不一致的是 ATP 合酶：锚点 F1 离膜中心 122 Å，原子数 N:P 是 35457:3866，方向无疑。
  - MCT1 的 P 侧原子多，是因为 basigin 的胞外 Ig 结构域。
- 复合体 I 的轮廓和原子投影密度叠在一起看过，边界贴合。它比教材图 19-9 的 L 形厚，因为人源结构的附属亚基也投影进去了。
- 再跑一次脚本，`data/proteins.json` 的哈希不变（`e7d12231cd2e1131`）。
- 门禁 `OK`，新增一行 `membrane proteins outlined from PDB structures: 8`（22:33 EST）。`python3 tools/report.py` 正常，TODO 仍是原来那 4 处。
- 交互测试 `scratchpad/shotjs/cellzoom.mjs`（未进 Git）：控制台没有报错（`logs []`）。
- 截图看过：7 种细胞、动物细胞的线粒体放大、详情窗口（中英文）、深色模式的肝细胞。
- 推送 `10b0568..f833f89`。Pages run 48222023870 和 check run 48222023928 都成功。线上 `app.js` 的 SHA-256 与本地一致（`04d011809a61…`），线上 `data.js` 含 `proteins`（22:35 EST 用 curl 取回）。

### 3. 卡在哪
- 本次没有新阻塞。上一节的两条仍在：报告 12 处出入等确认；`report/members.local.json` 等用户建。

### 4. 还没验证的
- 8 个锚点是我按结构论文的常识定的，没有对教材页码。ADP/ATP 载体、GLUT1、MCT1、COX5A 这几个最好有人看一眼。
- 膜法向是用 RCSB 注释的跨膜片段自己算的，不是 OPM 给出的取向。ADP/ATP 载体的螺旋倾斜大，6 段只计入 3 段，角度可能偏几度。
- 轮廓是整个结构的投影，和教材的示意图不完全一样（例如复合体 I 更厚）。报告 3.7 节的新段落还没有人工看过。
- 只看了 Chrome；Safari、Firefox 没看。深色模式只看了交互测试里的一张截图。

### 5. 要用户定的
- 无新增。上一节的仍然有效：报告 12 处出入和 L1–L5 怎么处理。

## 2026-12-08 22:06 EST · 报告补细胞视图和插图；报告与反应链的教材核对（Claude）

### 1. 这次做了什么
- 用户要求：问“现在还有什么可以继续做的”。我列了三项可以马上做的，用户回复“对 做一下”：
  - 报告补上细胞视图；
  - 截图 1、图 2，并加一张细胞视图的图；
  - 对照教材核对报告 3.10、4.5、4.6 节和细胞视图的反应链顺序，把出入列出来，由组员人工确认。
- 用户决定（上一轮）：看过细胞视图截图后回复“可以 类似这样”，确认采用这种风格（已记在上一节）。
- 提交 546c0c4（`web/app.js`）：细胞视图的反应链改为沿碳骨架。
  - 有两个产物时，先接从输入继承碳原子最多的那个。碳原子数取自示踪用的原子映射。
  - 链的第一步，从给输出碳原子最多的底物开始。
  - 可逆反应只有在按正方向接不上时才倒读。
  - 结果：GMP 合成酶的主线是 XMP → GMP，不再是 Glu；精氨琥珀酸从瓜氨酸开始；谷氨酸半醛从鸟氨酸来；磷酸戊糖途径非氧化阶段按教材的戊糖 → 己糖书写；β 氧化接到豆蔻酰-CoA 和“再 6 轮”。
  - 我的判断：这些是我写的程序把主线选错了，属于显示错误，所以直接改了；没有改任何生化数据。
- 提交 8bcd19d：报告。
  - `report/report.src.md`：
    - 开头和 3.1 节改成“五种看法、五个应用”；
    - 新增 3.7 节 “Reactions inside a cell”，原 3.7–3.10 顺延为 3.8–3.11，交叉引用已更新；
    - 4.2 节加上细胞视图的读法；
    - 图 1、图 2 的 TODO 换成真图，另加图 3a（肝细胞全貌）和图 3b（放大到线粒体）。
  - `report/fig/*.png`：4 张截图，1440×900、2 倍分辨率、浅色、英文，共约 3.9 MB。
  - `tools/report_figures.mjs`（新）：自带本地服务器，用无头 Chrome 截这 4 张图。网络变了以后重跑即可。
  - `tools/report.py`：把正文引用的图复制到 `dist/report/fig/`；引用的图不存在时报错。
  - `README.md`：工具表加一行。
- 提交 eac848b：核对结果 [docs/12-08 报告与细胞视图教材核对.md](12-08%20报告与细胞视图教材核对.md)。
  - 第 1 部分：报告 3.11（原 3.10）、4.5、4.6 节共 48 条论断，12 条有出入。
    - 我的判断：由一个 Claude 子代理逐句核对，只读、不改文件。我抽查了 A2、A15、B7、B14、B16 五条，都与教材原文一致。
    - 例如：CAT I 是肉碱穿梭的第二步，不是第一步（p. 671）；ATP 激活 ATCase、核苷酸反馈抑制、谷氨酰胺合成酶的累积反馈，教材讲的都是 E. coli（pp. 889、914、916）；“身体的细胞带着相同的基因”在教材里找不到；“氮经柠檬酸循环进入”不准确，进入循环的是碳骨架。
  - 第 2 部分：细胞视图的反应链。已改的 5 类见上；还有 5 条（L1–L5）等人工确认，例如半胱氨酸合成应以 Ser 为主线（p. 894），程序规则做不到。
  - 我的判断：报告正文还没有按第 1 部分改，等用户或组员确认后再改。

### 2. 现在真实状态
- 门禁 `python3 tools/build.py --check --require-complete all`：`cell view: 7 cell types, 834 reaction placements`，最后一行 `OK`（22:03 EST）。
- `python3 tools/report.py`：生成 `dist/report/report.md`，9416 词，4 张图已复制。剩 4 处 TODO，都要等组员 PR：第 2 节两位组员的贡献、4.1 节的新模块、第 5 节组员的 AI 使用。姓名和学号仍是占位符，因为没有 `report/members.local.json`。
- 反应链：改程序前后各从 7 种细胞导出一次，逐行比较。只有上面那几类链变了，其余不变。121 个反应、169 段链都过了一遍。
- 交互测试（`scratchpad/shotjs/cellzoom.mjs`，未进 Git）：区域缩放、点反应、点代谢物、英文界面、手机布局都正常，控制台没有报错。
- 推送 `a5ac22e..eac848b`。Pages run 48218261360 和 check run 48218261260 都成功；线上 `app.js` 的 SHA-256 与本地一致（`b2dbb09d080b…`，22:08 EST 用 curl 取回）。
- 4 张图逐张看过。图 1 原来被欢迎通知挡住，图 2 原来只露出详情窗口的上半，都已重截。

### 3. 卡在哪
- 报告第 1 部分的 12 处出入：等用户或组员确认，再按核对文档的建议改报告正文。
- 姓名、学号：仍需用户在本机建 `report/members.local.json`。

### 4. 还没验证的
- 子代理核对的 48 条里，我只抽查了 5 条；其余以核对文档为准，需要人工看。
- 2.3 节的 L1–L5 没有改，需要人工决定。
- 报告还没有导出成 PDF 或 Word，图在纸面上的大小和清晰度没看过。图 3a 整张细胞的字很小，所以另加了放大的图 3b。
- 组员的模块合并后，图 1 和植物细胞都会变，要重跑 `node tools/report_figures.mjs`。

### 5. 要用户定的
- 是否按核对文档改报告的 12 处，以及 L1–L5 怎么处理。
- 用户新提的“有些蛋白可以用真实的结构示意”：怎么做、要从 RCSB PDB 下载哪些结构文件，已在对话里请用户决定；定下来后另记一节。

## 2026-12-08 10:52 EST · 细胞视图改版：程序画的细胞图和反应式（Claude）

### 1. 这次做了什么
- 用户要求：
  - 嫌原来的细胞底图太丑，请我参考同学 GitHub 账号 jiangchuanlinyu 里的生化作业，那边的背景图画得比较好。
  - 看过之后确认：“对 我希望的是这种效果”，也就是柔和、扁平的示意图风格。
  - “反应也是那种反应式的形式 不要现在这样方框形式”。
- 用户决定：看过改版后的动物细胞、肌细胞和植物细胞截图后回复“可以 类似这样”，确认采用这种细胞图风格和反应式写法。以后在这个基础上微调，不再整体换风格。
- 我的判断：
  - 同学那组的图带有版权署名。我只参考风格，不复制、不上传他们的图。
  - 细胞和细胞器改由程序画成矢量图形，不再用 AI 画的位图。
- 提交 71f93cd，已推送。改动的文件：
  - `data/cells.json`：
    - `image` 换成 `art`：细胞轮廓、细胞器、高尔基体、糖原颗粒、肌原纤维；
    - 区域坐标按新图重排；
    - 骨骼肌细胞改成两个贴在肌膜下的核，加了糖原颗粒；
    - 更新了说明文字（about）和肌细胞简介。
  - `web/app.js`：
    - `drawArt` 按 `art` 画图：每种材料一个色相，浅色和深色模式各自调和；线粒体有外膜和带嵴的内膜，叶绿体有双层被膜和基粒，内质网有核糖体点，细胞核有双层核膜和核仁。
    - 嵴、基粒和糖原颗粒都避开文字摆放；内膜上徽章之间剩下的位置留给嵴。
    - 区室里的反应改成反应式链：前一步的产物是后一步的底物时接成一串；酶写在箭头上，其余底物（+）和产物（→）用小字写在箭头下；可逆反应用双箭头；代谢物名可以点。
    - 膜上的徽章改成按通路着色的胶囊；图例改成箭头和胶囊。
  - `web/style.css`：新增反应式和胶囊的样式，删去旧的方框样式。
  - `tools/cells.py`：
    - 新增 `check_art`，校验 `art`：种类、键名、几何、`on` 指向的膜区域，`cristae` 只用于线粒体；
    - 删去图片哈希和内嵌图片的代码。
  - `tools/build.py`：单文件版不再内嵌图片。
  - `.github/workflows/pages.yml`：不再复制 `web/img`。
  - `README.md`：更新细胞视图的说明，删去两行旧路径。
  - 删除 `web/img/cells/*.webp`（7 张）和 `art/cells/`（草图脚本和提示词），可以从 812873d 找回。
- 我的判断：调版面用的脚本留在 scratchpad，没有进 Git。版面以 `data/cells.json` 为准，以后直接改那里。

### 2. 现在真实状态
- 门禁 `python3 tools/build.py --check --require-complete all`：`cell view: 7 cell types, 834 reaction placements`，最后一行 `OK`（2026-12-08 10:49 EST）。
- 单文件版 `dist/metabolic-network.html` 共 1282 KB（上一版内嵌底图时是 1720 KB）。用 file:// 打开，下面的测试同样通过。
- Pages run 48098311932 和 check run 48098311925 都成功。
  - 线上 `app.js` 和 `style.css` 的 SHA-256 与本地一致（app.js `eb611b017ed9…`）。
  - 旧图片地址返回 404。
  - 线上肌细胞截图正常。
- 无头 Chrome 测试（脚本 `scratchpad/shotjs/cellzoom.mjs`，未进 Git），控制台没有报错：
  - 点区域按钮，k 从 0.596 放大到 1.339；按 `-`，缩到 0.956；
  - 从面板选中 GLCter，视图移过去，1 步高亮；
  - 动物细胞的 121 个反应步骤，每个的中心点都能点中它自己（`elementFromPoint` 121/121）；
  - 点画布上的步骤：选中 G6PDH2r，网址写入 `sel=r.G6PDH2r`；悬停时显示酶名和反应式；
  - 点代谢物名 G6P：选中 g6p，6 处名字高亮，121 步中 115 步淡出；
  - 深色模式下的肝细胞、英文界面下的肌细胞、390 宽手机上的植物细胞，都截图看过。
- 7 种细胞在 2200×1400 下逐张截图看过。改了这些：
  - 植物叶绿体的基粒压到了“还没有画这里的反应”的说明上；
  - 核仁压到了“细胞核”标签上；
  - 肌细胞的第二个核被线粒体挡住。
- `check_art` 的负面测试：11 种错误都报出，合法的输入不报错。
- 过程中出过两个问题，都已解决：
  - `--check` 只校验、不重写 `web/data.js`，截图一度用的是旧数据。
  - 截图浏览器的缓存也会留下旧数据，改成每次用新的配置目录。

### 3. 卡在哪
- 无。

### 4. 还没验证的
- Safari 和 Firefox；真实手机触控。
- 需要人工核对：
  - 细胞器的形态是否妥当：嵴、基粒、肌原纤维的明暗带、神经元的突起、脂肪细胞被挤扁的核；
  - 肌细胞新加的“左上的颗粒是糖原”。
- 反应链的顺序是程序自动接的：前一步的产物是后一步的底物就接上。没有逐条对照教材的通路图。可逆反应可能按反方向书写，箭头没错，但顺序可能和教材不同。
- 整个细胞缩到屏幕大小时，字最小只有 4.5 px，要放大才看得清。
- 组员的 A10–A12 合并后，植物细胞的叶绿体和过氧化物酶体里会有反应，需要重看版面。基粒会自动避开文字，但区域大小可能要调。

### 5. 要用户定的
- 无。

## 2026-12-08 01:10 EST · 细胞视图：反应写在细胞的相应结构上（Claude）

### 1. 这次做了什么
- 用户要求：把反应排在细胞的相应结构上，胞质的写在胞质里，叶绿体、线粒体的写在相应细胞器上，还要有肌肉细胞、植物细胞等。底图用 Codex 的 imagegen 画，多画几个挑好的，参考教材的画法。
- 用户指定模型 “GPT6.2Astray”。账号上没有这个模型，改用 `gpt-6.1-terra`，并已告诉用户。
- 提交 812873d，已推送。改动的文件：
  - `data/cells.json`（新）：7 种细胞，每种有底图、区域坐标，以及不写的通路或反应和原因。7 种是：动物细胞、肝细胞、骨骼肌细胞、白色脂肪细胞、神经元、红细胞、植物叶肉细胞。
  - `tools/cells.py`（新）：
    - 检查键名、形状、出处和组织 id；
    - 检查同一区室有没有被放到两个区域；
    - 按反应代谢物所在的区室（如 `c`、`m`、`cm`）把反应分到区域，没处放的报警告；
    - 给图片 URL 加内容哈希 `?v=`；单文件版把图片内嵌成 data URL。
  - `tools/build.py`：接入上面的校验，摘要多一行 `cell view: …`，单文件版写入 `window.CELL_IMAGES`。
  - `web/app.js` 和 `web/style.css`：新增“细胞”应用（键 8）。
    - 区室里的反应写成小卡片，按通路分组；跨内膜、跨质膜的转运蛋白和复合体写成徽章，排在膜的直边上。
    - 有组织数据的细胞沿用组织切换的 ✓/✕；红细胞没有的线粒体和内质网画在旁边并划掉。
    - 详情窗口多一行“在细胞里”，可跳过去；搜索能找到细胞；网址记录 `cell=`；支持深色模式。
  - `web/img/cells/*.webp`：7 张底图，共 364 KB。
  - `art/cells/`：版式草图脚本和提示词。
  - `.github/workflows/pages.yml`：发布时复制 `web/img`。
  - `README.md`：加了细胞视图的说明和 4 个新路径。
- 我的判断：
  - 选哪 7 种细胞。
  - 区室按代谢物的区室自动判定，不逐个手标。
  - 动物细胞不写光合作用和乙醛酸循环（Fig. 1-7，p. 656-657），也不写固氮酶 NIT（p. 882）和谷氨酸合酶 GLUSy（p. 888）。
  - 植物细胞只写糖酵解、TCA、氧化磷酸化、光合作用和 5 个转运反应。
  - 底图：每种细胞先画版式草图，再画 3 个变体，共 21 张。选用的是动物 v1、肝 v1、肌 v3、脂肪 v2、神经元 v2、红细胞 v3、植物 v2。
- 生成时出过一个问题：`hepatocyte-v2` 与 `plant-v2` 的图片哈希相同。核查后确认，`hepatocyte-v2` 目录里存的是并行运行的植物图，所以肝细胞实际只有 2 个可选变体。植物 v2 与植物草图一致，没有受影响。

### 2. 现在真实状态
- 门禁 `python3 tools/build.py --check --require-complete all`：`cell view: 7 cell types, 834 reaction placements`，最后一行 `OK`（2026-12-08 01:07 EST）。
- 单文件版 `dist/metabolic-network.html` 共 1720 KB（含内嵌底图）。用 file:// 打开，神经元底图正常显示。
- Pages run 47999712967 成功。线上 `animal`、`plant`、`erythrocyte` 三张 webp 和 `app.js` 的 SHA-256 与本地一致（app.js `a62fa6289607…`）。线上红细胞截图正常。
- 无头 Chrome 测试（脚本在 scratchpad，未进 Git），控制台没有报错和异常：
  - 点“线粒体基质”按钮：k 从 0.596 放大到 1.688；
  - 按 `-` 键：k 缩到 1.206；
  - 从面板选中 GLCter：视图移到该卡片，有 1 张卡片高亮；
  - 点画布上的卡片：选中 PGM，网址写入 `sel=r.PGM`；
  - 深色模式下的肝细胞、英文界面下的肌细胞、390 宽手机上的植物细胞，都截图看过。
- 内置浏览器里同时核对过：网址恢复、详情窗口的“在细胞里”按钮、组织卡片跳到对应细胞、搜索 “erythro”、肝细胞标记 52 个 ✓、1 个 ✕、91 个淡色。
- 内置浏览器面板里 requestAnimationFrame 不运行（500 ms 里 0 帧），所以带动画的缩放改在无头 Chrome 里测（见上）。
- `tools/cells.py` 的负面测试：未知通路、未知反应、`only` 不是对象时都给出错误，不崩溃。

### 3. 卡在哪
- 无。

### 4. 还没验证的
- Safari 和 Firefox；真实手机触控。
- 需要人工按教材核对：
  - 7 种细胞的简介和出处页码；
  - 植物细胞只写哪些通路；
  - 动物细胞隐藏 NIT 和 GLUSy 的理由；
  - AI 画的底图在形态上是否妥当，例如肌原纤维的明暗带、神经元的突起。
- 整个细胞缩到屏幕大小时，拥挤区域的卡片字号最小到 4.5 px，要放大才读得清。是否可以接受，需要人看。
- 组员的 A10–A12（光合作用、乙醛酸循环、光呼吸）合并后，新反应应该落进植物细胞的叶绿体和过氧化物酶体。届时要重跑门禁看有没有“no region”警告。类囊体腔等 meta 里还没有的区室，需要先加进 meta 和 cells.json。

### 5. 要用户定的
- 无新增事项。

## 2026-12-08 00:29 EST · “文件”里加“笔记”文件夹（Claude）

### 1. 这次做了什么
- 用户问“操作系统该有的 是不是都有了？”。我对照 12-07 的清单核查后回答：桌面层的项目都有了，剩下一处缺口是“文件”里看不到用户自己写的笔记。用户回复“加上”。
- `web/app.js`：
  - `FILE_FOLDERS` 加了 `notes`，放在最后；底栏路径写 `IndexedDB · biochemistry-os/notes`。
  - 列表按 Notes 的顺序排，最新的在前。每行是：标题、钉住对象加摘要、修改时间。
  - 没有笔记时显示“还没有笔记。”，筛选无结果时仍是“没有匹配项。”。
  - `openItem` 新增 `note` 这一类，用 `nbOpen` 打开。`OPENS.notes` 加了 `note`，所以笔记可以拖到 Dock 的“笔记”上；拖到地图上也会打开，拖到其他应用上不接受。
  - 右键菜单：打开、在图上显示（只对钉住的笔记）、复制名称、删除笔记。删除用 `nbDelete`，可以从通知里恢复。笔记没有对应的数据文件，所以去掉了“复制路径”。（我的判断）
- `README.md`、`report/report.src.md` 3.1：“文件”的说明里加了笔记文件夹。

### 2. 现在真实状态
- 门禁 `python3 tools/build.py --check --require-complete all` 最后一行 `OK`（00:28 EST 重跑，提交前）。`node --check web/app.js` 通过。
- 内置浏览器（127.0.0.1:8765，1024×768）实测：
  - 空文件夹提示正确；
  - 新建一条钉在 PEP 上的文字笔记和一条清单后，“文件”即时出现 2 项；
  - 筛选 PEP 剩 1 项，筛选 zzz 显示“没有匹配项。”；
  - 右键菜单内容正确；删除后通知中心能恢复；
  - 双击能打开；拖到 Dock 的“笔记”上能打开，拖到“示踪”上不接受，拖到地图上能打开；
  - “在图上显示”跳到全图并选中 m.pep；
  - 英文界面和深色模式显示正常，控制台无报错。
  - 测试笔记已删除（IndexedDB 计数 0），语言已切回中文。

### 3. 卡在哪
- 无。

### 4. 还没验证的
- 单文件版 `dist/metabolic-network.html` 没有单独测。这次改动不涉及路径，按理不受影响，但没有实测。
- 拖放用的是合成的 DragEvent，没有用真实鼠标拖。Safari 和 Firefox 没有测。

### 5. 要用户定的
- 无。

## 2026-12-07 23:20 EST · 渲染优化：减少卡顿和内存（Claude）

### 1. 这次做了什么
- 用户要求（原话）：“最后 进行一下渲染的优化 减少卡顿 减少对设备内存 等的使用”。
- 提交 c756137（`web/app.js`、`web/style.css`、`tools/perf.mjs`、`README.md`）：
  - 新增基准脚本 `tools/perf.mjs`：起一个本地服务，用 DevTools 协议驱动 headless Chrome，重放 8 个手势（静置、拖动、滚轮缩放、悬停、选中 ×12、拖窗口、窗口下拖动、追踪静置），报帧间隔、长帧、样式/布局/主线程耗时和内存（macOS `top` 的 footprint）；`--throttle 4` 降速 CPU，`--web DIR` 测另一份 web/，`--trace` 记录某个手势的线程事件。README 工具表加了一行。
  - 拖动：`#viewport` 改用 CSS `transform`，不再改 SVG 的 `transform` 属性，避免每帧重新排版整张图。
  - 缩放：Chrome 在 SVG 内部缩放变化时会重新排版每个 `<text>`。现在缩放过程中 `#viewport` 保持上次排好的比例，其余部分由 `<svg>` 元素本身的 CSS 缩放承担；缩放偏离超过 25 % 且距上次排版 ≥150 ms，或停下 140 ms 后，才更新字号、线宽并重新放标签。
  - 指针和滚轮输入合并为每帧一次视图更新；舞台、桌面和 Dock 预留的尺寸按窗口大小缓存（ResizeObserver 失效；手机布局每次现读）。
  - `--free-l`/`--free-r` 原来设在 `#desk` 上，拖窗口会让整张 SVG 重算样式；现在只设在用到它们的 `#legend`、`#stepper`、`#intro` 上，值不变时不写。
  - 追踪当前步的虚线动画改成 `steps(8)`（每秒 10 步）：连续移动时 GPU 每秒要把地图和上面的玻璃窗口重画 60 次。
  - 内存：结构式 SVG 按 LRU 缓存 150 个；笔记图片在列表（短边 80 px）和图块（短边 400 px）里显示 WebP 预览，不再解码原图（`<img>` 不管画多小都解码整张图）；悬停卡片只在内容变化时量尺寸；缩放读数只在数值变化时改文字。
- 我的判断：
  - 试过给地图加 `will-change: transform`：降速下拖动掉帧 57 次、主线程 2966 ms，比不加差得多，已撤掉。
  - 25 % / 150 ms / 140 ms 三个常数按基准数字和观感取舍：阈值再小，缩放中途重新排版更频繁；再大，标签在缩放中的字号偏差更明显。
  - 虚线步进是观感上的让步（变成“行进的蚂蚁”式跳动），换来追踪模式 GPU 忙碌时间减半。
  - 渲染方式没有改动任何数据、生化内容或图上的位置。

### 2. 现在真实状态
- 门禁：`python3 tools/build.py --check --require-complete all` 最后一行 `OK`（提交 c756137 前运行；该提交时间 23:09 EST）。
- 线上（23:08 EST 查询）：Pages run 47984415011（head c756137）success；带 `?v=` 取回的线上 `app.js`、`style.css` 与本地 sha256 前 16 位一致（a1d9a3e8404d7a9c、d25aa37430d02bc8）。
- 基准（本机 headless Chrome，4 倍 CPU 降速，3 次取中位数；旧版 = aac05a3 的 web/ 加同一份 data.js，22:36 EST；新版 = c756137，23:17 EST 单独运行）。结果文件：`docs/perf/2026-12-07-aac05a3-t4.json`、`docs/perf/2026-12-07-c756137-t4.json`。

  | 手势 | 旧版 | 新版 |
  |---|---|---|
  | 拖动 | 主线程 894 ms，布局 211 ms | 190 ms，布局 1.8 ms |
  | 滚轮缩放 | 掉帧 70，主线程 4108 ms（样式 1250、布局 1083） | 掉帧 16，1618 ms（样式 322、布局 368） |
  | 拖窗口 | 掉帧 4，主线程 1635 ms（样式 1263） | 掉帧 0，165 ms（样式 51） |
  | 窗口下拖动 | 主线程 910 ms | 215 ms |
  | 追踪静置 2 s | 主线程 779 ms | 183 ms |
  | 悬停 | 385 ms | 309 ms |
  | 选中（每次） | 中位 22.2 ms，最长 56 ms | 中位 24.0 ms，最长 38 ms |

  - 追踪模式的 GPU 忙碌时间（`--trace idle`，未降速，22 点左右测）：每 2 秒 718 → 327 ms，绘制帧数 120 → 52。
  - 页面加载：旧版脚本 54–102 ms、新版 52–71 ms（各 3 次单独运行，23:16 EST），没有变慢。中途一次合并运行出现过 223 ms，是两次基准同时运行造成的，已重测。
  - 内存：加载后渲染进程 footprint 旧 228–231 MB、新 212–214 MB，GPU 进程都在 182–187 MB；跑完全部手势后渲染进程 291 → 241 MB（各一次中位数，GPU 479 → 497 MB）。这些差别没有重复测过，只能说没有变多。4 轮手势无泄漏（节点 9428、监听器 80、堆约 4.2 MB 不增长，22 点左右测）。
  - 笔记图片：1600 px 的图在图块里是 600×400 的 WebP，解码内存约 1 MB，原来约 7 MB（按像素数估算）。
- 正确性：
  - 比对脚本在 6 种状态（全图、放大、生长第 6 步、追踪、案例、选中）下核对新旧版的视图、CSS 变量、节点屏幕位置和可见标签，全部一致（标签在同一缩放下放置后）；缩放中途节点位置误差 ≤0.43 px。
  - 内置浏览器（测试副本 127.0.0.1:8768，与提交的文件逐字节相同）：拖动、缩放中途与停下、选中后移到可见处、结构式缓存命中、悬停卡片位置、拖窗口时图例让开、笔记图片预览替换；375×812 下拖动 30 px、滚轮缩放停下后 `zooming` 类和 svg transform 都清掉、文档宽 375 无横向溢出、详情窗口正常。
  - 控制台：唯一的报错是修复前那次 `setPointerCapture`（上一节已加 try/catch，来自旧页面），没有新报错。

### 3. 卡在哪
- 无。

### 4. 还没验证的
- Safari 和 Firefox：`<svg>` 元素上的 CSS transform、`overflow: visible`、WebP 生成（不支持 WebP 的浏览器 `toDataURL` 会给同样缩小的 PNG，仍省内存，但没实际测过）。
- 真实触控板双指缩放和触屏捏合：只用合成滚轮事件测过。
- 真实的慢笔记本和集成显卡：只有 headless Chrome 的 4 倍 CPU 降速；玻璃窗口在集成显卡上的 GPU 开销没测。
- 缩放过程中标签字号最多偏 25 %、停下后才回正，需要人看是否可以接受。
- 内存数字只是同一台机器上一两次测量，差别在噪声范围内，没有做重复统计。

### 5. 要用户定的
- 是否把 GitHub 仓库也改名为 BiochemistryOS（仍未定）。

## 2026-12-07 21:49 EST · 窗口也用液态玻璃；新增“笔记”应用（Claude）

### 1. 这次做了什么
- 用户要求（原话）：
  - “这些面板也可以有液态玻璃的效果吧”（附截图：详情窗口、全图窗口和悬停卡片）。这推翻了上一节“只用在控件上”的选择，记为用户决定。
  - “我觉得还可以允许用户添加笔记 图片什么的 然后 笔记的形式可以很多样”（上一节排队的那项）。
- 提交 d52660c（`web/style.css`、`web/app.js`、`README.md`）：窗口和悬停卡片改成液态玻璃。
  - 窗口用较厚的磨砂：浅色底不透明度 0.58（在前的窗口 0.66），深色 0.62/0.70，`blur(30px) saturate(1.8)`；标题栏再淡一层；窗口加同样的一圈亮边。
  - “降低透明度”打开时窗口回到原来的不透明底色；手机布局（≤900 px）里窗口仍是不透明的。
  - 悬停卡片从深色气泡改成和菜单一样的磨砂玻璃，文字随主题变色。
  - 我的判断：0.70/0.78 时看不出玻璃感，降到 0.58/0.66，长文字仍看得清（浅色、深色截图核对）。
- 提交 f782b69（`web/app.js`、`web/style.css`、`README.md`）：新增“笔记”应用（Dock 和键 7）。
  - 五种笔记：文字、清单、图片、手绘、问答卡；六种颜色；可按种类筛选、搜索。
  - 钉在图上：笔记可钉在当前选中的代谢物或反应上，地图出现便签标记（点它打开笔记，不改变选中），详情窗口列出钉在它上面的笔记；右键菜单有“添加笔记”，桌面右键有“新建笔记”。
  - 图片：粘贴、拖进窗口，或拖到地图上的代谢物/反应上（新建一条钉在它上面的图片笔记）；超过 1600 px 或 400 KB 的图重新压成 JPEG 0.85。
  - 手绘：存笔画（1200×800 白纸），三色三粗细、橡皮、撤销、清空（可撤销）。
  - 问答卡：点卡片翻面；“复习全部问答卡”逐张过，方向键和空格可用。
  - 存储：浏览器 IndexedDB（库 `biochemistry-os`、表 `notes`），保存延迟 450 ms，离开页面时立即写入；没有 IndexedDB 时只存在内存里并提示。清除设置不会删笔记。
  - 导出/导入：JSON（`app: BiochemistryOS, kind: notes, version: 1`）；导入时每条都过清洗函数（坏的 id 换掉，只收 PNG/JPEG/GIF/WebP 的 data URL，标题按纯文本显示），同一条只用较新的版本替换。
  - 窗口窄于 540 px 时（含手机）变成“列表 ↔ 单条”两屏，带返回按钮（容器查询）。
  - 搜索（⌘K）能找到笔记；README 的应用列表和搜索说明已更新。
- 我的判断：
  - 笔记只存本机，不做同步：网页是静态 Pages，没有后端，也不该把用户内容上传到任何地方。
  - Glu 在图上画了 16 次，钉在 Glu 上的笔记会出现 16 个小标记；判断为可接受（每处都能看到）。
  - 拖到地图上的图片总是新建笔记，不并入正在打开的图片笔记（开始时会并进去，测试时发现后改掉）。

### 2. 现在真实状态
- 门禁：`python3 tools/build.py --check --require-complete all` 最后一行 `OK`（21:47 EST，提交 f782b69 前）。
- 线上（21:48 EST 查询）：Pages run 47973839880（head f782b69）success；带 `?v=` 取回的线上 `app.js`、`style.css` 与本地 sha256 前 12 位一致（55220390f752、6f9d6ed80d6c）。d52660c 推送后也做过同样核对。
- 内置浏览器实测（测试副本，127.0.0.1:8768）：
  - 五种笔记都能新建；清单回车拆行、退格并行、进度更新；问答卡正反面实时更新，复习模式能进能出；
  - 刷新后 IndexedDB 里的笔记和地图标记都恢复；
  - 手绘：笔画、撤销、清空、撤销清空；墨迹像素存在；列表缩略图正确；
  - 图片：大 PNG 压成 1600×800 JPEG；第二张进同一条；放大、缩小；拖到 PEP 上新建并钉住；
  - 标记点击打开笔记、详情窗口里的笔记行可打开、钉上/取消钉；删除后通知里可恢复；
  - 导入清洗：坏 id 被换掉，`javascript:` 和 SVG 图片被丢弃，HTML 标题按文字显示；
  - 切换英文、搜索笔记；
  - 375×812：列表 → 单条 → 返回正常，无横向溢出；
  - 控制台：唯一的报错是修复前的 `setPointerCapture`（合成指针事件触发），已用 try/catch 修好，修好后没有新报错。
- 截图核对（headless Chrome 2x）：浅色文字、清单、图片笔记；深色手绘、空白页；520 宽深色手机布局。

### 3. 卡在哪
- 无。

### 4. 还没验证的
- 真实操作：从访达拖文件进来、系统剪贴板粘贴截图、触控板/触屏手绘，都只用合成事件测过。
- Safari 和 Firefox：窗口玻璃、IndexedDB、容器查询都没实际打开看。
- 存很多大图片时 IndexedDB 配额不够的提示（`n_nbFull`）没触发过。
- headless 截图里“复习”和“空白页”两张没进到目标状态（内置浏览器里同样步骤是对的），推测是 headless 的时间预算问题，未深究。
- 窗口玻璃压在复杂地图上时长段文字的可读性，需要人看。

### 5. 要用户定的
- 是否把 GitHub 仓库也改名为 BiochemistryOS（同上一节，仍未定）。

## 2026-12-07 21:17 EST · 液态玻璃、图例精简、项目名 BiochemistryOS（Claude）

### 1. 这次做了什么
- 用户要求（原话）：
  - “留一个状态栏 然后 能不能加入液态玻璃的效果”。我问了两个问题，用户选择“顶部那条栏保留”（菜单栏留着、要看得清）和“只用在控件上”（窗口正文不透明）。
  - “这个项目就叫做BiochemistryOS了”。
  - “左下角那个大表格框也有点臃肿 占了很多地方 但是其实只有一小部分信息有用”。
  - “我觉得还可以允许用户添加笔记 图片什么的 然后 笔记的形式可以很多样”：还没开始做，排在这次之后，原因见第 3 项。
- 提交 0be72b9，改了 `web/app.js`、`web/style.css`、`web/index.html`、`README.md`：
  - 液态玻璃：
    - 范围：Dock、步骤条、图例、菜单、搜索、通知；
    - 质感：浅色半透明底、上亮下暗的反光、内侧高光边、一圈 1px 亮边（左上和右下最亮）；
    - 窗口和菜单栏保持不透明。菜单栏不在地图上方叠放，地图本来就不会延伸到它下面，所以一直看得清。
  - 透镜边缘（只在 Chromium）：
    - 适用：Dock、步骤条和图例的边缘会像透镜一样弯折下面的地图；
    - 做法：`app.js` 按每个控件的尺寸画一张位移图（红、绿两个通道分别是 x、y 方向的偏移；越靠边越大，方向朝外），作为 SVG 滤镜放进 `backdrop-filter`；
    - 尺寸变化时先拉伸旧图，停下 140 ms 后重画。
    - 其他浏览器只有磨砂玻璃（判断依据：`CSS.supports` 加上 UA 里有 `Chrome/`）。
  - 设置里新增“降低透明度”（`prefs.solid`）。开启后，或电脑开着 `prefers-reduced-transparency` 时，根元素加 `.solid`，控件换回不透明的底色，透镜也一并去掉。
  - 图例：
    - 平时只显示一行符号说明（主要代谢物、辅因子、关键酶、激活、抑制）和一个“通路 n”按钮；
    - 通路和区室的颜色点按钮后向上展开，展开状态记在 `prefs.legendOpen`；
    - 收起时，如果有正在高亮的通路，它的标签仍留在这一行里，可以直接点掉。
  - 改名：
    - 界面里的“生化 OS”和“BioChem OS”统一改成 BiochemistryOS（菜单栏、开机画面、关于本机、设置、欢迎通知）；
    - 网页标题改为 “BiochemistryOS · 代谢网络…”；
    - README 标题和界面说明也已更新。
- 提交 5a9d114：`report/report.src.md` 的标题加上 “BiochemistryOS: ”（我的判断：项目既然定了名字，报告标题就带上它）。
- 我的判断：
  - 玻璃分三档：
    - 清透（Dock，底色不透明度 0.26，模糊 1.5px）；
    - 带文字的（步骤条和图例，0.68，模糊 10px）；
    - 磨砂（菜单、搜索、通知，0.8，模糊 24px）。
  - 透镜选“向外取样”：边缘显示的是控件外面紧挨着的地图，被压扁后折进来，这样最像液态玻璃。原型对比见 scratchpad，未保留。
  - 步骤条按钮的底色从不透明灰改成半透明的 `--fill-2`。
  - GitHub 仓库名 `biochem-metabolic-network` 没改：改名会让 Pages 网址变掉，而且旧网址不会自动跳转。

### 2. 现在真实状态
- 门禁：`python3 tools/build.py --check --require-complete all` 最后一行是 `OK`（21:14 EST）。`tools/report.py --no-build` 也能正常写出 `dist/report/report.md`，但成员信息未填、有 6 处 TODO，这两点和这次改动无关。
- 线上（21:16 EST 查询）：
  - Pages run 47969425850（head 5a9d114）结果 success；
  - 线上 `<title>` 是 BiochemistryOS；
  - `style.css?v=982b890fc5` 和 `app.js?v=15c52650eb` 与本地文件的 sha256 前 10 位一致。
- 在内置浏览器里实测（1440×900 模拟）：
  - 三个透镜滤镜的尺寸随元素变化：Dock 347×56，图例展开、收起时高度 33 → 163 → 56，滤镜也跟着变；
  - “降低透明度”打开时，Dock 的底色是不透明的 #f7f7f8，`backdrop-filter` 为 none；关上后透镜立刻恢复，偏好已写入 localStorage；
  - 375×812 下没有横向溢出，图例 351×54（原来三四行），Dock 是不透明的底栏；
  - 控制台无错误。
- 截图核对（headless Chrome 2x）：浅色和深色的全图、生长，前往菜单，系统设置（深色），图例展开（中文、英文）。另用一个独立测试页（真实 `style.css` 加上从 `app.js` 原样截取的透镜代码，背景是地图截图）确认 Dock 边缘确实把地图弯折、压扁。

### 3. 卡在哪
- 笔记功能（用户 21:0x 提出）还没开始。原因：它要改 `web/app.js` 和 `web/style.css`，和这次的玻璃改动是同两个文件，所以等这次提交以后再做。下一步：设计笔记应用（形式和存储方式），然后实现。

### 4. 还没验证的
- 真实页面里，Dock 底下压着地图时的透镜效果没有直接截到图：适配视野时会给 Dock 留出位置，headless 里合成的滚轮和按键事件又没让地图移过去。只在独立测试页里验证了效果。
- 平移地图时，三个带透镜的控件会不会让帧率下降，没有测。
- Safari 和 Firefox 里只应该是磨砂玻璃，没实际打开看。
- 深色模式下玻璃的观感，需要人看。

### 5. 要用户定的
- 是否把 GitHub 仓库也改名为 BiochemistryOS（会让 Pages 网址变化，已经发给同学的链接会失效）。

## 2026-12-07 20:41 EST · 界面改成“专业工具”风格，图标重画（Claude）

### 1. 这次做了什么
- 用户决定：
  - “A 吧，然后图标也一起重画”（三个方向见 `资料/设计参考/12-07 成熟风格/说明.md`）；
  - “直接推送即可”。
- 提交 18e98a5，只改了 `web/style.css` 和 `web/app.js`：
  - 外壳：
    - 窗口、菜单、Dock 和浮动面板改成不透明的中性色；
    - 关掉玻璃模糊（`--blur: none`）和彩色壁纸（`--wall: none`）；
    - 用细边线代替大阴影；
    - 圆角收小：窗口 10px、菜单 9px、控件 6px、Dock 14px。
  - 图标：
    - 一套 24×24 线条图标，用 currentColor，放在中性底块上；
    - 当前应用反色显示；
    - 新增 `--tile*` 变量，深色模式有对应的值。
  - 删除所有彩色渐变的 `.ic.*` 规则，包括另一工作线在 914c40c 新加的 stage、settings、files、help、page、viewer 等。这些图标也换成同一套线条：设置是齿轮，文件是文件夹，帮助是带问号的圆，网页是窗口。
  - 地图和数据的配色没动。
- 我的判断：
  - 外壳不再有自己的颜色，颜色只留给地图数据和一个系统强调色（#007aff）。
  - 菜单和搜索里，高亮行的图标底块改成半透明白，免得蓝底上再叠一块白。
- 推送：push 18e98a5 时，另一工作线已在本地提交、尚未推送的 914c40c 和 d931121（操作系统元素、报告 3.10 节）一并推上去了。下面那节写的“只在本地，未推送”已不再成立。

### 2. 现在真实状态
- 门禁：`python3 tools/build.py --check --require-complete all` 最后一行是 `OK`（20:37 EST）。
- 线上：
  - Pages run 47964263365（head 18e98a5）结果 success；
  - 线上 index.html 引用 `style.css?v=a2374ea7e1` 和 `app.js?v=b7938d1ec0`，与本地文件 sha256 的前 10 位一致（20:39 EST 查询）。
- 截图核对（headless Chrome 2x，1440×900，本机测试副本），没发现错位或看不清的地方：
  - 浅色：生长、全图、检验三个视图，前往菜单，标志菜单，搜索，系统设置；
  - 深色：生长视图和前往菜单。
- 手机：内置浏览器 375×812 下 `scrollWidth` 为 375，没有横向溢出；控制台无错误。headless 截图在 390 宽时右侧被裁，原因是 Chrome 的最小窗口宽度，页面本身没问题，已用内置浏览器复核。

### 3. 卡在哪
- 无。

### 4. 还没验证的
- Safari 和 Firefox 的观感。
- 深色模式下 Dock 里的当前应用是白底黑图标，是否协调需要有人看过。
- 图标辨识度目前只有我看过。示踪（六边形加星点）和全图（折叠地图）能否一眼认出，需要组员反馈。
- 单文件版 `dist/` 这次没有打开看，只跑了门禁。

### 5. 要用户定的
- 无。

## 2026-12-07 20:36 EST · 桌面补齐操作系统元素；报告加“细胞像操作系统”一节（Claude）

### 1. 这次做了什么
- 用户原话：
  - “一个操作系统都需要有哪些元素 / 我们的这个BIochemistry操作系统都具备吗”；
  - 看过对照后：“全部补上 / 我觉得似乎不是很难”。
  - 对我提的报告写法（细胞像操作系统：调控≈调度，ATP 和 NADH≈共享资源，区室和转运≈隔离和权限，组织切换≈不同机器的配置；网页不改）回复“我觉得可以这样”。
- 网页（用户要求；提交 914c40c，只在本地，未推送）只改了 `web/app.js`、`web/index.html`、`web/style.css`：
  - 帮助菜单：入门说明和快捷键表；所有菜单都能用键盘操作。
  - 通知：横幅出现在右上角；点时钟打开通知中心，保留最近 30 条。
  - 右键菜单：
    - 范围：地图上的代谢物和反应、窗口里的标签、桌面、Dock 图标、窗口标题栏；
    - 可以复制名称、反应式、分子式、EC 编号和链接；
    - 没有选中文字时按 ⌘C，复制当前选中的对象。
  - 文件应用：
    - 数据按数据文件分成文件夹；
    - 双击一项，在它所属的应用里打开；
    - 也可以把它拖到地图或 Dock 图标上。
  - 设置应用：外观（浅色、深色或自动）、语言、Dock 放大、减少动效、开机画面、重排窗口、清除本机保存的状态。
  - 网页窗口：组员页面在这个窗口里打开，网址带 `page=`。
  - 样式：外壳颜色改成 `:root` 上的变量；深色值写在 `:root[data-theme="dark"]` 里；地图颜色在 JS 里重新计算（`paintScene`）。
- 我的判断（会影响结果的选择）：
  - 默认主题是浅色，不是“自动”。原因：现有截图和地图配色都是按浅色核对的，深色是这次新加的。
  - 快捷键：`?` 打开快捷键表，`,` 打开设置，`6` 打开文件（1–5 已占用）。
  - 欢迎通知每个浏览器会话只出现一次（sessionStorage `mn-welcomed`）。
  - 网页窗口的 iframe 不加 sandbox。组员页面是同源的自有内容，需要运行脚本；关闭窗口的判断也要读取框架的地址。
  - 组员页面里的“返回代谢网络”链接：框架离开该页面所在目录时，关闭网页窗口，不在窗口里再套一层桌面。之所以按目录判断，是因为两种部署里这个链接指向的地方不同：开发服务器上是 `/index.html`，单文件版里是一个不存在的 `index.html`。
  - 模块文件夹显示的反应数按去重、去掉隐藏反应后计算。例如 central 显示 40 项，而地图上画了 43 次。这样文件夹上的数字和打开后的行数一致。
- 报告 `report/report.src.md`（用户同意的写法）：
  - 3.1 节加一段桌面界面的说明。
  - 新增 3.10 节 “Why a desktop: the cell as an operating system”：
    - 四个对应，每个都写了网络里哪里能看到；
    - 加了一段“比喻在哪里不成立”：细胞没有内核，多数通路的通量控制分散在几个酶上（p. 596，Box 15-1）。
  - 页码和图号都用 `tools/textbook_grep.py` 找到原文，图号也和 `data/textbook_figures.json` 对上。
  - 自查时改掉两处不准确的说法：
    - 不是所有脂肪酸都要经肉碱穿梭进入线粒体，12 个碳及以下的不需要（p. 670）；
    - 甘油-3-磷酸穿梭把电子交给泛醌，并不把 NADH 送进基质（Fig. 19-32）。
- `README.md`：界面说明补上帮助菜单、通知中心、文件、设置、网页窗口、右键菜单和通知。

### 2. 现在真实状态
- 校验：
  - 提交 914c40c 前，`python3 tools/build.py --check --require-complete all` 最后一行是 `OK`（20:31 EST）。
  - `python3 tools/build.py --single` 写出 `dist/metabolic-network.html`（1110 KB）。用临时的本地 http 服务打开，网页窗口和返回链接都正常。
  - `python3 tools/report.py` 写出 `dist/report/report.md`（8797 词），里面有新的 3.10 节；提示的 TODO 都是原来就有的。
- 浏览器实测：内置浏览器，地址 http://127.0.0.1:8765，1024×768 和 375×812 两种尺寸。
  - 文件：
    - 在筛选框里输入时焦点不丢；
    - ↑↓ 选择、回车打开都正常；
    - 文件夹上的数字和打开后的行数一致。
  - 拖放（用合成的 DragEvent，没有用真实鼠标拖）：
    - 代谢物拖到“示踪”图标：示踪 6-PG 的全部碳；
    - 生长步骤拖到地图：进入生长第 2 步；
    - 纯文字拖到地图：打开搜索框，框里是这段文字。
  - 网页窗口：
    - 从网址里的 `page=` 恢复；
    - 返回链接关闭窗口，开发服务器和单文件版都试过。
  - 通知中心：
    - 打开时收起横幅；
    - 全部清除后焦点留在面板里；
    - Esc 关闭后焦点回到时钟。
  - 右键菜单：
    - 窗口里的反应标签、桌面空白处、Dock 图标、标题栏，菜单都能弹出；
    - 地图上代谢物的“从这里开始示踪”能进入 G6P 的示踪。
  - 手机宽度：没有横向滚动；文件应用的侧栏变成横排。
  - 控制台没有报错。
  - 深色模式、帮助菜单的键盘操作和复制提示，在本会话前半段测过，这次改动后没有重测。
- 并发：功能规划会话（“生化大作业功能规划”）收到 914c40c 后开始改 `web/style.css`，做风格方向 A。这次的文档提交不含 `web/`。

### 3. 卡在哪
- 无。

### 4. 还没验证的
- 真实鼠标拖放没测，只用了合成事件；Safari 和 Firefox 也没测。
- 用 file:// 打开单文件时，复制能不能用。剪贴板 API 要求安全上下文，代码会回退到 execCommand，但这条路径没测。
- 深色模式下，组员页面（iframe 里）仍是浅色，因为那是组员自己的页面，没有改。
- 手机宽度下时钟是隐藏的，所以手机上打不开通知中心；横幅照常出现。
- 屏幕阅读器没有实测，只加了 aria 属性和焦点样式。
- 风格方向 A 改完 `style.css` 后，需要核对深色变量块是否还和浅色值相配。
- 报告 3.10 节要有组员对照教材再看一遍：它是 AI 起草的生化内容，按项目规则须人工核对。

### 5. 要用户定的
- 是否推送 914c40c 和这次的文档提交。推送后 Pages 会发布新界面；功能规划会话正在改的 `style.css` 还没提交。

## 2026-12-07 20:18 EST · 网站显示不对的原因；界面成熟化的三个方向（Claude）

### 1. 这次做了什么
- 用户原话：
  - “我怎么网站上显示的不太对 然后最新的logo也没看到”；
  - 中途：“下面的4个logo也需要优化一下”；
  - 中途：“主要是 现在的UI太幼稚了 你能理解吗 不够成熟 你可以去看看其他的OS 参考一下 包括这种概念的OS也可以 现在这个太AI了”。
- 网站显示不对：
  - 我的判断，原因：GitHub Pages 每个文件单独缓存 10 分钟（`cache-control: max-age=600`），刚发布后浏览器可能拿到新的 `index.html` 和旧的 `app.js`/`style.css`，页面就乱了。
  - 证据：20:07 EST 在用户的 Chrome 里新开标签页打开线上地址，新界面和新标志都正常显示，各文件都是从网络取的新版本。用户当时看到的画面我没看到，所以这个原因没有直接证实。
  - 提交 `99bdce8`（未推送）：
    - 新增 `tools/stamp_assets.py`：给发布目录里每个页面引用的本地 css/js 加 `?v=<内容哈希前 10 位>`；
    - `.github/workflows/pages.yml` 组装 `_site` 后运行它；
    - `README.md` 在线版一节加一句说明。
  - `web/index.html` 本身不加版本号：`build.py --single` 要找原样的引用。
- 四个 Dock 图标：画了两轮候选（草图在会话临时目录，没进项目）。用户随后指出整体太幼稚，所以没有改 `web/`。
- 界面成熟化：查了 Mercury OS、Nothing OS、macOS Tahoe 的批评和“AI 味界面”的讨论，做了三个方向的覆盖样式，在已提交版本的副本上截图：
  - A 专业工具；
  - B 纸面；
  - C 仪器。
  - 文件、参考链接和每个方向的要点见 `资料/设计参考/12-07 成熟风格/说明.md`。截图不进 Git。
- 并发：会话“操作系统必需元素”正在改 `web/app.js` 和 `web/index.html`（帮助菜单、通知、右键菜单、设置和深色模式、文件应用、网页窗口），尚未提交。
  - 已互发消息约定：
    - 各自只暂存自己的改动块，按路径提交；
    - 它不动四个图标的行，我在用户选定方向前不改 `web/`。

### 2. 现在真实状态
- 本地领先 `origin/main` 1 个提交（`99bdce8`）。线上仍是 `6804736` 的版本，没有加版本号。
- 版本号的本地测试（20:11 EST）：
  - 用已提交文件组装的发布目录，运行 `stamp_assets.py` 后在 127.0.0.1:8766 打开；
  - 主页面请求 `style.css?v=1e89999fdf`、`app.js?v=f45efe58e9` 等，没有控制台错误；
  - 独立页面 `extras/glucose-model/` 的 5 个 css/js 都带版本号，返回 200；
  - 单文件版不受影响。
- 门禁 `OK`（20:11 EST）。

### 3. 卡在哪
- 等用户选方向，才能动 `web/style.css`。正式改动要等“操作系统必需元素”提交之后，或先和它约好各自改哪几块。

### 4. 还没验证的
- 网站显示不对的原因没有直接证实。如果用户强制刷新（⌘⇧R）后还不对，需要用户的截图。
- `pages.yml` 的新步骤只在本机模拟过，还没在 GitHub Actions 上跑过。
- 三个方向只截了生长第 3 步一种画面；菜单、搜索、手机宽度和其他应用都没看。

### 5. 要用户定的
- 选 A、B、C 中的哪个方向，或者组合。
- 是否推送 `99bdce8`（版本号修复）。

## 2026-12-07 20:01 EST · 推送界面改版和新标志（Claude）

### 1. 这次做了什么
- 用户决定（原话）：“可以 推送”。
- 推送 `36be6fa..6804736` 到 `origin/main`，共 4 个提交：`164a607`（macOS 风格界面）、`a65f2ad`（其记录）、`87bf0d9`（新标志）、`6804736`（其记录）。
- 推送前门禁最后一行 `OK`（20:00 EST）。没有改代码。

### 2. 现在真实状态
- GitHub Actions 对 `6804736` 两个工作流都成功：`pages` 47958697573，`check` 47958697532（20:00 EST 查询）。
- 线上文件和本地对比（20:01 EST，`curl` 后取 SHA-256）：
  - `index.html`、`app.js`、`style.css` 完全一致；
  - `data.js` 和 `metabolic-network.html` 哈希不同。逐项比较后，只有 `build.generated` 构建时间不同；单文件版里数据以外的 HTML/CSS/JS 完全一致。
- 我的判断：两处哈希差异不影响内容。另外 CI 用 Python 3.12、本机是 3.9，`data.js` 里个别字典的键顺序也不同，解析后相同。
- 网页：https://siyuanj.github.io/biochem-metabolic-network/ 已是新界面和新标志。

### 3. 卡在哪
- 无。

### 4. 还没验证的
- 线上页面只比了文件哈希，没在浏览器里重新打开线上地址看。
- Safari、Firefox、Safari 标签页图标没测（同 18:04、18:30 两节）。

### 5. 要用户定的
- 无。

## 2026-12-07 18:30 EST · 换标志（Claude）

### 1. 这次做了什么
- 用户要求（原话）：“logo台丑了”。
- 提交 `87bf0d9`，改了 2 个文件：
  - `web/style.css`：`.logo-mark` 原来是 CSS 画的彩色圆环，改成内嵌的 SVG 图形：四条弧线代表糖、脂、氨基酸、核苷酸，汇到中间的枢纽。
    - 菜单栏和开机画面用单色图形，靠 `mask` 着色；
    - 标志菜单里是深灰圆角方块上的彩色版。
  - `web/index.html`：加了同样图案的网页标签图标（favicon）。
- 我的判断：
  - 先画了 6 个候选（循环箭头、分子环、四路汇合、叶脉、枢纽等），在 16px 菜单栏、圆角方块和黑底开机画面三种尺寸下比较；
  - 分子环在 16px 下像设置齿轮，枢纽像 ⌘ 键，叶脉太挤，所以选四路汇合；
  - 候选对比图在 `资料/设计参考/12-07 Mac风格/logo-candidates-*.png`，最终效果在 `logo-final.png`，都不进 Git。

### 2. 现在真实状态
- 门禁最后一行 `OK`（18:29 EST）；`build.py --single` 已重写单文件版。
- 本机浏览器里核对过：菜单栏标志 15px，用 `mask`；标志菜单能打开；开机画面是白色标志。
- 本地领先 `origin/main` 3 个提交：`164a607`、`a65f2ad`、`87bf0d9`。本节 STATUS 另起一个提交。

### 3. 卡在哪
- 无。

### 4. 还没验证的
- 标签页图标只在 Chrome 里看过；Safari 对 SVG 标签图标的支持没有确认。
- 同上一节：Safari、Firefox 和拖动流畅度没测。

### 5. 要用户定的
- 是否推送到 GitHub 并重新发布网页。
- 标志用哪一个：已用四路汇合；如果想换成别的候选，告诉我。

## 2026-12-07 18:04 EST · 界面改成 macOS 风格（Claude）

### 1. 这次做了什么
- 用户要求（原话）：
  - “然后问希望倪把UI进一步优化一下 希望试MAC都那种高级风格”；
  - 中途追加：“可以用codex的imagegen启发一下”；
  - 中途追加：“你看看gh上有没有相关的skill 网站设计 OS设计等等 作出mac风格的东西”。
- 提交 `164a607`，改了 4 个文件：
  - `web/index.html`：
    - 底部任务栏改成顶部菜单栏，加上浮动 Dock；
    - 开始菜单和显示弹层改成四个菜单：标志、显示、前往、窗口。
  - `web/app.js`：
    - Dock 鼠标悬停时图标放大，上方显示名称；
    - 菜单栏显示当前在最前面的应用；
    - 菜单挂在菜单栏标题下；打开一个菜单后，鼠标移到别的标题会切换过去；
    - “窗口”菜单可以最小化、缩放、关闭和重排窗口，并列出打开的窗口；
    - 红黄绿按钮放在标题栏左侧，后面的窗口按钮变灰；
    - 打开和最小化有动画，减少动态效果时关闭；
    - 窗口、适应窗口和居中都给 Dock 留出 `--dock-res`（84px）。
  - `web/style.css`：
    - 中性灰配色（#f5f5f7 / #1d1d1f / #6e6e73），浅色渐变桌面，毛玻璃材质；
    - 菜单和搜索的高亮用系统蓝 #007aff，地图上的强调色不变；
    - 面板小标题不再全大写加字距。
  - `README.md`：界面描述改为菜单栏和 Dock。
- 参考来源：
  - Codex 生成三张示意图（`codex exec`，模型 `gpt-6.1-terra`），截图、示意图和提示词放在 `资料/设计参考/12-07 Mac风格/`；
  - 读了 GitHub 上 `anthropics/skills` 的 `frontend-design` 和 `ceorkm/macos-design-skill` 的说明文字，没有安装或下载。
- 我的判断：
  - Dock 用悬停放大加名称提示，不在图标下写字（第一张示意图写了字；第三张是放大加提示，更像 Mac）；
  - 不做深色模式：地图的配色要整体重调，留作以后；
  - 参考图片不进 Git（约 6.5 MB），只提交提示词。

### 2. 现在真实状态
- 门禁：提交前在 `164a607` 的工作区运行，最后一行 `OK`（18:03 EST）。
- 浏览器实测（本机预览 127.0.0.1:8765，1440×900）：
  - 四个菜单都能打开，挂在各自标题下；
  - 勾选“分子式”后状态切换，菜单关闭；
  - 鼠标在 Dock 上时图标放大，最大 1.55 倍，离开后复原；
  - 最小化先播动画，再收进 Dock，点 Dock 图标恢复；
  - 窗口底边 804px，Dock 顶边 827px，没有重叠；
  - 选中反应后，详情窗口在左侧，图例让到它右边；
  - 控制台无报错。
- 手机宽度（375×812）：当前窗口变成底部面板，Dock 是最下面一条，“窗口”菜单、缩放和时钟隐藏。
- `python3 tools/build.py --single` 写出的单文件 `dist/metabolic-network.html` 在英文模式下显示新界面。
- 截图：改前 `before-1440.png`，改后 `after-1440.png`，同一目录。
- 未推送：本地领先 `origin/main` 1 个提交（`164a607`），本节 STATUS 另起一个提交。

### 3. 卡在哪
- 无。

### 4. 还没验证的
- Safari 和 Firefox 没测；毛玻璃（`backdrop-filter`）和 `::-webkit-resizer` 在不同浏览器表现可能不同。
- 窗口多时拖动地图的流畅度没有量化测过，毛玻璃会增加绘制开销。
- 案例和示踪模式只看了样式，没有逐个点一遍。
- 没有深色模式。

### 5. 要用户定的
- 是否推送到 GitHub 并重新发布网页。

## 2026-12-07 17:46 EST · 推送报告框架（Claude）

### 1. 这次做了什么
- 用户决定：回答“要现在全部推送吗？”时说“可以”。
- 推送 `git push origin main`（22:45 UTC，`4ddad67..b9ef62e`），含报告框架的 `61d5888`、`37435bc`，以及另一工作线记录推送情况的 `b9ef62e`。推送前门禁最后一行 `OK`。
- 更正：13:42 一节第 2、5 项说推送会连带 `7eb2a86`、`4ddad67`，推送时已不成立（另一工作线已于 22:39 UTC 推送这两个提交，见 17:40 一节）。
- 用户问“我的部分还有哪些没做完”：按 [12-07 分工](12-07%20分工.md) 核对，siyuanj 名下的功能项都已完成，剩下的都是报告整合，见第 3 项。没有改代码和数据。

### 2. 现在真实状态
- GitHub Actions（提交 `b9ef62e`）：check 运行 47937390822 success，pages 运行 47937390806 success。
- 线上与本机 SHA-256 前 16 位一致（17:46 EST 用 curl 拉取）：`app.js` 26c59346f4493d66、`style.css` 97a89d82bc983ae4、`index.html` 96d470712f0065a1。
- 线上 `report/report.md` 返回 404，与设计一致：报告不随网页发布。
- 本地 `main` 与 `origin/main` 相同。
- 组员：PR 0 个（17:45 EST `gh pr list`）；issue #10–#14 仍开着。案例 ready 5 个（warburg、g6pd_deficiency、fed_fasting、diabetes、ampk），todo 5 个，都是第二组的。

### 3. 卡在哪
- 合并组员 PR：等 PR（截止 2026-12-12 23:59 北京时间）。合并后重跑 `tools/report.py`，改写报告第 2、5 节的 TODO，并在 4.1 节补模块。
- 姓名和学号：用户在本机填 `report/members.local.json`；gjt 的真名还没有。
- gjt 是否用了 AI：需要用户去问 gjt。
- 下面三项现在就能做，没有阻塞：
  - 图 1、图 2：在本机浏览器截取网页；
  - 4.5、4.6 节：逐句对照教材；
  - 导出：格式定下来后导出 PDF 或 Word。
- 提交网络学堂：最后一步，截止 2026-12-14 23:59（北京时间），需用户明确同意后用 `learn` 提交。

### 4. 还没验证的
- 线上页面这次没有在浏览器里打开看，只比对了三个文件的哈希。
- 13:42 一节第 4 项列的未验证事项不变。

### 5. 要用户定的
- 报告提交格式：PDF 还是 Word；网页是否作为附件。
- 是否先做截图和 4.5、4.6 节的教材核对（已向用户提出）。

## 2026-12-07 17:40 EST · 推送结构式标记（Claude）

### 1. 这次做了什么
- 用户要求（原话）：“Push”，回答“是否推送并重新发布网站”。
- 我的判断：只推送到 `4ddad67`（`git push origin 4ddad67:refs/heads/main`），即标记工作线的 `7eb2a86`、`4ddad67`。报告框架工作线的 `61d5888`、`37435bc` 不在这次批准范围内，仍只在本地。
- 没有改代码和数据。

### 2. 现在真实状态
- 22:39 UTC 推送 `c89cf42..4ddad67`。GitHub Actions：check 运行 47936336231 success，pages 运行 47936336288 success。
- 线上 `data.js`（17:40 EST 用 curl 拉取）：`changes` 含 117 个反应，与本机构建逐反应相同，其余键只差 `build.generated`。线上 `app.js` 含 `MARK_COLOR`。
- 本地 `main` 领先 `origin/main` 2 个提交（`61d5888`、`37435bc`）。下方 13:42 一节第 5 项说“推送会连带 `7eb2a86`、`4ddad67`”，现已不成立：再推送只会带上这两个报告提交。

### 3. 卡在哪
- 无。

### 4. 还没验证的
- 线上页面没有在浏览器里打开看。标记的渲染只在本地验证过（见下方 13:35 一节），线上 `data.js` 的标记、`app.js` 的绘制代码与本机一致。
- `changes` 的键顺序随有无缓存而不同：冷构建每个反应写成 `s, p`，命中缓存写成 `p, s`（缓存文件用 `sort_keys=True`）。网页按键取值，不受影响；`web/data.js` 不进 Git，也不产生提交噪音。若要字节级可复现，可在 `network_marks` 返回前统一排序。

### 5. 要用户定的
- 报告框架的 `61d5888`、`37435bc` 是否推送（见下方 13:42 一节）。

## 2026-12-07 13:42 EST · 最终报告框架（Claude）

### 1. 这次做了什么
- 用户要求：“继续进行”。界面已由另一会话完成并上线，组员还没开 PR，所以按上一节 STATUS 的下一步起草报告框架。
- 本地提交 `61d5888`，含 4 个文件：
  - `report/report.src.md`：报告源文件。
  - `tools/report.py`：生成脚本。
  - `.gitignore`：新增 `report/members.local.json`。
  - `README.md`：仓库结构表加两行。
- 报告按作业要求的五项组织：成员与学号、各人贡献、创新方法、网络说明、AI 使用。另有两个附录：复现命令、数据来源。
- 我的判断：
  - **报告用英文**：课程和作业原文都是英文；网页本身是中英双语。
  - **正文手写，复述网络的部分由脚本生成**：`tools/report.py` 先跑 `build.py`，再读 `web/data.js`，生成以下各节，保证报告与网页说的一致，组员 PR 合并后重跑即可更新：
    - 规模表；
    - 13 个生长步骤；
    - 关键酶与调控表（作业要求 1）；
    - 作用于两个以上反应的调控信号表，先列“既激活又抑制”的（要求 2）；
    - 三条以上通路共用的代谢物（要求 3，不计转运和辅因子）；
    - 案例、示踪实验、能量账。
  - **判据写在脚本里**：信号归并表 `SIGNAL_GROUPS`（例如 “Glucagon (cAMP)” 并入 “Glucagon”）、交汇点阈值 `HUB_MIN_PATHWAYS = 3`、不算通路的 `transport`/`shuttle`。
  - **姓名和学号不进 Git**：从本地的 `report/members.local.json` 读，格式 `{"siyuanj": {"name": "...", "id": "..."}}`；没有时表里显示 `[siyuanj name]` 这样的占位。
  - **报告不随网页发布**：输出在 `dist/report/report.md`，`pages.yml` 不复制它。
  - `--final`：还有 TODO 或缺姓名、学号时返回 1。
- 起草时对照数据改掉的错误：
  - 初稿写“网页注明案例不是模拟”，实际网页没有这句，已删。
  - 初稿把糖异生的简化写反了。实际是“糖酵解可逆步骤反向合并为一步”。
  - 初稿写 EC 编号“全部在 ExPASy 核对”，实际前 50 个反应是凭记忆写的，由 C1 核对，已改为如实说明。
  - 4.5 节的四条规律只引用生成表里有的配对：去掉了“脂肪酸氧化与合成受同一信号相反调控”，改写为丙二酸单酰 CoA 抑制 CAT I。

### 2. 现在真实状态
- 门禁：工作区与 `61d5888` 一致，`python3 tools/build.py --check --require-complete all` 最后一行 `OK`（13:41 EST）。
- `python3 tools/report.py` 写出 `dist/report/report.md`，7,979 词（含表格），最后一行 `OK`。
  - 还有 6 处 TODO：图 1、图 2、两位组员的贡献、补模块后的模块清单、组员的 AI 使用。
  - 8 个姓名或学号字段未填。
  - `--final` 按预期返回 1。
- 脚本自测：
  - 姓名占位能替换；
  - 未知的数字占位和未知的生成块都报错退出；
  - 原子号压缩（C1–C16）正确；
  - 源文件开头的说明注释不进输出。
- 报告里的数字取自本次构建：反应 149（全部注释完整）、代谢物 134（结构式 127）、元素守恒 144、关键酶 27、案例 5/10、示踪预设 15（结论 46 条）、能量账 11/11、课件关键词 26/31、通路清单 32/65。
- **未推送**：本地领先 `origin/main` 3 个提交。其中另一工作线的 `7eb2a86`、`4ddad67` 在它的 STATUS 里列为“是否推送要用户定”；推送我的提交会连带推送它们，所以没有推。

### 3. 卡在哪
- 两位组员的贡献和 AI 使用：要等 PR 和各自的 `docs/ai-log/<用户名>.md`（截止 12-12 23:59 北京时间）。合并后改写第 2、5 节的 TODO，第 4.1 节补模块。
- 姓名和学号：用户在本机建 `report/members.local.json`，四个人的 `name`、`id` 都要；gjt 的真名还没有。
- 图 1、图 2：网页截图还没做，需要在本机浏览器截图后放进报告。
- 导出格式：报告现在是 Markdown；提交前要定 PDF 还是 Word，再做导出。

### 4. 还没验证的
- 4.5 节的四条规律、4.6 节的交汇点说明是 AI 依据生成表和生长步骤文字写的，没有逐句对照教材原文，需要人工核对。
- 生成的调控表直接取自反应注释，其中“调控方式”的归类此前已列为待核对（C2）。
- 报告正文没有在 PDF 或 Word 里排版过；9 列的关键酶表在纸面上可能太宽。
- 报告长度约 8,000 词，大半是生成表。是否压缩、哪些表移到附录，还没定。
- gjt 做原型时是否用了 AI，没有问过；第 5 节目前只写了 siyuanj 的部分。

### 5. 要用户定的
- 是否推送到 GitHub。会同时推送另一工作线的 `7eb2a86`、`4ddad67`，并触发 Pages 重新发布。
- 报告语言（我选了英文）和提交格式（PDF 或 Word；网页是否作为附件）。

## 2026-12-07 13:35 EST · 结构式方程标出变化的原子（Claude）

### 1. 这次做了什么
- 用户要求（原话）：“把变化的基团标出来”，接着上一轮的结构式工作（上一轮汇报里列为未做）。
- 新增 `tools/changes.py`：在画出的底物和产物之间推断原子对应，标出变化的原子。原子算“变化”的条件：
  - 没有对应原子；
  - 成键、断键或键级改变（芳香键与单/双键视为相同）；
  - H 数或电荷改变；
  - 构型翻转（差向异构酶），或双键顺反改变（马来酰乙酰乙酸异构酶）；
  - 来自或去往箭头上辅因子，并且属于本分子中较小的那部分（离去的 PPi、CO₂，酰基辅酶 A 的 S-CoA）。占大部分时不标，例如 UDP-葡萄糖的 UMP 部分来自 UTP。
  - 变化的 P 连同其端位 O 一起标。
- `tools/structures.py`：`parse_smiles` 新增 `dirs`，记录 `/`、`\` 键方向，供顺反判断；原有字段不变。
- `tools/build.py`：调用 `changes.network_marks`，`web/data.js` 新增 `changes`（反应 → 底物/产物 → 原子类 `:1` 标注的 SMILES）；摘要多打印一句标记数。结果按反应缓存在 `.cache/changes.json`（键为代码和输入的哈希）。单个反应算失败只给警告，不让校验失败。
- `web/app.js`：结构式方程里的卡片改用标注过的 SMILES，用 SmilesDrawer 的 `highlight_atoms` 画黄色圆点（`MARK_COLOR = '#ffd84d'`）。有标记时，说明文字追加一句（新增中英键 `structMarks`），并注明对应关系是自动推断的。
- `README.md`、`CONTRIBUTING.md`：补充用法和规则。
- 我的判断（算法取舍）：
  - 先映射碳骨架。每个骨架片段试 24 个种子，各自补全成整套映射，选键变化代价最小的：成键或断键记 1，键级改变记 1/2，C–C 键乘 `CC_WEIGHT = 3`。
  - 代价相同时，比碳氧化态（连 O/N 的键级减 H 数）变化的总量，再比片段大小。
  - 理由：只取最大公共片段时，转醛酶会把 s7p 的 6 碳链对到 f6p 上（错）；C–C 权重为 2 时，转氨酶 ALATA_L 会互换两条碳骨架，代价与正确映射相同（错）。改成现在的规则后，TALA、TKT1、TKT2、ALATA_L 都正确。
  - 箭头上的辅因子参与映射，免得被误判为“凭空出现”，但辅因子本身不画、不标。
  - 以下反应不标：转运、交换、lumped；画出的物种系数大于 3（`MAX_COPIES`，即 KAS8 脂肪酸合酶净反应）；一侧没有结构。
  - `_grow` 改成增量候选表，`_fragments` 用预排序的原子对。输出与改前逐字相同（diff 为空）。全量映射从 8.8 s 降到约 4.7 s。

### 2. 现在真实状态
- 2026-12-07 13:35 EST 本机实测：`python3 tools/build.py --check --require-complete all` 最后一行 `OK`。
  - 摘要：`mass balance verified for 144 reactions; 117 with the changing atoms marked in their structural equation`。
  - 无缓存约 4.4 s，有缓存约 0.1 s。
- 浏览器测试：内置浏览器打开本地 `python3 -m http.server 8766`（测完已关），用脚本逐个打开 117 个有标记的反应。
  - 297 个带标记的结构全部画出，并且都有高亮圆点，无失败。
  - 截图看过 TALA、CSm、DUTPDP、MACACI、RPE、GLUSy。
- 逐个看过 CLI 映射输出（`python3 -I tools/changes.py RID`）的反应：HEX1、GAPD、PGM、ENO、PYK、PDHm、CSm、ACONTm、ICDHxm、AKGDm、SUCOAS1m、SUCD1m、FBA、PGI、RPE、MMEm、NADH2_u10m、TALA、TKT1、TKT2、ALATA_L、CBPS、PEPCK、GMPS2、MACACI、DUTPDP。
- 已本地提交 `7eb2a86`（代码、文档一起），未推送。

### 3. 卡在哪
- 无阻塞。

### 4. 还没验证的
- 其余约 90 个反应只看了每个分子的标记数，没有逐个按化学核对。优先看 34HPPOR、HGNTOR（加氧酶重排）、MMMm（碳骨架重排）、PGI/RPI 这类开环反应、ME2、C160CPT1/2（肉碱部分整体被标，因为它来自箭头上的肉碱）。
- 映射是启发式，O 原子的来源可能与机理不符，例如 GMPS2 里 XMP 的 O 被对到 Glu。画出分子上的标记不受影响，但 `describe` 打印的“去向”不能当机理用。
- SmilesDrawer 不按 `/`、`\` 画顺反，马来酰乙酰乙酸看上去是反式。标记本身正确（只标双键两端的 C）。
- 线上 GitHub Pages 未验证（未推送）。

### 5. 要用户定的
- 是否推送到 GitHub（会触发 Pages 重新发布）。

## 2026-12-07 11:54 EST · 界面改成桌面系统（Claude）

### 1. 这次做了什么
- 用户要求（原话）：
  - 第一次：“优化一下UI 我希望这个像一个生化操作系统一样”，并在选项里选了“桌面式（推荐）”。
  - 看过第一版后（语音转写，节选）：“现在有点那种感觉了，但并不是一个操作系统……你负责搭建一个整体的操作逻辑和这种框架架构……下面放一个任务栏……不需要有很多应用可以合并一些功能相似的……中间的操作是那个图”。完整原话见 `docs/ai-log/siyuanj.md`。
- 第一版（顶部菜单栏、左侧程序坞、单个信息窗口、底部状态栏）没有提交，被第二版整体替换。
- 提交：`affc338`（`web/index.html`、`web/style.css`、`web/app.js`、`README.md`），`a7e9213`（`web/style.css`，步骤条排版）。
- 用户决定：底部放任务栏；应用要少，功能相近的合并；地图是中间的工作区。
- 我的判断（框架设计）：
  - **布局**：只有底部一条任务栏。左边是开始按钮和搜索，中间是应用，右边是显示开关、缩放、语言、时钟。顶部菜单栏和左侧栏都去掉。
  - **六个应用**（原来九个入口）：生长、全图、检验、示踪、资料、详情。
    - 能量账、组织、词根并入“全图”，成为页签。
    - 课件覆盖、独立页面、关于本机并入“资料”。
    - “详情”在选中代谢物或反应时才出现。
  - **场景应用规则**：生长、全图、检验、示踪决定地图显示什么，同一时间只有一个在前。关掉在前的那个，地图回到整张网络（`mode=atlas`，没有窗口）。
  - **窗口**：可拖动、缩放、最小化、最大化、关闭；点任务栏上已在最前的应用会把它最小化。用户摆过的位置存在浏览器 localStorage 的 `mn-wins`；“整理窗口”恢复默认位置。
  - **地图让位**：适应屏幕、定位选中项、缩放都以没被两侧窗口遮住的区域为准；步骤条和图例也摆在这个区域里。
  - **开始菜单**：全部应用、关于本机、整理窗口、切换语言、重新启动（重放开机画面）。
  - **搜索**（⌘K 或 /）：代谢物、酶、案例、示踪实验、能量账、应用和页签、设置。
  - **窄屏**（900 px 以下）：最前面的窗口变成地图下方的一块面板，任务栏只留图标。
  - 数字键 1–5 打开前五个应用。
- 代码结构的变化（结构式工作线需要知道）：
  - `#panel` 不存在了。每个窗口里有一个 `.panel`；`style.css` 里 159 处 `#panel` 选择器改成了 `.panel`；`app.js` 里不再有 `$('#panel')` 和 `renderPanel()`。
  - 新入口：`renderShell()`（由 `update()` 调用）、`openApp(id)`、`openTab(app, key)`、`winAction(id, act)`。窗口内容由 `APP_VIEWS` 里的函数返回 HTML 字符串，内容没变就不重画。
  - 网址参数新增 `tab=`（全图页签）和 `lib=`（资料页签）。
- README“当前做法”一节按新界面改了措辞。

### 2. 现在真实状态
- 门禁：两次提交前都在导出副本（只含提交内容，不含另一工作线未提交的文件）上运行 `python3 tools/build.py --check --require-complete all`，最后一行 `OK`；`--single` 写出 997 KB 的单文件，里面没有外部脚本或样式表链接；`node --check web/app.js` 通过。
- 浏览器（内置浏览器，本机 8765 端口）：
  - 1440×900：
    - 生长第 3 步，窗口在右；选中柠檬酸合酶后“详情”在左，结构式 7 张都画出来，地图居中在两个窗口之间，步骤条中心与空闲区域中心都是 x=710。
    - 开始菜单（中、英）、搜索“糖原”出 4 条结果、数字键 5 和 3 都试过。
    - 任务栏标记正确：运行中是灰点，当前场景是橙色短条，最前面的窗口是白底。
    - 拖动后位置写入 `mn-wins`；最大化再还原，尺寸不变；关掉“检验”后回到空桌面。
  - 15 个脚本流程（开应用、切页签、点能量账卡片、选中、原子标记进示踪、最小化与恢复、逐个关闭、整理窗口等）结果都与设计一致。
  - 1100×720：“详情”叠在场景窗口上方，任务栏只显示最前面应用的名字。
  - 375×812：没有横向溢出（scrollWidth 375）；步骤条两行，占 x=12–363；示踪步骤条同样两行。
  - 各尺寸下控制台都没有报错。
- CI：`affc338` 的 check 47871476005、pages 47871476066，`a7e9213` 的 check 47871991794、pages 47871991729，均为 success。
- 线上（11:54 EST 查询）：`app.js` 和 `style.css` 的 SHA-256 与本地相同（前 16 位 `50e4c3337d8b2b09`、`97a89d82bc983ae4`）；单文件版返回 200，1,021,853 字节。`affc338` 发布后在浏览器里打开过线上单文件版和 `index.html`：6 个应用，没有外部脚本，没有报错。
- 工作区里另一条工作线的 `tools/structures.py`（已修改）和 `tools/changes.py`（未跟踪）没有动，也没有提交。

### 3. 卡在哪
- 无阻塞。
- 下一步：用户试用框架后提意见，再调整各应用内部的排版。归我的剩余工作不变：合并组员 PR、写最终报告。

### 4. 还没验证的
- 只在内置浏览器（Chromium）里测过，Safari 和 Firefox 没测。窗口缩放靠 CSS 的 `resize: both`，毛玻璃靠 `backdrop-filter`。
- 真机触屏没测。手机宽度是用模拟视口加鼠标点击测的。
- 901–1279 px 之间只测了 1100×720。这个宽度下“详情”会遮住场景窗口的一部分。
- 键盘和读屏可达性没查：窗口之间的焦点顺序、窗口按钮的读屏名称。
- `a7e9213` 发布后只核对了线上文件的哈希，没有再在浏览器里打开线上页面；本机用同一份文件测过三个宽度。
- 缩放读数是相对“整张图适应屏幕”的倍数，选中单个反应时会显示 900% 左右。数值正确，观感是否合适没有问过用户。
- 组员按 CONTRIBUTING 加内容不受影响，这一点只由门禁通过推断，没有拿他们的分支实际合并过（两人都还没有开 PR）。

### 5. 要用户定的
- 无。

## 2026-12-07 10:51 EST · D1 血糖模型独立页（Claude）

### 1. 这次做了什么
- 用户要求（原话）：“ok 先做D1”。
- `4a750b7`：新增 `extras/glucose-model/`，共 15 个文件。
  - 来源：gjt 的原型 deliverables-en，取自用户 Slack 转来的 `deliverables-en.zip`（SHA-256 `4f53269b…80f0`，压缩包内文件日期 2026-11-13），在 scratchpad 的新目录里解压后复制。
  - 原样复制 `index.html`、`css/`、`js/`、`assets/`、两份 README 和 `docs/parameter-sources.xlsx`；按任务清单不放 `docs/design-notes.docx`。除 `index.html` 外，各文件与压缩包内文件 SHA-256 一致。
  - `index.html` 只在 `<body>` 后加了一条横幅：任务清单要求的中英文“示意模型”说明，加上“原型 / Prototype: gjt”和返回主图的链接 `../../index.html`（署名和返回链接是我的判断）。
  - `extra.json`：`author` 为 gjt，`case` 为 `fed_fasting`。
  - 原型 README 第 7 节“已知简化与局限”保留在两份 README 里。
- 发布前审查（我的判断：页面会公开发布）：原型的 HTML、JS、CSS 里没有外部网址（只有 SVG 命名空间），没有 fetch、XHR、WebSocket、eval 或本地存储；`innerHTML` 只写模型内部数值和固定酶名，搜索结果用文本节点；没有个人信息。
- 任务清单和分工文档里 D1 标为已完成。

### 2. 现在真实状态
- 门禁：在“HEAD `4477459` + `extras/`”的导出副本上运行，最后一行 `OK`，standalone pages under extras/: 1；`--single` 构建把页面复制到了 `dist/extras/glucose-model/`。
- 浏览器（导出副本用 `serve.py` 开在 8766 端口）：
  - 1440×900：三栏布局完整，页脚底边等于视口高度 900，没有溢出。血糖 3.0、5.0、8.0、12.0 mM 时净肝糖输出为 +0.58、+0.50、+0.35、+0.24，场景标签随之变化；敲除 GK 有结果；控制台没有报错；返回链接返回 200。
  - 全图概览和 `fed_fasting` 案例里都出现入口，显示“作者 gjt”，在新标签页打开。
- CI：check 47857858933、pages 47857858842 均为 success。线上 `extras/glucose-model/index.html` 返回 200 且含横幅，线上 `data.js` 含 `glucose-model`（10:48 EST 前后查询）。
- 结构式工作线在我推送后提交了 `00ed897`、`f97b35d`。本节基于 `f97b35d` 重新读取后写入。

### 3. 卡在哪
- 无阻塞。
- 归我的剩余工作：合并组员 PR、写最终报告。下一步：起草报告框架；报告需要 gjt 的真名，以及他做原型时是否用了 AI。

### 4. 还没验证的
- 这份原型是不是微信群里的最新版本（同上一节）。
- 手机宽度（375 px）下原型自带的布局会重叠：信息面板压在通路图上。去掉横幅后同样重叠，属于原型本身，没有改。
- 模型数值没有对照教材：血糖 12 mM 时净肝糖输出仍为正（+0.24），和“高血糖时肝摄取葡萄糖”的定性预期不完全一致。横幅已注明是示意模型；要不要另加说明，需要 gjt 或人工判断。
- 单文件版 `dist/metabolic-network.html` 旁边的 `extras/` 里，返回链接 `../../index.html` 指向不存在的 `dist/index.html`；线上站点不受影响。

### 5. 要用户定的
- 无。

## 2026-12-07 10:50 EST · 结构式（Claude）

### 1. 这次做了什么
- 用户要求（原话）：“然后 我说的分子式 其实是分子结构式”；确认方案时说“可以，保留分子式，开始吧”。之前做的“分子式”只给元素组成，这次补上结构式，分子式保持原样。
- 提交 `00ed897`：
  - `tools/structures.py`（新）：
    - `fetch` 从 BiGG 取 ChEBI 链接，再沿 ChEBI 的“共轭酸/碱”“互变异构体”关系最多走 3 步，取分子式与模型带电形式**完全一致**的条目，写入 `chebi`、`smiles`。原因：BiGG 常常只链接中性酸，例如 G6P、NADH。
    - `check` 自己从 SMILES 算分子式，包括隐式氢和芳香环。
  - `data/metabolites.json`：127/134 个代谢物有结构式。7 个没有的写了 `structure_note`：铁氧还蛋白 ×2、细胞色素 c ×2、硫氧还蛋白 ×2、糖原。原有字段一个没改（与 HEAD 逐字段比较）。
  - `tools/build.py`：
    - 每个 SMILES 推出的分子式必须与 `formula` 完全相同；
    - `smiles` 必须带 `chebi` 来源；手写的要有 `smiles_note`；
    - 酰基辅酶 A 的简写形式由脚本生成，并核对“简写 + CoA − SH = 原分子式”；
    - `--single` 把绘图库内联进单文件。
  - 网页：
    - 代谢物面板画结构式。辅因子收在“显示结构式”里；酰基辅酶 A 画成 R–CO–S-CoA，另附完整结构。
    - 反应面板新增“结构式方程”：主代谢物画结构，辅因子写在箭头上下，点结构跳到代谢物。
    - 悬停提示附小图。
  - `web/vendor/smiles-drawer.min.js`：SmilesDrawer 2.1.7（MIT），SHA-256 见 `web/vendor/README.md`。放在本地是为了离线可用；`pages.yml` 一并发布 `vendor/`。
  - README、CONTRIBUTING 第 3 步写明给新代谢物取结构式的方法。
- 我的判断：
  - **选择规则**：分子式完全相同。若有并列，依次优先两性离子（教材在 pH 7 把氨基酸画成两性离子）、带立体化学的条目、与 BiGG 同名的条目。
  - **手工指定的条目**：
    - G1P 指定为 α-D-葡萄糖-1-磷酸（`CHEBI:58601`），UDP-葡萄糖指定为 α 型（`CHEBI:58885`）；
    - 核糖-5-磷酸指定为 `CHEBI:78346`，棕榈酰肉碱为 `CHEBI:17490`；BiGG 对这两个没有可用的链接；
    - 异柠檬酸指定为 D-苏式（`CHEBI:15562`），腺苷酸琥珀酸为 `CHEBI:760777`，HMG-CoA 为 (3S) 型（`CHEBI:43074`）；
    - FAD(2−) 没有对应的 ChEBI 条目，由 FAD(3−)（`CHEBI:57692`）在 N3 补回质子得到，标为 `manual` 并附说明。
  - **修补 ChEBI 的 SMILES**：ChEBI 的 SMILES 漏写了环上紧挨 C=O 的 N–H，涉及尿嘧啶 N3、鸟嘌呤/次黄嘌呤 N1、黄嘌呤、乳清酸、蝶呤 N3，共 20 个条目差 1–2 个氢。规则只在“无取代基、紧邻环上 C=O 的芳香 N”上补 `[nH]`，补后分子式必须完全一致才采用，并自动写入 `smiles_note`。
  - **CoA 简写**：反应面板和提示里把酰基辅酶 A 简写为 R–CO–S-CoA（教材写法）；β-氧化等反应画全 CoA 时，变化的酰基部分看不清。

### 2. 现在真实状态
- `python3 tools/build.py --check --require-complete all`（10:46 EST，`00ed897` 的内容）最后一行 `OK`。摘要新增“metabolites 134 (127 with structural formulas)”，其他数字与上一节相同。
- `python3 tools/structures.py check`：127/134 有结构式，0 个问题。
- 解析器自检：缓存里 1072 个 ChEBI 条目中，885 个由 SMILES 算出的分子式与 ChEBI 自己的分子式字段一致。不一致的 187 个原因如下：
  - 170 个是上面说的漏写 N–H，修补规则都能补上；
  - 5 个是氧化态 FAD/黄素，N1 和 N3 都符合规则，脚本不能自动判断，FAD 已手工处理；
  - 其余是同位素标记或用点号分开写的分子式，解析器有意不计。
- 结构核对（我逐个看了 127 个所选条目的 ChEBI 名称）：
  - L-氨基酸为两性离子；
  - (S)-乳酸、(S)-苹果酸、(R)-β-羟丁酸、(R)-肉碱、(R)-甲羟戊酸、R/S 甲基丙二酰 CoA 与模型编号一致；
  - F6P 为 β-D-呋喃果糖；磷酸为 HPO₄²⁻，焦磷酸为 HP₂O₇³⁻，ATP 为 ATP⁴⁻。
- 浏览器（内置浏览器，本机 8765 端口已在运行的 `tools/serve.py`，1024×768，另测 375×812）：
  - 149 个反应面板逐个打开：128 个有结构式方程，其余是转运或交换反应；
  - 325 个结构位中 318 个画出，另 7 个显示“无结构式”（蛋白和糖原）；44 处 CoA 标签；
  - 134 个代谢物面板全部正常（H⁺ 只有文字，没有键线）；
  - 面板没有横向溢出，最慢的面板 44 ms，控制台无报错；
  - 看过的截图：G6P、GAPDH、FBA、PGK（英文）、硫解酶、HMG-CoA 合酶、ATP 展开、乙酰乙酰 CoA 悬停提示。
- 单文件 `dist/metabolic-network.html`（943 KB）：用临时 `http.server` 8766 端口打开（测完已停），页面没有任何外部脚本，结构式能画出。
- 推送（用户要求“推送”）：15:50:15 UTC 推送 `4a750b7..f97b35d`。GitHub Actions 的 check 运行 47858945421、pages 运行 47858945357 均成功。
- 公开站点（10:50 EST，curl）：
  - `vendor/smiles-drawer.min.js` 返回 200，SHA-256 与本地一致；
  - `data.js` 中 `"structures":127`，并含 `smiles_short`；
  - 单文件版没有外部脚本。
  - 内置浏览器打开公开站点的 HEX1 面板，结构式方程正常画出。

### 3. 卡在哪
- 无阻塞。

### 4. 还没验证的
- 精氨琥珀酸的 ChEBI 结构没有标出琥珀酸部分的立体构型；FBP、G6P、葡萄糖、核糖-5-磷酸的异头碳也未指定。我认为不影响教学，但没有逐个对照教材图。
- 结构式只对照了 ChEBI 名称和分子式，没有逐张对照教材插图。教材多用 Haworth 式，SmilesDrawer 画的是键线式。
- 方案里提过的“标出反应中变化的基团”没有做，需要原子级的对应关系，现在只有碳编号的示踪映射。
- 其他组员新加代谢物时，结构式要自己运行 `tools/structures.py fetch`。没有结构式只出警告，不会拦截。

### 5. 要用户定的
- 无。

## 2026-12-07 10:40 EST · 两组对调、D1 改归 siyuanj（Claude）

### 1. 这次做了什么
- 起因：`ChristAmour8`（Shao）2026-12-07 15:16 UTC（北京时间 23:16）回信：Vision 4.2、血糖模型原型和两张通路表不是他做的，申请和第二组对调。
- 用户告知（原话）：“slack里面是gjt发的 他负责一些brainstorm 原始文件在微信群里面”。之前把第一组默认给 `ChristAmour8`，是我按“原型作者做 D1”推断的，这个前提不成立。
- 用户决定（“ok”）：两组对调，D1 改由 siyuanj 做，署名 gjt。文档改动在 `74c00ad`：
  - 两份任务说明用 `git mv` 互换文件名和收件人；第一组改称“植物与核对”，删去 D1 一节；两份开头各加一行更新说明。
  - `docs/12-07 分工.md`：新增“调整（2026-12-07）”和“gjt（已交付）”两节；D1 移到 siyuanj 名下；通路表署名改为 gjt。
  - `docs/12-06 同学任务清单.md`：D1 由 siyuanj 做，`author` 写 gjt。
  - `docs/ai-log/siyuanj.md`：课件通路清单记为 gjt 整理。
- 邮件（用户要求“先给我一个微信版本 然后重新发”；第一次发送被用户中途拒绝，先要了分工总览和微信版本）：
  - 回复 `ChristAmour8` 原线程：改做第二组，附新说明链接；15:35:51 UTC 发出。
  - 新邮件给 `quanshengjie604-beep`，主题“生化大作业分工调整：你改做第一组（植物与核对）”，附新说明链接；15:35:52 UTC 发出。
  - 微信群版本在对话里给出。组员邮箱没有写进仓库。
- 没有改 issue：#10–#14 都没有指派人，正文也不含名字（我的判断：不需要改）。

### 2. 现在真实状态
- 门禁：10:31 EST 在“HEAD `0643b81` + 本次文档改动”的导出副本上运行，最后一行 `OK`（tissues 27 组 246 条，extras 0 个）。
- `74c00ad` 已推送；CI check 47855180077、pages 47855179952 均 success。GitHub contents API 确认两份新任务说明和分工文档都在 main 上。
- 工作区里有另一工作线未提交的改动（10:28 EST 起）：`.github/workflows/pages.yml`、`tools/build.py`、`web/app.js`、`web/index.html`、`web/style.css`，未跟踪的 `tools/structures.py`、`web/vendor/`。本次没有碰、也没有暂存这些文件，所以门禁在导出副本上跑。

### 3. 卡在哪
- 无阻塞。
- 归我的剩余工作：D1 血糖模型页、最终报告。下一步：用 Slack 转来的 deliverables-en（11-13 版本）做 D1，`author` 写 gjt。
- 两位组员还没回复新分工。下一步：等回信或 PR。

### 4. 还没验证的
- Slack 转来的原型是不是微信群里的最新版本。
- 第一封分工邮件里的说明链接已经失效（文件改名），只靠新邮件和微信群纠正。本文件下方旧章节里的两个链接也指向旧文件名，按规则不改旧章节。
- gjt 的真名、贡献描述、做原型时是否用了 AI：写报告前需要。

### 5. 要用户定的
- 无。

## 2026-12-07 09:15 EST · extras 入口、A3 酮体模块、三个案例（Claude）

### 1. 这次做了什么
- 用户决定（2026-12-07 分工）：A3 酮体和 `fed_fasting`、`diabetes`、`ampk` 三个案例由 siyuanj 做，用户说“我现在方便继续处理的话 就我这里做”。本段没有新的用户指令。
- extras 入口（`5cbe904`，分工中 D1 等独立页面的挂载点）：
  - `extras/<id>/extra.json` 加入口 HTML；`tools/extras.py` 检查必填字段、案例 id，并要求离线可用：不许远程脚本、样式表、字体、`url(//…)`、`@import`、`fetch`。
  - build 把 `extras/` 复制到 `dist/extras/`，`pages.yml` 一并发布；`tools/serve.py` 在本地 `/extras/` 下提供。
  - 网页在全图概览、案例列表和对应案例里列出这些页面。
- A3 酮体模块（`8c8ff60`，关闭 issue #3）：
  - `data/specs/ketone_bodies.json` 生成 8 个 RECON1 反应。硫解酶 → HMG-CoA 合酶 → HMG-CoA 裂解酶画成一个环，环的回程是肝外的硫转移酶。乙酰乙酸向右脱羧成丙酮，向下经 β-羟丁酸脱氢酶（`flip`）和两步转运进入血液。
  - 出处：Fig. 17-19、17-20、17-21，p. 686–688、p. 860。
  - 我的判断：版面收在模块内 x 250–1735（全局 4650–6135），给第二组的果糖模块（dx 6600、dy 6000）留出位置。
  - 组织切换（我的判断）：
    - 肝：“生成并输出酮体 ✓”“不利用酮体 ✕”（缺硫转移酶，p. 687）；
    - 骨骼肌、脑：“利用酮体 ✓”“不生成酮体 ✕”；
    - 这些反应都按 id 点名，覆盖了肌肉“β-氧化开”、脑“不用脂肪酸”这两个通路级标注。
  - 示踪：新增乙酰乙酸、β-羟丁酸、丙酮的碳编号和 8 条映射。`acetate1` 预设（Box 16-3，只讨论柠檬酸循环）关掉了 `ACACT1m`、`HMGCOASim`；不关的话，生酮支路第 3 步就放出 CO₂，打乱了教材的先后顺序。
  - 词根：`but` 加写法 `butyr`，新增词素 `phor`，新增术语 thiophorase（p. 687）。
- 三个案例（`6cc191d`）：
  - `fed_fasting`：4 步，分别是饱食（胰岛素）、空腹几小时（胰高血糖素）、长期饥饿、脑改用酮体。每一步有自己的升降标注；不选步骤时显示长期饥饿相对饱食的变化。
  - `diabetes`：6 步，按未控制的 1 型糖尿病标注：GLUT4、肝输出葡萄糖、CAT I 解除抑制、乙酰辅酶 A 堆积、酮症与酸中毒（教材数字）、治疗。
  - `ampk`：4 步：感受 AMP、脂类靶点、糖类靶点、脂联素/瘦素/二甲双胍。
  - 教材没直接写的结论都在文中标了“反推”或“推断”：糖尿病时糖原合成和肝糖酵解减弱、AMPK 抑制糖异生落在哪一步。
  - 代码（我的判断）：案例的每一步可以写自己的 `effects`。`tools/build.py` 用同一套规则校验，`web/app.js` 选中该步时显示，反应面板的“相关案例”也会算上。CONTRIBUTING 第 3 节已写明。

### 2. 现在真实状态
- `python3 tools/build.py --check --require-complete all`（09:13 EST 复跑，数据和代码与 `6cc191d` 相同）最后一行 `OK`：
  - 模块 11，反应 149，全部注释完整；
  - 案例就绪 5/10；
  - 教师关键词 26/31；
  - 课件通路清单 32/65 已覆盖，17 项待画；
  - 示踪映射 130 条，98 个代谢物有原子编号，15 个预设、46 条预期通过；
  - 词根 448/448；
  - 组织 27 组，标注 246 个反应次；
  - 没有警告。
- `python3 tools/check_ec.py ketone_bodies`：6 个 EC 编号都存在，ExPASy 名称与所填酶名逐行一致。
- 推送 `5cbe904..6cc191d` 后（14:11 UTC），GitHub Actions 的 check 运行 47838967657 成功，pages 运行 47838967061 成功。issue #3 于 14:11:40 UTC 自动关闭。
- 公开站点 `data.js`（09:14 EST，curl）中已有 `ketone_bodies` 和 `fed_fasting`。
- 示踪核对（Python 调用 `tracing.propagate`）：
  - 标记乙酰辅酶 A C1：第 2 步乙酰乙酸 C1、C3 带标记，丙酮只有 C2；
  - 标记 C2：落在乙酰乙酸 C2、C4 和丙酮的两个甲基；
  - 两种情况都与化学机理一致。
- 故意写错的步骤 `effects`：未知反应、未知代谢物、错误取值、错误结构共 6 种写法，全部报错。
- 浏览器（内置，本机 8765，1440×900）：
  - BDHm 显示为“乙酰乙酸 + NADH → β-羟丁酸”；
  - 五种组织下 8 个酮体反应的 ✓/✕ 与设计一致：红细胞因没有线粒体全部 ✕，质膜转运不标；
  - `fed_fasting` 四步各自的升降，取消选择后回到整体；
  - `diabetes`、`ampk` 显示正常；
  - GLYP 的面板列出 `fed_fasting`（GLYP 只出现在步骤的升降里）。

### 3. 卡在哪
- 无阻塞。组员 PR 截止 2026-12-12 23:59（北京时间）；作业截止 2026-12-14 23:59（北京时间）。
- 归我的剩余工作：最终报告（成员与贡献、创新方法、网络说明、AI 使用说明）。下一步是汇总 `docs/ai-log/` 和各节 STATUS，起草报告。

### 4. 还没验证的
- 三个案例整体出处里的课件页码（`Slides: Ch23 p.17-22`、`p.38-46`、`p.45-54`）沿用建占位时的值，这次手头没有课件文件，未对照。
- 以下几处是推断，已在文中注明：
  - AMPK 抑制糖异生标在 PEPCK 和葡萄糖-6-磷酸酶上（教材没有点名哪一步）；
  - 肌肉、脑“不生成酮体”依据“酮体在肝线粒体生成”（Fig. 17-19、p. 687–688），教材没有逐个组织写缺少 HMG-CoA 合酶。
- 这次没有检查：
  - 手机宽度（375 px）下的案例面板和酮体模块；
  - 单文件版 `dist/metabolic-network.html`。
- `fed_fasting` 将挂第一组的 D1 血糖模型页（`extras/glucose-model/`）。该页还没交，挂载后的显示未验证。
- 上一节第 4 项里“酮体模块还没画，所以没有标注”一条已由本次解决。

### 5. 要用户定的
- 无。

## 2026-12-07 08:45 EST · 分工、课件通路清单、能量账、组织切换、逆向示踪（Claude）

### 1. 这次做了什么
- 用户要求（原话）：“这8个我们做完了哪些”“你看一下我的slack 这是另一个同学brainstorm的 可以参考一下”“分给我的两个同学一部分任务 最好是那种就是独立的感觉……我现在方便继续处理的话 就我这里做”“把他们的分工写详细 然后到时候邮件发给他们”“或者你发能发的 / 然后给我文字 我微信也发一遍”。
- 分工（`aec38a5`、`fa73f60`）：
  - [docs/12-07 分工.md](12-07%20分工.md) 写明三人各自负责的部分；第一组 ChristAmour8，第二组 quanshengjie604-beep。
  - 两份可直接交给 agent 的任务说明：[第一组](12-07%20第一组任务说明（ChristAmour8）.md)、[第二组](12-07%20第二组任务说明（quanshengjie604-beep）.md)。
  - 我的判断：组员只改自己名下的文件，做得一般也不影响别人；PR 截止 2026-12-12 23:59（北京时间）。
  - Slack 里同学的头脑风暴材料只读、未执行；可以独立完成的点子写进了分工（如 D1 血糖模型页）。
- 邮件：用户同意后（“你发能发的”）从用户的 Gmail 给两位组员各发一封分工邮件，微信文字已在对话里给出。组员邮箱不写进仓库。
- 课件通路清单（`f9f859e`）：组员整理的 65 项（T1-1…T1-36、T2-1…T2-29）写进 `data/coverage.json` 的 `pathways`；build 自动统计覆盖，全图概览新增“课件通路清单”。
- 能量账（`38e0226`，我的判断：按分工中“由网络算出通路的总反应式和 ATP 当量”实现）：
  - `data/ledgers.json`：11 条路线，各列出反应和允许进出的物质。
  - `tools/ledger.py`：用有理数精确求零空间，得出使中间物全部抵消的系数，相加出总反应式；再按 P/O 比折算 ATP（线粒体 NADH 2.5，FADH₂/QH₂ 1.5，胞质 NADH 1.5 或 2.5），与教材的总式和 ATP 产量对照。
  - 以下情况校验失败：解不唯一、某个系数为 0、不可逆反应被倒着用、中间物消不掉、与教材不符。
  - 两条底物循环（PFK-1/FBPase-1、己糖激酶/葡萄糖-6-磷酸酶）作为“无边界物质”的路线，净反应恰为 ATP 水解。反应面板据此给出“底物循环”提示，这一项完成了分工里的“无效循环提示”。
  - 网页：
    - 全图概览列出能量账；
    - 卡片显示网络算出的总式、教材总式、ATP 表和各反应系数（相对地图画的方向，倒着用的标“逆向”）；
    - 地图上标系数，取景只框住画了大部分路线的那个模块；
    - 生长步骤和反应面板可直接跳到能量账；网址 `ledger=`。
- 组织切换（`bcfd784`，我的判断）：
  - `data/tissues.json`：肝、骨骼肌、白色脂肪、脑（神经元）、红细胞，共 21 组。每组标“主要工作 ✓”或“缺少或很少 ✕”，并附教材原因和出处（Fig. 23-11 至 23-22、p. 563–950）。
  - `tools/tissues.py`：按通路、区室或反应 id 解析各组；按 id 点名的反应优先于通路级标注；冲突、未知 id、缺出处都会报错。
  - 网页：
    - ✓ 反应加粗，✕ 反应画成红色虚线、标签加删除线，其余淡化；
    - 未标注的反应不作任何断言（`about` 字段写明）；
    - 反应面板显示“在各组织”；网址 `tissue=`。
  - 我的判断：只写教材明说的。脂肪组织苹果酸酶产 NADPH 一条没找到教材原文，已删掉。
- 逆向示踪（`77df336`，用户分工中“示踪逆向”）：沿原子映射往回追，回答“这个原子从哪里来”，可逆反应两个方向都算。面板里切换正向/逆向，网址 `dir=back`。逆向时隐藏预设的教材核对和“答案”按钮，因为那些只对正向验证过。
- 窄屏（我的判断，测试时发现）：375 px 宽时顶栏把页面撑到 776 px，改为换行。

### 2. 现在真实状态
- `python3 tools/build.py --check --require-complete all`（08:46 EST，含本次文档改动），最后一行 `OK`：
  - 能量账 11 条，全部与教材总式或 ATP 产量一致：糖酵解 5–7、TCA 每个乙酰辅酶 A 10、葡萄糖 30–32、软脂酰辅酶 A β-氧化 28、软脂酸 106、糖异生 −11、软脂酸合成 −7 ATP 加 −14 NADPH、尿素 −4。
  - 组织 5 个，21 组，标注 215 个反应次。
  - 课件通路清单 31/65 已在图上，18 项待画。
- 故意写错的校验测试：
  - 能量账 6 种错法全部报错：教材 ATP 数写错、缺 PGI、用 PYK 代替 PEPCK、加入只交换货币分子的反应、写成旧的 38 ATP、步骤号不存在。
  - 组织 5 种错法全部报错：同一反应通路级 on/off 冲突、未知反应、缺出处、未知区室、同一反应点名两次。
- 逆向示踪对照教材：从丙酮酸 C1 逆向，最先到达葡萄糖 C4（第 8 步）和 C3（第 10 步），与 Fig. 14-7 一致；正向从葡萄糖 C3 出发，第 10 步到达丙酮酸 C1，两个方向互相印证。
- 浏览器检查：
  - 环境：内置浏览器，本机 8765 端口，1440×900 与 375×812。
  - 能量账：糖酵解、葡萄糖彻底氧化、糖异生、软脂酸、PFK/FBPase 底物循环的卡片、系数标记和取景；返回链（能量账 → 反应 → 底物循环 → 返回 → 返回）；Esc 清除；中英文。
  - 组织切换：骨骼肌（✓ 44、✕ 8）与红细胞（✓ 17、✕ 54）；葡萄糖-6-磷酸酶面板显示肝 ✓，骨骼肌、脂肪、脑 ✕；组织 → 反应 → 组织的返回。
  - 逆向示踪：方向切换、预设在逆向时隐藏核对、清除后恢复正向。
  - 窄屏无横向溢出；真实按键操作下控制台无新错误。
- 本次 3 个功能提交（`38e0226`、`bcfd784`、`77df336`）和这次文档提交在写本节时尚未推送，推送后在下一节记录 CI 结果。

### 3. 卡在哪
- 无阻塞。组员的 PR 截止 2026-12-12。

### 4. 还没验证的
- 能量账里“教材总式”的物质和系数是 AI 照教材页码转写的。脚本只能证明网络结果与转写一致；转写本身需要人工对照原页（式 14-1、14-9、21-3，Table 16-1、17-1、19-5，p. 601、p. 674、p. 708）。
- 组织切换：
  - “骨骼肌、脂肪、脑不合成尿素”是由“尿素循环在肝细胞线粒体进行”（p. 704、Fig. 18-9）推出来的，教材没有逐个组织写“缺少”；
  - “脑几乎没有糖原”教材原文是 very little；
  - 酮体模块（A3）还没画，所以肝生成酮体、脑用 β-羟丁酸暂时没有标注。
- 逆向示踪没有 Python 端的对应实现和预设核对，只在网页里手工对照了一个教材例子。
- 单文件版 `dist/metabolic-network.html` 这次没有单独打开检查。

### 5. 要用户定的
- 无。

## 2026-12-07 04:32 EST · 邀请第二位组员（Claude）

### 1. 这次做了什么
- 用户要求（原话）：“ChristAmour8 邀请他”。
- 用 `gh api -X PUT repos/siyuanj/biochem-metabolic-network/collaborators/ChristAmour8 -f permission=push` 发出协作者邀请，权限 write，与第一位组员相同（我的判断）。

### 2. 现在真实状态
- 04:32 EST 用 `gh api` 查询：
  - `ChristAmour8` 是普通用户账号（id 182075546），邀请 id 349414813，权限 write，状态待接受；
  - `quanshengjie604-beep` 已在协作者列表里，角色 write，说明对方已接受邀请。

### 3. 卡在哪
- `ChristAmour8` 需要在 GitHub 通知或邮件里接受邀请，才能看到这个私有仓库。

### 4. 还没验证的
- 没有核实 `ChristAmour8` 就是用户说的那位同学：只确认了账号存在，并且只是按用户给的名字发出邀请。

### 5. 要用户定的
- 无。

## 2026-12-07 00:45 EST · 同位素示踪、分子式、词根词缀、交互优化（Claude）

### 1. 这次做了什么
- 用户要求（原话）：“继续完善”（两次）、“把同位素示踪功能加上”、“然后分子式我觉得可以显示”、“词根词缀”、“然后 整体的交互逻辑可以优化一下”。
- 示踪模式（`e788088`）：
  - `data/tracing.json`：95 个代谢物的 C/N 原子编号，122 条反应的原子映射，15 个预设（教材习题和经典实验）共 46 条预期结论；`tools/tracing.py` 做校验和逐步传播，`build.py` 接入，网页加第 4 种模式“示踪”（预设、自定义起始原子、逐步播放、原子映射面板、预期结论逐条打勾）。
  - 我的判断：映射可按反应式任一方向书写，脚本按反应式自动对齐；糖异生和磷酸戊糖途径会把标记最终打散到所有碳上，所以教材答案用“第一次被标记的原子”或“第 n 步以前”表达，不用最终状态；未映射的反应写在 `skipped`（交换反应、电子传递与 ATP 合成、`NDPK1m`、苯丙氨酸/酪氨酸降解、`RNDR1`、`DHFR`）。
- 分子式（`8b01426`）：右上角“分子式”开关（网址 `f=1`）给地图标签加分子式；反应面板给出分子式方程和元素守恒检查；代谢物面板显示分子式；悬停提示显示名称、分子式、区室、酶和方程。我的判断：方程里质子写 H⁺，不写裸的 H。
- 词根词缀（`9c97bf5`）：
  - `data/roots.json`：128 个词素（短释义按中文译名逐段对应，如 de-hydrogen-ase = 脱-氢-酶），15 条酶名辨析（Box 16-2、Table 6-3、p. 516、p. 560、p. 674、p. 699、p. 245、p. 213/513、p. 617 与 Fig. 15-31），以及不拆的普通英文词表。
  - `tools/roots.py`：按最少片段做动态规划拆分，统计覆盖率；`build.py` 校验并打包。
  - 网页：面板标题下显示带注音的拆分和对应的酶名辨析；点词素在全图高亮所有含它的酶和代谢物（网址 `root=`）；全图概览有词根表。
  - 我的判断：没有教材出处的 73 条词源说明标为“AI 起草，待人工核对”（`about` 字段写明）。校验发现 `ino`（肌苷）与 `-ine` 的连接形式重名，会把 argininosuccinate 错拆成“肌”，改为整段 `inosin`；lyase 初稿写“不是氧化”，与 Box 16-2 把 PDH 复合体归为裂合酶矛盾，已改；UDP-葡萄糖焦磷酸化酶单列一条（教材 Fig. 15-31 图注：以逆反应命名），不套用 phosphorylase 的定义。
- 交互（`7edaaa5`，我的判断，问题是读代码时发现的）：
  - 生长、全图模式下选中某项后，不直接相连的部分变淡；悬停时突出相连的反应和代谢物。检验、示踪模式的淡化有含义，不叠加聚焦。
  - 反应面板方程式里的代谢物可点；“返回”回到上一个查看的项目并显示其名字（原来总回到概览）。
  - 从面板跳转时缩放到至少 0.5（原来只平移，缩小时看不清）；搜索框回车选中最匹配的一项（完全一致 > 前缀 > 包含）。
  - 选中项写进网址（`sel=r.PFK` / `sel=m.oaa`）；双击和 `+`/`-`/`0` 键缩放；词素高亮时视野自动框住命中项。
- 文档（`c486c9c`）：README 改为四种看法并列出通用功能、补仓库结构；CONTRIBUTING 新增第 7 节（原子映射和预设的写法）、第 8 节（词根）；同学任务清单 C 节新增两条只需核对的任务（73 条词源说明、15 个示踪预设）。

### 2. 现在真实状态
- `python3 tools/build.py --check --require-complete all`（00:43 EST）：10 个模块，141 个反应注释全部完整，132 个代谢物，136 个反应配平已核算，案例 2/10，课件关键词 25/31；示踪 122 个映射、95 个代谢物、15 个预设（46 条预期全部满足）；词根 432/432 个词拆分完整、128 个词素、15 条酶名辨析、96 条说明中 23 条有教材出处；最后一行 `OK`。
- `python3 tools/tracing.py`：15 个预设全部 `ok`。
- 网页与 Python 的传播结果一致：本次会话早些时候对 15 个预设比较完整结果（各原子首次标记步数、来源反应、反应首步、出口）的 SHA-1，全部相同；之后 `web/app.js` 的传播函数没有改动（`git diff e788088 HEAD` 核对）。校验器的 9 个故意写错的映射全部报错。
- 分子式守恒（浏览器中逐个打开反应面板统计）：136 个“两边元素守恒”，3 个含 R/X 未检查（`NIT`、`RNDR1`、`RNDR4`），2 个交换反应不显示。
- 浏览器（内置浏览器，本机 8765 端口的 `tools/serve.py`，1500×900 与 375×812）：生长 0–9 步、Warburg 案例、示踪预设 glc1/bloch/gln_amide、全图；分子式开关和悬停提示；PFK、GAPD、CSm、GALUi 等面板的词根与酶名辨析；kin、ose、synth 高亮；反应 → 代谢物 → 反应的前进与返回、词素卡片返回；搜索回车（pyruvate、hexokinase、pfk）；网址恢复选中项；窄屏无横向溢出；控制台无新错误。
- 提交 `e788088`、`8b01426`、`9c97bf5`、`7edaaa5`、`c486c9c` 已推送；CI：check 运行 47758228493 success，pages 运行 47758228548 success；线上 `data.js` 生成于 2026-12-07T05:42:06Z，含示踪 122 个映射、词根 128 个词素，线上 `app.js` 含新交互函数（00:42 EST 用 curl 核对）。

### 3. 卡在哪
- 另一位组员的 GitHub 账号还没有；`quanshengjie604-beep` 的邀请仍需对方接受（同前）。

### 4. 还没验证的
- 73 条没有出处的词源说明是 AI 凭记忆写的，未查词典（已列为同学任务）。
- 15 个示踪预设的预期结论由 AI 依据教材习题和页码写成，脚本只证明“网络给出的结果与预期一致”，预期本身未经人工逐题对照答案（已列为同学任务）。部分代谢物的原子编号约定由 AI 自定（写在各自的 `note` 里），未逐一与教材图示核对。
- 触屏设备上没有悬停，聚焦和返回在手机上的手感未实测；单文件版 `metabolic-network.html` 本次没有单独打开检查。
- 隐藏的浏览器面板里动画帧会暂停，测试缩放动画时需让面板可见（测试环境问题，不影响用户）。

### 5. 要用户定的
- 无。

## 2026-12-06 23:30 EST · 核苷酸合成模块 A8（Claude）

### 1. 这次做了什么
- 用户要求：“接着做 A8 核苷酸合成”。issue #8 已认领，由本次模块提交关闭。
- `nucleotide` 模块 22 条反应，新注释 21 条（`GHMT2r` 复用 A9 注释），新代谢物 20 个：
  - 嘌呤：`GLUPRT` → `PURSYN`（自定义，IMP 合成第 2–11 步含真核的 6a 合并为一步，`kind: lumped`，按元素配平）→ `ADSS`、`ADSL1r`（AMP 分支），`IMPD`、`GMPS2`（GMP 分支）。
  - 嘧啶：`CBPS`、`ASPCT`、`DHORTS`、`DHORD9`、`ORPT`、`OMPDC`、`UMPK`、`NDPK2`、`CTPS2`。
  - 脱氧核苷酸：`RNDR1`（ADP → dADP）、`RNDR4`（UDP → dUDP）。
  - dTMP：`NDPK6` → `DUTPDP`（自定义 dUTP 酶，RECON1 没有）→ `TMDS` → `DHFR` → `GHMT2r`。
- 我的判断：
  - 关键酶带调控：`GLUPRT`（IMP/AMP/GMP 抑制）、`ASPCT`（CTP 抑制、ATP 激活）、`RNDR1`（ATP 激活、dATP 抑制、dGTP 激活）、`RNDR4`（ATP 激活、dATP 抑制）。`ADSS`（AMP 抑制）、`IMPD`（GMP 抑制）写了调控但不标关键酶。这三组调控教材都以大肠杆菌或细菌的酶为例，说明里已注明。
  - `DHORD9` 用 RECON1 的线粒体泛醌作电子受体，教材写 NAD⁺（p. 915），说明里写了差别；CTP 合成用谷氨酰胺供氨的 `CTPS2`，不用 NH₄⁺ 型的 `CTPS1`。
  - N¹⁰-甲酰四氢叶酸、二氢叶酸、硫氧还蛋白（还原/氧化）标为辅因子（`currency: true`），画成小节点。
  - 腺苷酸激酶 `ADK1` 起初加入，因版面放不下且不是教材本节重点而去掉。
  - 位置改为 dx -400、dy -3400（任务清单原分配 0、-3000）：模块内坐标 x 200–2166、y -33–2838，高度超出 0–2400，整体左上移 400；浏览器核对与右侧氨基酸合成、下方磷酸戊糖途径和主图都不重叠。
- `tools/new_map.py`（我的判断，排版时发现的问题）：
  - 同一端大侧节点超过 2 个时交替放到线两侧（`PURSYN` 吸收 Gly、Gln、Asp）。只加这一条时其余 8 张 spec 地图逐字节不变。
  - 一条反应两端小辅因子合计超过 6 个时，两端都分到线两侧（`PURSYN` 3 进 4 出，原来 CO₂ 与 THF 相距 5 px 叠在一起）。这一条改动了 3 张已有地图，都是同类重叠的修正：`beta_oxidation` 的 `FAOXC140`（NAD⁺ 与 NADH 原相距 5 px）、`gluconeogenesis` 的 `GNGREV`（NADH 与 Pi 原相距 5 px）、`aa_synthesis` 的 `NIT`（2 个节点改到另一侧）。其余 5 张逐字节不变。
- 浏览器检查后修正：`ORPT` 的 PRPP 原压在二氢乳清酸 → 乳清酸的线上，改为 `side: "left"` 放到乳清酸右侧；`DHFR` 说明里 SHMT 再生一碳单位的出处由 Fig. 22-52 改为 Fig. 22-47，`TMDS`、`DHFR` 的 `ref` 补上 Fig. 22-52 / 22-53。
- 任务清单：A8 标为已完成并写明画了什么、没画什么；位置表改为 -400 / -3400；顺序一行改为“A3 先做”；案例 `chemotherapy` 标为现在可以做。

### 2. 现在真实状态
- `python3 tools/build.py --check --require-complete all`（23:25 EST）：10 个模块，141 个反应注释全部完整，132 个代谢物，136 个反应配平已核算，案例 2/10，课件关键词 25/31（此前 22/31；新增“核苷酸从头合成：原子来源”“核糖核苷酸还原酶：反应与调控”“dTMP 合成”）。
- 未自动配平的 5 个：2 个胞外交换、`NIT`（同前），`RNDR1`、`RNDR4`（硫氧还蛋白分子式为 XH₂/X）。后两个已手算：C、H、N、O、P 两侧相等，RECON1 中各物种电荷均为 0。
- EC：`tools/check_ec.py nucleotide` 全部编号在 ExPASy 存在，名称逐行对过；`PURSYN` 为 lumped，无 EC。
- 出处（`tools/textbook_grep.py` 原文核对）：所引的 14 张图（22-34 至 22-42、22-44、22-46、22-47、22-52、22-53）图题与所引内容一致；dGTP 促进 ADP 还原 p. 919；FdUMP 为机制型失活剂、甲氨蝶呤抑制 DHFR p. 923；dTMP 合成 Fig. 22-46、22-47（p. 920）。
- 浏览器（内置浏览器，1500×900，本机 8765 端口已有的 `tools/serve.py`）：生长第 11 步嘌呤行、嘧啶行、dTMP 列与叶酸行；`PURSYN`、`DHORD9`、`TMDS`、`NIT`、`GNGREV` 详情面板；全图。
- 提交 `19e3114`（生成器分侧规则及 3 张已有地图）、`b42a816`（模块，Closes #8）、`e0fded9`（文档），已推送；issue #8 状态 CLOSED。CI：check 运行 47749669959 success，pages 运行 47749669957 success；线上 data.js 显示 10 个模块、141 个反应，含 `PURSYN`（23:30 EST 用 curl 核对）。

### 3. 卡在哪
- 另一位组员的 GitHub 账号还没有；`quanshengjie604-beep` 的邀请仍需对方接受（同前）。

### 4. 还没验证的
- 糖异生模块中 `GNGREV` 的 ATP、H⁺ 与 `PEPCK` 的 CO₂、GDP 在 PEP 附近交错（GDP 与 H⁺ 相距 2 px，改动前是 GDP 与 H₂O 相距 2 px），标签目前可读；要彻底分开需调整 `gluconeogenesis` 的 spec。
- 全图中核苷酸模块的 Gln、Glu、Asp 等与其他模块之间的跨模块虚线较多，默认缩放下是否显得杂乱。
- 课件对核苷酸调控是否要求哺乳动物版本（教材调控图以大肠杆菌为例）。

### 5. 要用户定的
- 无。

## 2026-12-06 22:50 EST · 氨基酸合成模块 A9（Claude）

### 1. 这次做了什么
- 用户要求：“你接着做 A9”。issue #9 已认领，由本次提交关闭。
- `aa_synthesis` 模块 15 条反应，位置 dx 2200、dy -3000（任务清单分配值），新注释 14 条、新代谢物 19 个（含先加的 N₂、H₂、Fd(red)/Fd(ox)、THF、N⁵,N¹⁰-亚甲基四氢叶酸）：
  - 氮的进入：`NIT`（自定义固氮酶净反应，p. 883）→ `GLNS`（复用 A4 注释，本模块重画一次）→ `GLUSy`（自定义 NADPH 型谷氨酸合酶，Eq. 22-2，p. 888）。
  - 丝氨酸 → 甘氨酸：`PGCD`、`PSERT`、`PSP_L`、`GHMT2r`（Fig. 22-14）；半胱氨酸：`CYSTS`、`CYSTGL`（Fig. 22-16）。
  - 天冬酰胺：`ASNS1`（p. 895，ALL 与 L-天冬酰胺酶写在说明里）。
  - 线粒体中谷氨酸 → 脯氨酸：`GLU5Km`、`G5SDym`、`G5SADrm`、`P5CRm`（Fig. 22-12）；`ORNTArm` 鸟氨酸 δ-转氨酶（Fig. 22-13）。
- 我的判断：
  - 任务清单原写“`GLNS` 不重复画”，实际重画了，因为“固氮 → NH₄⁺ → 谷氨酰胺 → 谷氨酸”要连成一条线才能说明氮怎样进入生物分子；注释仍只有 A4 那一份。
  - 半醛环化是非酶促反应（p. 892“rapid spontaneous cyclization”），新增反应类型 `kind: "spontaneous"`：`tools/build.py` 不要求 EC、仍要求出处；网页画成短虚线，详情页显示“非酶促（自发）反应”；`CONTRIBUTING.md` 同步。
  - 固氮酶和 GOGAT 起初标了关键酶，因教材没有给它们的调控而去掉；必需氨基酸的合成（Fig. 22-17 至 22-22，以细菌和植物途径为主）不画。
- 网页与生成器（我的判断，浏览器检查时发现的问题）：
  - 通路标题原来按通路把所有模块里的反应合成一个框；`GLNS` 在两个模块各画一次后，“氨基酸分解与尿素循环”的标题被拉到了固氮段上方。`web/app.js` 改为按“通路 + 模块”分组放标题。副作用：尿素循环模块和氨基酸分解模块现在各有一个同名标题（两模块里该通路都有 ≥3 条反应）。
  - `tools/new_map.py`：同一端小辅因子超过 4 个时交替放到线两侧（固氮酶有 5 个产物辅因子，原来扇形会绕回反应物一端，Pi 看起来像反应物）。阈值取 4 是为了不改动已有地图：重跑全部 8 个 spec 后，其他 7 张地图逐字节不变。
  - spec 版面调整：第一行步长 600；脯氨酸一行辅因子放到下方，鸟氨酸段向上画（步长 800），避免侧节点压到主线或进入别的区室底色；模块内坐标 x 250–2050、y 148–2098，符合任务清单的 0–2100 / 0–2400。
- 任务清单：A9 标为已完成并写明画了什么、没画什么；顺序一行改为“A8 先做；A3 其次”。

### 2. 现在真实状态
- `python3 tools/build.py --check --require-complete all`（22:48 EST）：9 个模块，120 个反应注释全部完整，112 个代谢物，117 个反应配平已核算，案例 2/10，课件关键词 22/31（此前 21/31；新增“固氮”）。
- 未自动配平的 3 个：2 个胞外交换，加 `NIT`（铁氧还蛋白分子式含 X）。`NIT` 已手算：H、O、P、N 两侧分别为 224、224、48、2；电荷要求 Fd(ox) 比 Fd(red) 多 1 个正电荷，与每个铁氧还蛋白传 1 个电子一致。
- EC：13 个编号在 ExPASy 存在且名称对应（`tools/check_ec.py aa_synthesis`）；`G5SADrm` 无 EC。
- 出处（`tools/textbook_grep.py` 原文核对）：固氮只在部分细菌和古菌 p. 882，总反应 p. 883，铁氧还蛋白供电子 Fig. 22-4，O₂ 失活与豆血红蛋白 p. 887；GOGAT 与“动物没有”p. 888；丝氨酸途径 Fig. 22-14、p. 894；哺乳动物半胱氨酸 Fig. 22-16、p. 894；天冬酰胺与 ALL p. 895–897；脯氨酸与自发环化 p. 892–893、Fig. 22-12；鸟氨酸 δ-转氨酶在线粒体基质、逆反应是哺乳动物合成鸟氨酸的唯一途径 Fig. 22-13；半胱氨酸为条件必需 Table 18-1（p. 709）。
- 浏览器（内置浏览器，1500×900，本机 `tools/serve.py`）：生长第 11 步、固氮酶/自发环化/鸟氨酸转氨酶/GOGAT/天冬酰胺合成酶详情面板、全图；与右侧脂质合成模块不重叠，距下方主图约 900。
- 提交 `24534b4`（spontaneous 类型、标题分组、辅因子分侧）、`ef30184`（模块，Closes #9）、`529a02d`（文档），已推送；issue #9 状态 CLOSED。CI：check 运行 47745032355 success，pages 运行 47745032345 success；线上 data.js 显示 9 个模块、120 个反应（23:00 EST 前后用 curl 核对）。

### 3. 卡在哪
- 另一位组员的 GitHub 账号还没有；`quanshengjie604-beep` 的邀请仍需对方接受（同前）。

### 4. 还没验证的
- 尿素循环模块多出的同名通路标题在各缩放级别下是否显得重复（全图默认缩放下只看到一个）。
- `α-Ketobutyrate` 的标签贴着鸟氨酸段线粒体底色的边缘（节点本身在底色外），放大时可能被误读为线粒体内。
- 固氮酶、GOGAT 放在以人为主的 RECON1 网络里（标明“细菌和古菌”“细菌和植物”）是否符合老师对网络范围的要求。

### 5. 要用户定的
- 无。

## 2026-12-06 22:16 EST · 氨基酸分解模块 A4（Claude）

### 1. 这次做了什么
- 用户要求：“接着做氨基酸代谢”。我的判断：先做任务清单 A4（氨基酸分解，第 18 章）；A9 氨基酸合成（第 22 章）内容简单，按用户此前“留一部分给同学”的意思暂不做，等用户定。issue #4 已认领并由提交关闭。
- `aa_catabolism` 模块 15 条反应，位置 dx 2200、dy 6000（任务清单分配值），新注释 15 条、新代谢物 12 个：
  - 氨基的去向：`ALATA_L`、`GLUt2m`、`GLUDym`（出口 `nh4_m` 与尿素循环的氨甲酰磷酸合成酶 I 相连）、`GLNS`、`GLNtm`、`GLUNm`。
  - 丙酰辅酶 A → 琥珀酰辅酶 A：`PPCOACm`、`MMEm`、`MMMm`。
  - 苯丙氨酸/酪氨酸 → 延胡索酸 + 乙酰乙酸：`PAH`（自定义，按 Fig. 18-23 画成含生物蝶呤再生的净反应 Phe + O₂ + NADH + H⁺ → Tyr + H₂O + NAD⁺）、`TYRTA`、`34HPPOR`、`HGNTOR`、`MACACI`、`FUMAC`。
- 我的判断：加画丙酰辅酶 A 和苯丙氨酸/酪氨酸两段，是为了覆盖“碳骨架从哪几个入口进三羧酸循环”（丙酮酸、α-酮戊二酸、琥珀酰辅酶 A、延胡索酸、乙酰乙酸），并给案例 `inborn_errors` 准备反应（苯丙酮尿症、I–III 型酪氨酸血症、尿黑酸尿症、甲基丙二酸血症都写在对应反应的说明里）。天冬酰胺酶、丝氨酸脱水酶 RECON1 没有，没画；支链氨基酸分解没画。
- 谷氨酰胺合成酶的调控按教材写的是大肠杆菌的酶（教材 p. 889 只以 E. coli 为例），已在说明里注明。图上短名用 “Gln synthetase”，因为全称放不进谷氨酸与谷氨酰胺两个节点之间；第一行和谷氨酰胺酶一段的步长加到 560，给调控标签留位置。
- 任务清单：A4 标为已完成，A9 中 `GLNS` 的说明同步。

### 2. 现在真实状态
- 提交 `652e3e9`（Closes #4）、`c151e4e`，已推送；issue #4 已关闭。CI：check 运行 47741267109 success，pages 运行 47741266820 success；线上 data.js 显示 8 个模块、106 个反应（22:25 EST 前后用 curl 核对）。
- `python3 tools/build.py --check --require-complete all`（22:15 EST）：8 个模块，106 个反应注释全部完整，93 个代谢物，104 个反应配平已核算（其余 2 个是胞外交换），案例 2/10，课件关键词 21/31（此前 18/31；新增 “NH₄⁺ 的收集与转运”“氨基酸降解分组进入三羧酸循环”“氨基酸合成：反馈调控”）。
- 出处（`tools/textbook_grep.py`）：谷氨酸进线粒体 p. 700；谷氨酸脱氢酶可用 NAD⁺/NADP⁺ p. 701，ADP 激活、GTP 抑制及高胰岛素-高血氨综合征 p. 702；谷氨酰胺运氨 p. 702、Fig. 18-8，谷氨酰胺酶及肾中对抗酸中毒 p. 703；葡萄糖-丙氨酸循环 p. 703、Fig. 18-9；谷氨酰胺合成酶累积反馈抑制与腺苷酰化 p. 889、Fig. 22-8、22-9；丙酰辅酶 A 三步 p. 678、Fig. 17-12，来源氨基酸 Fig. 18-27；苯丙氨酸/酪氨酸各酶与对应遗传病 Fig. 18-23、p. 719-721、Table 18-2；甲基丙二酸血症 Box 18-2。
- EC：13 个编号在 ExPASy 存在且名称对应（`tools/check_ec.py aa_catabolism`）。
- 浏览器（内置浏览器，1500×900）：生长第 6 步、放大后谷氨酰胺合成酶与谷氨酸脱氢酶的调控徽标、全图；与上方糖异生、糖原模块不重叠。中等缩放下苯丙氨酸一行的 4 个非关键酶名会按缩放级别隐藏，放大后显示（网页既有设计）。

### 3. 卡在哪
- 另一位组员的 GitHub 账号还没有；`quanshengjie604-beep` 的邀请仍需对方接受（同上一节）。

### 4. 还没验证的
- `PAH` 合并生物蝶呤再生、`GLUDym` 按模型只画 NADP⁺ 这两个简化是否合适。
- 谷氨酰胺合成酶调控用的是细菌酶的资料，人体酶的调控教材没有展开。

### 5. 要用户定的
- A9 氨基酸合成（丝氨酸、天冬酰胺、脯氨酸的合成，约 5 条反应）由我继续做，还是留给组员。

## 2026-12-06 21:50 EST · 糖异生模块、生成器改进、GitHub Pages 在线发布（Claude）

### 1. 这次做了什么
- 用户要求：“接着做糖异生”。完成任务清单 A5（issue #5 已由提交关闭）：
  - `gluconeogenesis` 模块 14 条反应，位置 dx 0、dy 3300（任务清单分配值）。新注释 9 条：`PCm`、`PEPCK`（自定义胞质 PEP 羧激酶）、`GNGREV`（糖酵解 6 个可逆酶反向合并为一步，`kind: lumped`）、`FBP`、`G6Pter`、`G6PPer`、`GLCter`、`PFK26`、`FBP26`；复用主图注释 5 条（`PYRt2m`、`MDHm`、`AKGMALtm`、`MDH`、`PGI`）。新代谢物 `f26bp`（F2,6BP）。
  - 主图 `MDH` 的说明改为双向：穿梭中还原草酰乙酸，糖异生中氧化苹果酸提供胞质 NADH（p. 571，Fig. 14-20）。
  - 我的判断：线粒体 PEP 羧激酶途径（以乳酸为原料，Fig. 14-20）只写在 `PEPCK` 说明里，不画；苹果酸出线粒体用苹果酸–α-酮戊二酸转运体，依据 p. 571 指向 Fig. 19-31。
- 生成器（`tools/new_map.py`、`tools/import_escher.py`，我的判断）：
  - 环可以只有 2 步（A → B → A 的底物循环），也可以用 `start_at` 从已有节点起画；用来画 PFK-2/FBPase-2。
  - 转运反应的副底物按自己的区室放到膜的对应一侧。原来反向转运体的对向底物会被画进对面区室（网页上出现一块孤立的线粒体底色）。重跑后修正了 `ATPtm`、`CITtam`、`ORNt3m`、`AKGMALtm` 的画法；呼吸链里细胞色素 c 按 `metabolites.json` 已标的辅因子画成小点。
  - 重跑生成器时不再把已注释文件按字母重排（内容不变，只是避免无意义的 diff）。
  - `CONTRIBUTING.md` 的 `cycle` 说明同步更新。
- 用户要求：“ghpage部署一下 需要public就公开吧”。我的判断：先试私有仓库能否开 Pages——可以（账户支持），所以**仓库保持私有，没有公开**。理由：公开会暴露提交记录里的清华邮箱、老师的作业原文 docx 和规划文档，而这些对网页没有必要。
  - 新增 `.github/workflows/pages.yml`：推送到 `main` 时跑 `python3 tools/build.py --require-complete all --single --quiet`，只把 `web/` 的 4 个文件和单文件版 `metabolic-network.html` 发布出去。校验不过就不发布。
  - Pages 设置：build_type = workflow（`gh api -X POST repos/siyuanj/biochem-metabolic-network/pages`）。
  - `README.md` 加“在线版”一节和网址。

### 2. 现在真实状态
- 提交：`d5e3cc9`（生成器）、`160af9d`（糖异生，Closes #5）、`9a8026e`（Pages 工作流），已推送；issue #5 状态 CLOSED。
- `python3 tools/build.py --require-complete all --single --quiet`（本机，21:50 EST）：7 个模块，91 个反应注释全部完整，81 个代谢物，89 个反应配平已核算（其余 2 个是胞外交换），案例 2/10，课件关键词 18/31（此前 16/31；新增“糖异生：反应与调控”和“果糖-2,6-二磷酸互逆调控”）。
- 调控出处（`tools/textbook_grep.py` 在教材原文中找到）：乙酰辅酶 A 激活丙酮酸羧化酶 p. 570、Fig. 15-22；FBPase-1 受 AMP 抑制 p. 604、Fig. 15-17，受 F2,6BP 抑制 Fig. 15-18b、p. 606；PKA 磷酸化双功能酶、胰岛素经磷蛋白磷酸酶、木酮糖-5-磷酸经 PP2A p. 606；PEPCK 受 cAMP 增加转录、胰岛素相反 p. 608；CREB 开启葡萄糖-6-磷酸酶和 PEPCK p. 610；胰岛素降低两者表达 Table 15-5、Fig. 15-24；葡萄糖-6-磷酸酶在内质网腔侧 p. 573、p. 615、Fig. 15-30。
- EC：6 个新编号（6.4.1.1、4.1.1.32、3.1.3.11、3.1.3.9、2.7.1.105、3.1.3.46）在 ExPASy 存在且名称对应（`tools/check_ec.py gluconeogenesis`）。
- 浏览器（内置浏览器，1500×900，本机 `tools/serve.py`）：生长第 8 步、`FBP` 详情面板、全图；糖异生与右侧糖原模块不重叠；α-酮戊二酸的两个节点分别在线粒体和胞质一侧。
- 发布内容扫描：`web/` 4 个文件里没有邮箱、姓名、学号；只用相对路径，没有外部请求。
- GitHub Pages：工作流运行 47738273668（`9a8026e`）build、deploy 均 success；同次推送的 check 运行 47738273747 success。线上 <https://siyuanj.github.io/biochem-metabolic-network/> 的 index.html、data.js、metabolic-network.html 均返回 200；线上 data.js 与本机构建只差 `build.generated` 时间戳（CI 用 UTC）。内置浏览器打开线上生长第 8 步正常显示，控制台无报错（21:55 EST 前后）。

### 3. 卡在哪
- 另一位组员的 GitHub 账号还没有。下一步：拿到后用 `gh api -X PUT repos/siyuanj/biochem-metabolic-network/collaborators/<账号> -f permission=push` 邀请。
- `quanshengjie604-beep` 的邀请仍需对方接受。

### 4. 还没验证的
- `GNGREV` 合并 6 步、线粒体 PEP 羧激酶途径不画，这两个简化是否符合老师预期。
- 调控方式的归类是我的判断：PFK-2 上胰岛素记为 hormonal、胰高血糖素记为 covalent（经 PKA 磷酸化），PEPCK 与葡萄糖-6-磷酸酶记为 transcriptional。
- 在线页面只在桌面浏览器看过，没在手机上看。

### 5. 要用户定的
- 无。（Pages 不需要公开仓库，已按私有处理；若以后确实想公开源码，需要先决定提交记录里的邮箱和作业原文怎么处理。）

## 2026-12-06 21:35 EST · 四个通路模块：呼吸链、β-氧化、脂质合成、糖原（Claude）

### 1. 这次做了什么
- 用户要求：“你先开始做 他们还没回复我”。我的判断：先做 A1 呼吸链、A2 β-氧化、A6 糖原、A7 脂质合成——这四个最需要自定义反应和取舍，也正好构成作业要求的“氧化与合成的协同调控”（丙二酸单酰辅酶 A 抑制肉碱酰基转移酶 I、糖原合酶与磷酸化酶的互逆调控）。在 GitHub 上认领了对应 issue。
- 新模块（`data/specs/`、`data/maps/`、`data/reactions/` 下各 4 个文件）：
  - `oxphos` 9 条：复合体 I–IV、ATP 合酶、两个转位酶、甘油-3-磷酸穿梭。
  - `beta_oxidation` 10 条：活化、肉碱穿梭、以软脂酰辅酶 A 为例的第一轮四步、其余 6 轮合并、ETF → Q。
  - `lipid_synthesis` 10 条（其中 `MDH`、`PYRt2m` 复用主图注释）：柠檬酸穿梭与苹果酸酶、ACC、脂肪酸合酶、胆固醇合成到甲羟戊酸。
  - `glycogen` 5 条：变位酶、UDP-葡萄糖焦磷酸化酶、合酶、磷酸化酶、脱支酶。
- 我的判断（建模简化，均已写进各反应的 `note`）：ATP 合酶按每个 ATP 3 个 H⁺（`ATPS3m`），加磷酸转运 1 个 H⁺ 合计 4 个，与教材 p. 757 一致；复合体 IV 用整数系数自定义（`CYOOm`）；复合体 II、线粒体甘油-3-磷酸脱氢酶、ETF 都画成把电子直接交给 Q（`SUCDQm`、`G3PQm`、`ETFQ16m`）；HMG-CoA 还原酶画在胞质（`HMGCOAR`）；糖原按“一个葡萄糖残基”计量；β-氧化十六碳中间物的分子式由我按反应推算，配平检查通过；肉碱返回那一步画出来是孤立的一段，已删去，改在 CAT II 的说明里写。
- 工具：新增反应类型 `kind: "lumped"`（多步合并成一步，不要求 EC、仍要求出处，图上画长虚线），改了 `tools/build.py`、`web/app.js`、`web/style.css`；新增 `tools/textbook_grep.py`（按栏重排后搜索本机教材全文，给出印刷页码）和 `tools/check_ec.py`（到 ExPASy 查 EC 编号的正式名称）。
- `data/coverage.json` 里建模前预留的临时编号改成实际编号：`GLCP→GLYP`、`GLGNS1→GLYS`、`CYOOm2→CYOOm`、`ATPS4m→ATPS3m`、`HMGCOARx→HMGCOAR`、`RBPC→RBPCh`、`PSII→PSIIred`、`PSI→PSIred`。
- `data/stages.json` 第 4 步的“呼吸链本身待补充”改为实际内容；新代谢物的中文名统一用“软脂酰”“肉碱酰基转移酶”，与已有步骤文字一致。
- 任务清单：标出四个已完成模块；给其余模块写明课件关键词要用的编号（如 A5 自定义 PEP 羧激酶用 `PEPCK`）；谷氨酰胺合成酶 `GLNS` 归 A4；抑制剂表改正为 Table 19-4；C1 改为用 `check_ec.py`。仍开着的 9 个 issue 正文按新清单刷新。删除 `data/specs/starters/`（改为引用已完成模块的 spec）。
- 用户给出一位组员的 GitHub 账号 `quanshengjie604-beep`，已发出协作者邀请（写权限）。邮箱用不到，没有写入任何文件。

### 2. 现在真实状态
- 提交：`9ae9bcd`（工具；`starters/` 的删除也在这个提交里）、`08aed1e`（四个模块，提交信息关闭 #1 #2 #6 #7）、`43287fa`（任务清单），已推送。CI 运行 47736467733（`43287fa`）success。issue #1、#2、#6、#7 已关闭，其余 10 个开着。
- `python3 tools/build.py --check --require-complete all`：6 个模块，82 个反应且注释全部完整，80 个代谢物，80 个反应配平已核算（其余 2 个是胞外交换），案例 2/10，课件关键词覆盖 16/31（此前 7/31）。
- 调控和数字逐条用 `tools/textbook_grep.py` 在教材原文里找到：受体控制 p. 760；每对电子 10/6 个质子、每个 ATP 4 个质子 p. 757；IF1 p. 760；甘油-3-磷酸穿梭 1.5 ATP p. 759；丙二酸单酰辅酶 A 抑制 CAT I、NADH 抑制 β-羟脂酰辅酶 A 脱氢酶、乙酰辅酶 A 抑制硫解酶、AMPK 磷酸化 ACC p. 679；ACC 受柠檬酸激活、软脂酰辅酶 A 反馈抑制、胰高血糖素和肾上腺素引起磷酸化 p. 841；HMG-CoA 还原酶为定向步骤 p. 869，AMPK、胰高血糖素、胰岛素、SREBP p. 870，他汀为竞争性抑制剂 p. 873；糖原磷酸化酶的级联、Ca²⁺、AMP p. 621，肝酶感受葡萄糖 Fig. 15-38，胰岛素经 PP1 p. 622，糖原合酶受 G6P、GSK3、胰岛素调控 p. 623-624。
- 27 个新 EC 编号在 ExPASy 均存在、未作废，正式名称与所写酶名逐一对得上（`tools/check_ec.py`，2026-12-06 21:35 EST 前后查询，结果缓存在 `.cache/ec/`）。
- 浏览器（内置浏览器，1500×900）：生长模式第 4、5、9、10 步，全图，`FAOXC140` 的长虚线和详情面板；控制台无报错。
- 组员邀请：`quanshengjie604-beep`，权限 write，状态为待接受（GitHub 邀请 id 349288505）。

### 3. 卡在哪
- 另一位组员的 GitHub 账号还没有。下一步：拿到后用 `gh api -X PUT repos/siyuanj/biochem-metabolic-network/collaborators/<账号> -f permission=push` 邀请。
- `quanshengjie604-beep` 需要在 GitHub 通知或邮件里接受邀请，才能看到仓库。

### 4. 还没验证的
- 调控的 `mode` 有几处是我的归类，教材没有直接写：丙二酸单酰辅酶 A 对 CAT I、软脂酰辅酶 A 对 ACC 记为 `allosteric`；Ca²⁺ 经磷酸化酶 b 激酶起作用记为 `covalent`。
- 没有画：三酰甘油和磷脂合成、甲羟戊酸之后到胆固醇、脂蛋白、糖原分支酶、肝脏葡萄糖-6-磷酸酶（归 A5）。第 10 步文字仍提到三酰甘油和脂蛋白。
- 新模块的排布只在 1500×900 的内置浏览器里看过；生成的地图没有在 Escher Builder 里打开过。
- `tools/textbook_grep.py` 按空白把每行拆成左右两栏，图周围的文字顺序可能错乱；它只用于找页码，结论仍需打开教材那一页确认。
- 06:30 一节第 4 项中主图 EC 编号、步骤与案例文字、主图其余调控未对照原文这几条仍然成立（C1、C2 两个 issue 负责）。

### 5. 要用户定的
- 另一位组员的 GitHub 账号。
- 剩下的任务怎么分给两位组员（建议先做 A4、A5、A8 和 C1、C2；案例 `etc_inhibitors`、`statins`、`ampk` 现在已可做）。
- 是否认可“校验和网页预览在本机运行、不上 UF”这条项目规则（见 06:30 一节）。

## 2026-12-06 06:42 EST · 补记：推送、CI、同学 issue、生成脚本实测（Claude）

这是下一节（06:30）里提到的补记。

### 1. 这次做了什么
- 推送到私有仓库 `siyuanj/biochem-metabolic-network` 的 `main`：`fb0b4f9`（框架）、`5bb0c68`（STATUS）、`964a575`（任务清单与起点 spec）。用户要求：开 GitHub 供协作。
- 任务清单里原来标“未核对”的反应编号全部查清并写回 `docs/12-06 同学任务清单.md`：硫解酶 `ACACT1m`；HMG-CoA 还原酶在模型里只有内质网腔和过氧化物酶体两个版本，清单改为给出自定义胞质版本的写法；果糖旁路 `KHK`、`FBA2`、`TRIOK`；乙醛酸循环 `ICL`、`MALS`（e_coli_core）；Calvin 循环 13 个和光反应 5 个编号（iRC1080）。
- 在临时副本里实测 `tools/new_map.py` 此前没用过的功能：自定义反应、自定义代谢物、`start_at`、四个方向、逆时针的环、重复运行不覆盖已填注释。全部正常。
- 新增 `data/specs/starters/oxphos.json` 和 `data/specs/starters/glycogen.json`：两个试过的起点 spec，给最需要自定义反应的两个模块用。我的判断。
- `CONTRIBUTING.md` 补两条：环至少 3 条反应；同一条反应只在一个模块里注释。
- 在仓库里建 5 个标签和 14 个 issue（A1–A11 各一个，案例一个，核对任务两个），正文由任务清单生成。“先做 / 可选”的划分是我的判断：A1、A2、A4–A8、C1、C2 标“先做”，A10、A11 标“可选”。

### 2. 现在真实状态
- `origin/main` 与本地一致，最新功能提交 `964a575`；仓库可见性 `PRIVATE`（`gh repo view`，2026-12-06 06:40 EST 查询）。
- CI（GitHub Actions 的 `check`）：运行 47644407687（`5bb0c68`）和 47644971971（`964a575`）均为 success。前一次的日志里校验输出最后一行是 `OK`，并生成了 187 KB 的单文件网页作为构建产物 `metabolic-network-html`。
- 任务清单 A1–A11 里的反应和代谢物编号用脚本对照模型重查一遍：RECON1 65 个、iRC1080 18 个、e_coli_core 6 个，缺失 0 个（2026-12-06 06:38 EST）。
- 起点 spec 实测结果（临时副本，没有并入仓库的模块）：`oxphos` 生成 8 条反应，`glycogen` 生成 5 条反应，配平检查全部通过；清单里建议的自定义反应 `HMGCOAR` 和 `THIOLm` 也通过配平检查。网页里看过这两个测试模块的全图显示和详情面板，控制台无报错。
- issue：<https://github.com/siyuanj/biochem-metabolic-network/issues>，编号 1–14，全部为 open。
- 本机预览服务仍在运行（http://127.0.0.1:8765），随本次会话结束而停止；之后用 `python3 tools/serve.py` 重新启动。

### 3. 卡在哪
- 组员还看不到仓库和 issue。下一步：仓库 Settings → Collaborators 里添加两位组员的 GitHub 账号（需要用户操作，或把用户名告诉 Claude 用 `gh` 添加）。

### 4. 还没验证的
- 06:30 一节第 4 项里除“未核对的反应编号”和“`new_map.py` 未用过的功能”两条已在本节解决外，其余仍然成立。
- iRC1080 里核酮糖-1,5-二磷酸、景天庚酮糖-1,7-二磷酸、质体醌、质体蓝素、光子没有分子式，光合作用模块（A10）里涉及它们的反应不会被配平检查拦住。清单已写明，并把 A10 标为“可选”。
- 两个起点 spec 只验证了能生成、能配平、能显示；排布是否好看、是否符合教材图的走向没有细看。
- CI 有一条警告：`actions/checkout@v4`、`actions/setup-python@v5`、`actions/upload-artifact@v4` 基于 Node.js 20，GitHub 目前强制改用 Node.js 24 运行。现在不影响结果，没有改动。
- C1、C2 两个核对任务的完成情况脚本查不了，只能靠 Pull Request 说明里的核对表。

### 5. 要用户定的
- 两位组员的 GitHub 用户名（加为协作者）。
- 任务怎样分给两位组员；“先做 / 可选”的划分是否合适。
- 是否认可“校验和网页预览在本机运行、不上 UF”这条项目规则（见 06:30 一节）。

## 2026-12-06 06:30 EST · 搭好框架：数据、校验、网页三种模式、同学任务（Claude）

### 1. 这次做了什么
- 用户要求：先搭框架、细节以后慢慢加；开 GitHub 仓库供协作；给同学留“肯定能做好、不用再验收”的任务；尽量用已有的整理结果。
- 数据层（`data/`）。我的判断：地图用 Escher 格式，主图直接用 Escher 的 `RECON1.Glycolysis TCA PPP`（43 个反应），化学计量和分子式取自 RECON1 模型；注释按 BiGG 反应编号单独存放。
- 校验与打包（`tools/build.py`）：核算配平、核对教材图号是否存在、检查必填字段、通路和步骤编号、案例引用、模块是否重叠；`--single` 生成离线单文件。
- 地图工具：`tools/new_map.py` 按一份反应列表生成直线或环形排布的地图，`tools/import_escher.py` 导入手画地图，`tools/models.py` 下载模型。我的判断：加这个生成脚本，是为了让同学和 agent 不用画图软件也能加通路。
- 网页（`web/`，原生 JavaScript，无依赖）：生长、全图、检验三种模式；标签按优先级自动摆位；有底色的区室（线粒体基质）；不同模块之间同一代谢物用虚线相连。
- 示范模块：尿素循环（7 个反应），从 spec 生成、填注释到校验通过的全过程。
- 同学材料：`CONTRIBUTING.md`、`docs/12-06 同学任务清单.md`（11 个通路模块、8 个案例、2 个核对任务，含位置分配）、`docs/ai-log/`、`.github/workflows/check.yml`。
- 规则变更（我的判断，见第 5 项）：`AGENTS.md` 与 `CLAUDE.md` 增加 5 条，其中一条写明本项目的校验和静态网页预览在本机运行、不上 UF 集群。
- `README.md` 增加运行方法、仓库结构、数据来源。

### 2. 现在真实状态
- 本地提交 `fb0b4f9`（框架）；远端 `origin` 为私有仓库 `siyuanj/biochem-metabolic-network`。推送结果和 CI 结果见本节末尾的补记。
- `python3 tools/build.py --check --require-complete all`（2026-12-06 06:30 EST 运行）：2 个模块，50 个反应且注释全部完整，57 个代谢物，48 个反应配平已核算（其余 2 个是与胞外交换的边界反应，不核算），案例 2/10 可用，课件关键词覆盖 7/31。
- 校验脚本的反向测试（在临时副本里故意改错）：13 种错误全部被拦下并给出定位信息，包括不存在的图号、出处格式错误、分子式改错导致不配平、未知通路或步骤、调控方式非法、EC 格式错误、缺中文名、模块重叠、重复注释、案例引用不存在的反应、代谢物未登记、枢纽代谢物不存在。生成脚本的 4 种错误输入也都给出了明确提示。
- 浏览器实测（内置浏览器，窗口 1200×750 与 1500×900）：生长模式第 0、1、2、3、4、5、6 步，全图模式中英文，Warburg 案例及其分步聚焦，反应与代谢物详情面板，离线单文件版本；控制台无报错。
- 教材原文核对过的调控：PFK-1（Fig. 15-16）、丙酮酸激酶（Fig. 15-21）、G6PD（Fig. 14-28）、三羧酸循环（Fig. 16-19 与第 655 页）、氨甲酰磷酸合成酶 I（Fig. 18-13 与第 708 页前后正文）、PRPP 合成酶（第 892、915 页）。
- 本机预览服务：`python3 tools/serve.py`，地址 http://127.0.0.1:8765。

### 3. 卡在哪
- 无技术阻塞。
- 内置浏览器的 `preview_start` 不能读取外置卷上的项目文件，所以预览服务改由命令行启动（`python3 tools/serve.py`），`.claude/launch.json` 已删除。

### 4. 还没验证的
- EC 编号全部是凭记忆填写，没有对照数据库。任务清单 C 类任务负责核对。
- `data/stages.json` 的 13 步文字和 2 个案例里的生化陈述，只核对了引用的图号存在，没有逐句对照教材。
- 主图里没有列在第 2 项的调控条目（己糖激酶、丙酮酸脱氢酶复合体等），出处图号存在，但没有逐条对照原文。
- 任务清单里标“未核对”的反应编号（硫解酶、HMG-CoA 还原酶、iRC1080 与 e_coli_core 的全部编号）。
- `tools/new_map.py` 只在尿素循环这一个例子上跑过；自定义反应、`start_at`、`up`/`down`/`left` 方向、逆时针的环都没有实际用过。
- `tools/import_escher.py` 重构后只通过 `new_map.py` 间接运行过，命令行入口没有重新跑。
- 生成的地图没有在 Escher Builder 里打开验证过。
- 网页只在 Chromium 内核的内置浏览器里看过；Safari、Firefox、手机宽度、打印效果都没有试。模块增多之后的性能没有测。
- `data/textbook_figures.json` 含教材图题的前 60 个字符。仓库是私有的；如果以后改成公开，需要先去掉图题只留编号和页码。
- 提交方式三问仍未解决（是否每人各交、网页能否作附件、是否须交 PDF 或 Word）。

### 5. 要用户定的
- 是否认可“本项目的校验和网页预览在本机运行、不上 UF”这条项目规则（我的判断：没有计算任务，已写入 `AGENTS.md` 与 `CLAUDE.md`；不认可就删掉这一条）。
- 组员的 GitHub 用户名：仓库是私有的，需要你把他们加为协作者，他们才能看到任务和提交。
- 任务怎样分给两位组员（任务清单目前没有指定人）。

## 2026-12-06 05:31 EST · 定方向并写整体规划（Claude）

### 1. 这次做了什么
- 用户决定：代谢网络是本手，要串起整门课的内容；在其上做 A（从零长出一个细胞）和 B（把网络搞坏）。
- 读各章课件末尾的 Keywords 页（Ch13–Ch22）与 Ch23 第 82 页，作为网络覆盖度清单。
- 新建 `docs/12-06 整体规划 网络+生长+扰动.md`：三幕主线（建/全/验）、按章范围表、A 的 13 步、B 的 9 个案例、数据格式草案、成品、分工、时间表、验收。除方向外均为我的判断。
- 其余六个方向（C–H）与示踪、检索、总反应式、词根拆解降为可选项。我的判断。

### 2. 现在真实状态
- 只有文档，无代码、无数据、无 Git 仓库。
- 规划中的生化细节（13 步的冲突与调控、案例机制）尚未逐条对照教材页码。

### 3. 卡在哪
- 无技术阻塞。下一步：冻结数据格式，做第 1–3 步样例。

### 4. 还没验证的
- 13 步与 9 个案例里的每条生化陈述都需教材页码核对；标了“待核对”的三处（高果糖、遗传病页码、化疗药靶点）优先。
- 第 12 步“四种协调办法”的归纳需对照教材 Ch13、Ch15 原文。
- 约 150 条反应、8 天完成的工作量估计未经原型验证。
- 提交方式三问仍未解决（是否每人各交、网页能否作附件、是否须交 PDF/Word）。

### 5. 要用户定的
- 是否由我先做数据格式和前三步样例。
- 组员名单与工作包认领。

## 2026-12-06 00:29 EST · 重新发散构思（Claude）

### 1. 这次做了什么
- 用户决定：不一定按 `docs/12-05 生化大作业思路.md` 来，要求自由 brainstorm。该文件降为备选。
- 读了 `Ch23.pptx`、两份 Introduction 课件和教材文本，提取老师的课程目标、研究方向和可引用素材（见新文档第 0 节）。
- 新建 `docs/12-06 大作业brainstorm.md`：八个方向（A 增量建网、B 扰动病例、C 代谢语法、D 导航、E 经典实验、F 能量地形、G 游戏、H 可计算）加两个通用加分项。我的判断。
- 推荐 A 为主线、B 收尾、C 视时间加入。我的判断，未获确认。

### 2. 现在真实状态
- 只有文档，无代码、无数据、无 Git 仓库。
- 教材文本检索（`6th Edition textbook.pdf` 经 pdftotext）：Knoop、Shemin 命中 0 次；Buchanan 嘌呤示踪、Bloch 胆固醇、futile/substrate cycle、glyoxylate cycle、β-氧化与琥珀酸→草酰乙酸同序列均有原文。

### 3. 卡在哪
- 方向未定。下一步：用户与组员从八个方向里选主线。

### 4. 还没验证的
- 八个方向的工作量与风险都是估计，未做原型。
- 方向 E 的部分史实不在教材内，需另找出处。
- 12-05 章节列出的三条未验证项仍未解决（提交方式、是否每人各交、网页能否作附件）。

### 5. 要用户定的
- 选哪个方向作主线。

## 2026-12-05 21:04 EST · 读取大作业并提出主线（Claude）

### 1. 这次做了什么
- 用网络学堂 CLI 读取本学期课程与作业（只读），定位“Comprehensive homework”。用户要求。
- 下载作业附件到 `资料/网络学堂/Comprehensive homework.docx`，并保存页面说明；`learn download` 下载了课程全部课件、教材和文献到网络学堂下载根目录。我的判断：课件对核对网络内容有用。
- 新建 `README.md`、`AGENTS.md`/`CLAUDE.md`（正文一致）、`docs/12-05 生化大作业思路.md`。我的判断。
- 提出主线：同一份带原子映射、化学计量和调控信息的反应库；结构/物质/能量/信息四类问题对应网络、示踪、总反应式、调控状态；讲述线为“一个葡萄糖分子的 24 小时”。我的判断，待小组确认。

### 2. 现在真实状态
- 作业：截止 2026-12-14 23:59 北京时间（网络学堂 jzsjStr），状态未交（2026-12-05 查询）。
- 附件 SHA-256 `c6aa817864e228e674fd455569953d590d15da503ee78ba250ac3b8b0a062dc5`，13032 字节；与 `learn download` 下载到 `/Volumes/Work/课程/网络学堂/生物化学(2)(英文)/homework/Comprehensive homework/` 的副本一致。
- 课程资料目录 56 个文件，约 300 MB（含 `6th Edition textbook.pdf`、各章 pptx、`Summary-I.pptx`）。
- 尚无代码、无 Git 仓库。

### 3. 卡在哪
- 无技术阻塞。小组需先确认主线与分工，才能冻结数据格式。

### 4. 还没验证的
- 网络学堂“每人独立完成一份作业”与附件“鼓励组队、列全部成员”是否意味着每人各交同一份小组作业。
- 交互网页能否作为附件提交、是否需同时交 PDF。
- Fig. 15-1 以外老师是否有偏好的网络呈现形式（未读 Ch23 课件和 Guide book）。

### 5. 要用户定的
- 是否采用本主线与优先级（P0 网络+调控+报告；P1 检索/总反应式；P2 示踪；P3 名称拆解）。
- 组员名单与分工。
- 课程网页项目的构建与浏览器预览是否在本机进行（全局规则默认计算放 UF，但网页预览需要本地浏览器）。
