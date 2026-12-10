# 权圣杰的 AI 使用记录

## 我负责的部分

负责 A10 光合作用与 Calvin 循环，将光反应、碳固定和光调控绘入第 7 步。
负责 A11 乙醛酸循环，在第 8 步画完整闭环并说明异柠檬酸的分流。
负责 A12 光呼吸，画出叶绿体、过氧化物酶体和线粒体之间的回收过程。
负责 C3 词根词源和 C4 示踪预设的核对，记录证据、编号差异和待改项目。

## 2026-12-10 A10 光合作用与 Calvin 循环

- 工具和模型为 Codex、Python 和 Lehninger 第 6 版。关键要求是按 12 月 7 日第一组任务说明完成本地交付，发 PR 前等授权。
- AI 核对教材 Fig. 19-58、19-59、20-4、20-7、20-9、20-10、20-14 和 20-17 至 20-20，写反应规格、注释和双语名称，用 `tools/new_map.py` 生成 18 条反应的地图。以 iRC1080 公开条目的反应编号和部分方程为依据。完整模型下载超时，规格文件显式记录教材的展示方向和下述光反应差异。[iRC1080](https://biggdata.ucsd.edu/models/iRC1080)
- 教材核对包括 Rubisco 的羧化和活化（Fig. 20-7、20-8）、每净生成一个丙糖磷酸的 9 ATP 与 6 NADPH（Fig. 20-14）、四种 Calvin 循环酶的硫氧还蛋白调控，以及 FBPase 的 pH 和 Mg²⁺ 响应（Fig. 20-18、20-19）。
- 脚本配平覆盖 RuBP 和景天庚酮糖二磷酸的相关反应。AI 另按 Fig. 19-58 检查了脚本跳过的 `PSIIred`、`CBFC`、`PSIred`、`FNORh`。PSII 每生成一分子 O₂ 转移四个电子，两个 PQ/PQH₂ 参与转换。b₆f 每氧化一份 PQH₂ 还原两个 PC。PSI 每个 PC 转给一个 Fd 一个电子，FNR 每生成一份 NADPH 需要两份还原型 Fd 和一个质子。ATP 合酶沿用 iRC1080 的每个 ATP 转运四个质子的近似。PQ、PC、Fd 和光子按电子载体或光量子处理。完整的分子式检查仍无法覆盖这四条反应。
- 权圣杰的人工核对尚待补记。重点核对图上的光反应质子方向，以及模型和教材的 FNR 当量差异。

## 2026-12-10 A11 乙醛酸循环

- 工具和模型为 Codex 和 Python。关键要求是“画出完整循环”。
- AI 按 Fig. 16-22、16-24、16-25 和 pp. 641–642、657–659 核对六条反应。由草酰乙酸经柠檬酸、顺乌头酸、异柠檬酸、乙醛酸和苹果酸回到草酰乙酸，ICL 处输出琥珀酸。注释区分教材所讲的细菌分流调节和萌发种子中的用途。
- 反应式来自 e_coli_core 的公开条目，区室沿用该模型的胞质。苹果酸脱氢酶在第 8 步模块用 `MDH_glyoxylate` 标识，便于单独分配生长步骤。权圣杰的人工核对尚待补记。[e_coli_core](https://biggdata.ucsd.edu/models/e_coli_core)

## 2026-12-10 A12 光呼吸

- 工具和模型为 Codex 和 Python。关键要求是“做了吧”，包括可选 A12。
- AI 按 Fig. 20-20 至 20-23 生成 12 条反应和区室间净转移，沿用适合的 iRC1080 编号。按教材的高等植物路线写乙醇酸氧化酶产 H₂O₂，并合写线粒体的甘氨酸裂解和丝氨酸羟甲基转移。Rubisco 注释简述 C₄ 植物提高局部 CO₂ 的方法。
- 权圣杰的人工核对尚待补记。重点核对三类区室和氧化酶与衣藻模型的差异。细胞视图的区域配置由总项目负责，当前部分类囊体及细胞器之间的反应仍有未分配区域提示。

## 2026-12-10 C3 词根词源核对

- 工具为 Codex、教材全文检索、英语词源词典和 IUPAC 命名资料。关键要求是逐条检查缺少 `ref` 的说明。实际范围是 74 条，包含新加的 `phor`。
- 改写或补据的 45 条为 `di`, `bis`, `bi`, `iso`, `trans`, `pyro`, `ubi`, `hydrat`, `carboxyl`, `carbam`, `amid`, `phor`, `aldehyde`, `lacton`, `meth`, `propion`, `acyl`, `glucon`, `rib`, `sedo`, `lact`, `pyruv`, `citr`, `aconit`, `succin`, `malon`, `male`, `fol`, `chrom`, `flav`, `ferredoxin`, `redoxin`, `nucle`, `sid`, `tide`, `enzyme`, `ur`, `inosin`, `ornith`, `carnit`, `ine`, `ate`, `ic`, `yl`, `oyl`。其中 20 条补了教材图号或页码。词典核对结果与来源记在本记录。
- 29 条保留原说明为 `dec`, `de`, `homo`, `mer`, `form`, `acet`, `but`, `glycer`, `fruct`, `erythr`, `xyl`, `ul`, `fumar`, `mal`, `oxal`, `gentis`, `protein`, `aden`, `guan`, `cyt`, `thym`, `xanth`, `orot`, `ser`, `citrull`, `cyst`, `fer`, `loc`, `gen`。
- 基础词素和命名按教材 pp. 549、577、641–642、687、709–710、735–736、916，及 Fig. 13-27、17-8、19-58、20-19，同时查科学词根表和系统命名。例子包括 `di/bis` 的磷酸连接区别、`hydrat`、`de`、`trans`、`homo`、`carboxyl`、`acyl`、`glucon`、`ul` 和化学后缀。[McGill 科学词根表](https://www.mcgill.ca/redpath/files/redpath/Greek_and_Latin_Terms_In_Science.pdf) · [IUPAC 有机命名](https://iupac.qmul.ac.uk/BriefGuide/organic.html) · [IUPAC 糖类命名](https://iupac.qmul.ac.uk/2carb/11n12.html)
- 化合物名称核对包括 `acet`、`but`、`form`、`glycer`、`fruct`、`rib`、`lact`、`pyruv`、`citr`、`aconit`、`succin`、`fumar`、`mal`、`male`、`malon`、`oxal`、`sedo` 和 `fol`。methyl 的来源改为先经 methylene，ornithine 的鸟源关联改为鸟尿酸。将缺少可靠出处的若干“首次”叙述改成名称或反应关系。[Etymonline 的 ribose](https://www.etymonline.com/word/ribose) · [Etymonline 的 methylene](https://www.etymonline.com/word/methylene) · [苹果酸、马来酸和丙二酸的命名史](https://pubs.acs.org/doi/10.1021/ed084p924) · [ornith-](https://www.affixes.org/ornitho-.html)
- 核酸和氨基酸用语对照教材 pp. 281–288、912–916 和词典。重点复核 `nucle`、`sid`、`tide`、`aden`、`guan`、`thym`、`inosin`、`ser`、`citrull`、`cyst`、`carnit`。少数发现史细节仍宜由组员复看，尤其 `gentis`、`orot` 的原始分离叙述。[核苷和核苷酸命名](https://onlinelibrary.wiley.com/doi/pdfdirect/10.1002/0471142700.nca01ds00) · [CNRTL 的 sérine](https://www.cnrtl.fr/etymologie/s%C3%A9rine) · [Citrulline 与西瓜](https://discovery.ucl.ac.uk/id/eprint/1317394/) · [BMJ 的 carnitine](https://blogs.bmj.com/bmj/2018/03/09/jeffrey-aronson-when-i-use-a-word-carnitine/)

## 2026-12-10 C4 示踪预设核对

- 工具为 Codex、`tools/tracing.py` 和 Lehninger 第 6 版的图、习题及书后简答。AI 逐一运行 15 个预设。构建脚本通过项目内设定的 46 项预期。下表记录与教材对照得到的编号、条件和覆盖差异。转给 siyuanj 后再由他修改示踪数据。
- 权圣杰的人工核对尚待补记，建议优先复看表中 `glu_urea` 的范围差异，以及 `palmitate` 的标签含义。

| 预设 | 教材 | 核对 |
| --- | --- | --- |
| `glc1` | Ch. 16 #18，AS-18 | 首次到达 FBP C1、GAP C3、PEP C3、乙酰-CoA C2、α-KG C4、OAA C2/C3 相符。柠檬酸在答案是 C4，在项目是 C2，指乙酰来源臂的同一个亚甲基。建议在展示中并列两套编号。 |
| `triose` | Ch. 14 #9，AS-15，Fig. 14-7 | GAP C1 直接并入 FBP C4，经 TPI 和醛缩回流也可到 FBP C3。题答直接指出 DHAP C1，项目把该原子叫 DHAP C3。预设可加这条编号对应。 |
| `bicarb` | Ch. 14 #20a，AS-16；Ch. 16 #17，AS-18 | PC 首先把标记放入 OAA C4。直接经 PEPCK 时脱去该碳。OAA 经对称琥珀酸平衡后可标到 C1，继而到 PEP C1 和葡萄糖 C3/C4。尿素羰基是网络扩展，可另引 Fig. 18-10。 |
| `pyr1` | Ch. 14 #20b，AS-16；Fig. 16-7 | PEP C1、葡萄糖 C3/C4 与图答相符。PDH 释放标记 CO₂ 是并行支路。 |
| `pyr3` | Ch. 16 #16，AS-18；Fig. 16-7 | α-KG C4、首轮 OAA C2/C3 相符。后续 CO₂ 的首达步数依赖项目允许的支路，不能当作实验轮数。 |
| `acetate1` | Box 16-3，p. 648；Fig. 16-7 | 乙酰来源羧基进入 α-KG C5，第一轮先到琥珀酸羧基，后续才可能进 CO₂。项目步骤先后相符。 |
| `propionate` | Ch. 17 #24，AS-20；Fig. 17-12 | 正确位置是琥珀酰-CoA 靠硫酯的一侧的亚甲基。教材从游离羧酸端数为 C3，项目从硫酯羰基数为 C2。下游 OAA C2/C3 相符。 |
| `palmitate` | p. 574、Fig. 16-7 | 模型经 β-氧化产生标记乙酰-CoA，开放网络里还可把标签传入葡萄糖。教材该页的结论是哺乳动物不能从乙酰-CoA 净合成葡萄糖。建议把葡萄糖带标记写作路径推算，并保留无净合成的说明。 |
| `fas` | Ch. 21 #1，AS-25 | 标记 acetyl-CoA 产生 malonyl-CoA C1/C2，并在题设未标记的 malonyl-CoA 池条件下使棕榈酸 C15/C16 被标记。网页步数是模型传播次序。 |
| `bloch` | Fig. 21-32、21-33，p. 860 | 三个乙酰单位构成甲羟戊酸骨架，羧基来源碳为 C1/C3/C5。图支持总体碳来源。窗口内 C1 首达和第 10 步是模型判据。 |
| `glu_urea` | Ch. 18 #16，AS-21，Fig. 18-10 | 教材答尿素两 N、琥珀酸两个羧基、精氨酸胍基两端 N、瓜氨酸末端氨甲酰 N、天冬氨酸氨基 N 和两个羧基，鸟氨酸不带标。模型的首达尿素和琥珀酸一致，但开放网络另经 ORNTArm 标记鸟氨酸，并将该 N 传到瓜氨酸。建议为题设限定反应集合或明确写成开放网络扩展，同时在教材版预期增加鸟氨酸、瓜氨酸、精氨酸及天冬氨酸后续羧基的检查。 |
| `gly_purine` | Fig. 22-34，p. 912 | 甘氨酸供嘌呤 C4、C5、N7，IMP 与 GMP 保留这些位置。 |
| `gln_amide` | Fig. 22-34、22-38，pp. 912–916 | 谷氨酰胺酰胺 N 直接贡献嘌呤 N3、N9，GMP 外环 N2、CTP 外环 N4 和 UMP 环 N3。预设已有 N3 等判据，建议把直接的 IMP N9 也列入。 |
| `succ_orot` | Ch. 22 #14，AS-26–27；Fig. 22-38 | 书后结构图标明乳清酸 C4/C5/C6 及外侧羧基。脱去外侧羧基后 UMP 环仍标记 C4/C5/C6，C2 来自氨甲酰磷酸。模型首达一致。 |
| `ser_dtmp` | Fig. 18-17、22-47，pp. 714、920 | 丝氨酸 C3 进入亚甲基四氢叶酸再到 dTMP 的甲基，甘氨酸保留丝氨酸 C1/C2。模型结果相符。 |


## 本地交付校验

- Python 完整构建校验通过，最终一行为 `OK`。生成了离线单文件。内置浏览器打开了三个模块的详情和生长第 7 步，控制台无错误。
