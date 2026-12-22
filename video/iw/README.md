# 响指动画与课程片尾

本目录的 Blender 和 FFmpeg 脚本生成独立响指动画和课程片尾，保留原有的 Remotion 影片和课件。使用用户提供的 [realcgi12 角色工程](https://www.cgtrader.com/free-3d-models/character/sci-fi-character/thanos-from-avengers-infinity-war) 和校服参考截图。素材、成片和带贴图的工程保存在项目私有目录，均不放进 Git。

## 特写版片尾（当前交付）

在战甲版工程 a1 的副本上改时间和运镜，角色、动作、灯光不变，总长仍为 9.6 秒，响指仍在第 270 帧。

| dist/video/ 下的文件 | 用途 |
| --- | --- |
| `Thanos-Closeup.mp4` | 9.6 秒，288 帧 |
| `BiochemistryOS-Closeup-Finale.mp4` | 14.4 秒，含署名与二维码，432 帧 |
| `BiochemistryOS-Closeup.mp4` | 67.2 秒整片，2016 帧，PPT 第 2 页用的就是它的 720p 版 |
| `Thanos-Closeup.blend` | 三维段第 36–287 帧 |

- `closeup.py` 用保单调的三次曲线重排时间。五颗宝石落在第 72、78、84、90、96 帧（原来 90–126，每 9 帧一颗），中央宝石第 108 帧点亮（原来 144）。省下的 36 帧给捏指和滑脱：第 202–252 帧捏住，第 252–270 帧以约一半速度滑脱，第 270 帧以后保持原速。
- 镜头第 146 帧拉远到位，第 160–250 帧连续推近到拇指与中指的接触点。画面宽度从约 0.51 收到 0.25（场景单位），焦距 66 mm，光圈 f/2.8，焦点落在接触点，脸和星空虚化。响指后镜头轻微后弹。
- `score.mjs` 的 `closeup` 模式把钟音对到新的落位帧。第 216 帧起琶音停下，只留三次低频心跳（216、234、252）和滑脱的摩擦声，然后是响指。
- 重建沿用下文战甲版的 `submit` 数组和检查步骤：`sound.sh closeup`，`closeup.sh a3 <试渲帧>`，`render.sh a3 100 16 armor`，`finish.sh a3 final closeup`，`review.py a3 closeup`。a1 只读，不会被改动。

## 原版战甲与加速版片尾

这一版沿用已经调整过的左腕与手套比例，是特写版的起点。用 `armor.py` 在副本中恢复用户上传模型的原身甲、双臂、星云和冷暖轮廓光，移除校服和教室。成片均为 1080p、30 fps、H.264、双声道 AAC，无台词。

| dist/video/ 下的文件 | 用途 |
| --- | --- |
| `Thanos-Armor.mp4` | 9.6 秒，含五个图标变宝石和响指，288 帧 |
| `BiochemistryOS-Armor-Finale.mp4` | 14.4 秒，含原有 4.8 秒署名与二维码，432 帧 |
| `BiochemistryOS-Armor.mp4` | 67.2 秒，前 52.8 秒功能演示原速播放，2016 帧 |
| `Thanos-Armor.blend` | 三维段第 36–287 帧，默认打开第 216 帧。图标过渡、混音、闪白和署名由后期合成 |
| `Thanos-Armor.png` | 第 259 帧，响指前的手势 |

动画缩短一小节。脚本按 `beats` 映射重新采样骨骼、表情、宝石、光照和摄影机曲线。五颗宝石落在第 90、99、108、117、126 帧，中央宝石在第 144 帧点亮。第 185 帧拉远完成。拍响前最后 6 帧和回弹保留原速，第 270 帧为响指，在短片中为 9.0 秒，整片中为 61.8 秒。配乐仍为 100 BPM，单独调整入槽、转腕、响指及片尾的音乐时间。

## 保留的校服版

文件放在项目的 `dist/video/`。三条视频都是 1920×1080、30 fps、H.264、双声道 AAC，无对白和旁白。

| 文件 | 用途 |
| --- | --- |
| `Thanos-School.mp4` | 独立 12 秒，五个应用变宝石、飞入手套、拉远、打响指 |
| `BiochemistryOS-School-Finale.mp4` | 16.8 秒，结尾保留原片的二维码和署名 |
| `BiochemistryOS-School.mp4` | 69.6 秒，前 52.8 秒是原项目的功能展示 |
| `Thanos-School.blend` | 可编辑的三维镜头，44–359 帧，默认停在 265 帧。用 Shift + 左箭头回到开头，空格播放。图标变形、混音、闪白以及二维码在合成时加入 |
| `Thanos-School.png` | 响指前的 1080p 定帧，取自第 331 帧 |

## 校服版动作与控制

- 0–43 帧用原片的应用图标变形。44–55 帧按原来五个图标的中心过渡到三维宝石。117、126、135、144、153 帧依次落位。171 帧点亮居中的金色宝石。174–224 帧用同一台摄影机拉远，教室和校服进入画面。
- 眨眼、皱眉、侧目和不对称笑容使用 `Body` 与眼球的形态键。`Titan • performance` 控制手臂与五指。`direct.py` 以指腹采样点拟合捏合姿态。342 帧中指滑向掌心，指尖放电。短片中对应 11.4 秒，在整片中对应 64.2 秒。
- `refine.py` 接回表情并处理焊接、细分、棱面宝石和手套倒角。`uniform.py` 依据原头部与耳朵的 UV 边界遮住旧衣甲，重建蓝白校服。胸身宽度取首版的 71.6%，护腕到指尖以肘为中心缩到原来的 81%，头部放大 4.5%。`school.py` 同步变换宝石、发光点和摄影机。
- `drape.py` 在布面上构造拉伸褶、堆褶和领尖下垂。抬臂、呼吸、回弹写入形态键。阻尼振子每秒积分 120 次。没有布料碰撞缓存。大幅改变姿态后要复查衣领、袖口和手套。
- `arm_path.py` 从穿好校服的 s10 工程生成 s13。按原模型的 `wrist_CTRL_JNT_01` 位置恢复独立左腕，使护臂跟前臂、手掌跟腕骨、五指从腕骨延伸。以前臂与上臂共同确定的平面为旋转基准，手背先展示宝石，随后转到能看见指腹的位置。绿色宝石随拇指根部运动，其余五颗随手掌运动。镜头、珠光、指尖闪光和袖口一起校正。
- `check_arm.py` 逐帧核对骨骼层级、长度、角度变化、指根取景和落位后的宝石中心。脚本中的限值是这个镜头的制作判据。改变镜头或姿势后应重新核对。
- `atmosphere.py` 固定种子 20261222。配乐沿用 `video/make_bgm.mjs` 的种子 20261210。声音和转场基于 6fe2029 的 1944 帧无声原片。若原片长度或配乐变更，需要重算时间点。

## 在 UF 重建基础工程与校服版

使用已有的 `BiochemistryOS/catalyst-1222` 工作目录。先核对现场配额、路径和文件摘要。将本目录、`video/make_bgm.mjs`、原片 `dist/video/BiochemistryOS-promo-silent.mp4` 和 `docs/media/qr.png` 保持相对路径同步。原工程放在 `iw/source/ThanosIW_Rig_V_T.blend`，SHA256 为 `20e3ba141f96138009c063116d50fadb7623fb7a53977b9c81284de84be7bb3d`。截图只用于目视参考。

以下是 Slurm 命令。先把 `UF_ACCOUNT` 设为自己的 Slurm 账号；本项目实际用的账号和目录只记在本机 `docs/backup/uf-local.env`（Git 忽略），不写进仓库。上一阶段成功且检查过输出后再进行下一阶段。已有的 v7 是校服版使用的起始工程。只有首次搭建或输入变化时才需要重新准备它。换版本时为新渲染选一个空目录，`frames.py` 会跳过已有的帧。

```bash
mkdir -p iw/{source,logs,tmp}
submit=(sbatch --parsable -A "$UF_ACCOUNT" -p hpg-default,hpg-turin -c 8 --mem=8G -t 00:10:00)
"${submit[@]}" video/iw/encoder.sh
"${submit[@]}" video/iw/sound.sh
cd iw
"${submit[@]}" ../video/iw/bake.sh v7 44,84,102,154,187,259,273,293,320,342,346
"${submit[@]}" ../video/iw/school.sh s10 263,225,333,167,345,49 38 4
"${submit[@]}" ../video/iw/repose.sh s10 s13 331,344,351,266,226,298,319,338,117,65,185,208 36 4
"${submit[@]}" --wrap="module load blender/402 && blender -b --factory-startup --disable-autoexec s13/Thanos-Snap.blend -t 8 --python-exit-code 2 -P ../video/iw/check_blend.py -P ../video/iw/check_arm.py"
render=$(sbatch --parsable -A "$UF_ACCOUNT" -p hpg-default,hpg-turin -c 8 --mem=5G --array=0-20 -t 00:08:00 -o logs/film-%A_%a.log ../video/iw/render.sh s13 100 8)
encode=$(sbatch --parsable -A "$UF_ACCOUNT" -p hpg-default,hpg-turin -c 8 --mem=14G -t 00:10:00 --dependency=afterok:"$render" --kill-on-invalid-dep=yes -o logs/export-%j.log ../video/iw/finish.sh s13 final school)
"${submit[@]}" --dependency=afterok:"$encode" --kill-on-invalid-dep=yes --wrap='module load python/3.11 && PYTHONPATH=$PWD/../env python3 ../video/iw/review.py s13'
```

Blender 4.0.2 的 Cycles 在 CPU 上渲染，8 个采样并降噪。原工程由更新的 Blender 版本保存，载入时禁用脚本执行。缺失的调试棋盘格不会打入副本。`encoder.sh` 使用项目私有的 imageio-ffmpeg 0.6.0 和 zxing-cpp 2.3.0。`finish.sh` 先在独立的作业目录内编码，再运行 `check.py` 检查帧数、格式、完整解码、音频峰值和二维码。

成片从 `iw/school-delivery/` 取回后比对 SHA256SUMS。将 `iw/s13/Thanos-Snap.blend` 和 `iw/s13/final/0331.png` 分别以 `Thanos-School.blend` 和 `Thanos-School.png` 为本地文件名取回。抽帧检视图保存在 `iw/s13/final-作业号/inspect/` 和 `iw/s13/proof-*.jpg`。

## 在 UF 重建加速战甲版

使用上述 `submit` 数组和已核对的 v7、s13 工程。只制作战甲时，校服版的整片渲染和导出可以跳过。以下从 catalyst-1222 目录开始，按阶段等待小样与检查通过。a1 是当前版本，重建时用空目录替换该名称。

```bash
"${submit[@]}" video/iw/sound.sh armor
cd iw
"${submit[@]}" ../video/iw/armor.sh a1
"${submit[@]}" --wrap="module load blender/402 && blender -b --factory-startup --disable-autoexec a1/Thanos-Snap.blend -t 8 --python-exit-code 2 -P ../video/iw/check_blend.py -P ../video/iw/check_arm.py"
"${submit[@]}" --mem=14G ../video/iw/finish.sh a1 smoke armor
render=$(sbatch --parsable -A "$UF_ACCOUNT" -p hpg-default,hpg-turin -c 8 --mem=5G --array=0-20 -t 00:08:00 -o logs/film-%A_%a.log ../video/iw/render.sh a1 100 8 armor)
encode=$(sbatch --parsable -A "$UF_ACCOUNT" -p hpg-default,hpg-turin -c 8 --mem=14G -t 00:10:00 --dependency=afterok:"$render" --kill-on-invalid-dep=yes -o logs/export-%j.log ../video/iw/finish.sh a1 final armor)
"${submit[@]}" --dependency=afterok:"$encode" --kill-on-invalid-dep=yes --wrap='module load python/3.11 && PYTHONPATH=$PWD/../env python3 ../video/iw/review.py a1 armor'
```

从 `iw/armor-delivery/` 取回视频并核对 SHA256SUMS。工程和定帧分别取自 `iw/a1/Thanos-Snap.blend` 和 `iw/a1/final/0259.png`。人工复核图见 `iw/a1/proof-*.jpg`。
