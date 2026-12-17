# CS440 动作重定向 · 复现与答辩记录

2026-12-16 至 2026-12-18，UTC+8。基线 [5c2db16](https://github.com/Wilson960213/cs440-motion-retargeting/commit/5c2db16e8deedcde7ebfd24bf964a2ca694266c9)。分支 `codex/defense-motion-lab`。只开一个草稿 PR，保留 main。按 [课程说明](docs/course_requirements.md) 先准备 12/18 展示，再交 12/20 报告。

**答辩入口**　[草稿 PR #9](https://github.com/Wilson960213/cs440-motion-retargeting/pull/9) · [新版 12 页 PPT](docs/CS440_Defense.pptx) · [手卡](docs/defense_guide.md) · [第 10 页配套 20 秒视频](results/defense/contact.mp4) · [8 页报告](docs/cs440_final_report.pdf) · [独立复核](review/CS440_Review.md) · [复核证据](review/CS440_Review_Evidence.zip)。12 月 18 日从[答辩与提交](docs/README.md)进入。[逐项验收](docs/closeout.md)记录限制，阶段 27 记录课件画面，阶段 28 记录目录与打包操作。此前阶段保留原始实验、命令及当时的演示安排。

## 阶段 0 · 环境与复核 ✅

- [x] 检查提案、8 个 issue、代码、PDF、12 页幻灯片及备注、实时播放数据、既有视频联系表。#8 的 Pillow 与合成回归已有更新，真实资产仍需独立复跑。
- [x] Windows x64，Ryzen 7 9800X3D、RTX 5070 12227 MiB，驱动 617.42。D 盘独立环境，未改系统 PATH 或全局 Blender 设置。Python 3.13.14、bpy 与 Blender 均为 5.1.2，FFmpeg 9.0.2。Blender 枚举到 CUDA 与 OPTIX。
- [x] Python 3.12 单独安装 [MCP for Blender](https://github.com/ahujasid/mcp-for-blender) 2.6.7。只在临时 Blender 进程内启用插件，绑定 127.0.0.1:19876，关闭遥测。首次断言错误地匹配 objects，按实际 Scene 文本格式修正。复测 13 个工具，get_scene_info 返回 3 armature、15 mesh、1 camera，测试后退出。MCP 用于现场检查，批处理用 bpy。
- [x] 合成测试 14 项通过。独立目录重跑 Xbot E1/E2/E3/E4 共 45/75/10/12 行，逐字段检查，忽略耗时，最大绝对差 3.18e-9。E2 每级 m2 只含 13/15 项。run/chibi、run/longleg 没有连续支撑帧，E3 的 run 五档全缺，保持 NaN。E4 只有 walk/chibi。
- [x] 复核 Web 3×15 段、22 骨骼、四元数和髋位移数组。最大单位长度误差 < 3.1e-7。Salsa 首尾髋部差 177.4°。动画展示 11 段 881 帧，旧 meta.json 含 11 个机器绝对路径。

### 复现命令 · PowerShell，仓库根目录

可从干净克隆运行。下文 D 盘位置可整体替换，需 uv 与相应 Python。便携版 [Blender ZIP](https://download.blender.org/release/Blender5.1/blender-5.1.2-windows-x64.zip) 按[官方校验表](https://download.blender.org/release/Blender5.1/blender-5.1.2.sha256) 验证后解压到 D:\CS440，实测 SHA256 为 `345bedea7b0acf7cc9666423d8553f9129622aea34ded65c23e8cb70f83f14ff`。

```powershell
$home440='D:\CS440'
$py="$home440\venv\Scripts\python.exe"
$bl="$home440\blender-5.1.2-windows-x64\blender.exe"
$mpy="$home440\mcp\Scripts\python.exe"
$env:UV_CACHE_DIR="$home440\cache"
$env:BLENDER_USER_RESOURCES="$home440\user"
$env:PYTHONUTF8='1'
$env:DISABLE_TELEMETRY='true'
# 仅首次安装
uv venv "$home440\venv" --python 3.13
uv pip install --python $py -r scripts/defense/windows-py313.lock
uv venv "$home440\mcp" --python 3.12
uv pip install --python $mpy mcp-for-blender==2.6.7
# 日常复核
& $py tests/smoke_test.py
& $py scripts/defense/audit_baseline.py
& $py scripts/defense/reproduce.py "$home440\baseline"
& $mpy scripts/defense/mcp_probe.py $bl results/blender_anime/anime_showcase.blend
```

### 分析与验收顺序

1. **实验与演示统一。** 实测 GLB 评估场景 24 fps，walk 24 帧，run 17 帧。演示预设 30 fps，Xbot walk 30 帧。旧演示腿/臂/头为 0.55/0.74/1.38，实验为 0.50/0.60/1.90。旧 FULL 只展示逐帧贴地。VRoid 展示采用另一套骨架映射与接触插值。提案的 jump/turn/wave 被 idle/agree/headShake 替换，不能把展示当作量化证据。
2. **研究深度。** L0–L4 使用相同比例。L1 仅根高度，L2 为支撑脚漂移中位数推算的定速平移，L3 为自写 CCD 水平锁踝，L4 按最低脚顶点贴地。原 m2/m3 直接测约束对象，m4 混合弧度和归一化距离。补充独立于踝目标的脚底观测、固定接触窗口、姿态开销及失败样本。参考 [Kovar 等的足滑清理研究](https://research.cs.wisc.edu/graphics/Gallery/kovar.vol/Cleanup/)。不宣称提出新 IK。飞行动作不可直接套全帧贴地。
3. **工程风险。** src/io/bpy_loader.py 原 131 行调用缺一个参数，Euler 与旋转向量混用。旧 travel_m 是估计量，L0 也有 12 行非零。旧 demo 的 height_m 记录最高点，Xbot 1.878 m 减 0.368 m 才是当前高度。报告 HTML 硬编码，QA 分配合计 675 s。CI 只覆盖合成路径。
4. **发布边界。** 新研究数据另存。原始帧、中间网格、环境和来源未确认的新资产不进 Git。VRM 元数据标记 Other，公开发布前需逐项核对使用条件。保留课程归属，组员复核陈述和 AI 使用披露。

## 答辩版本任务清单

- [x] 同源动作研究、独立测量、实测故障与新测试
- [x] 显卡小样、画面检查、可离线播放的对照短片和 Blender 场景
- [x] 修复播放与可复现性问题，检查答辩内容、时长、数据一致性
- [x] 最终复查、草稿 PR 与可下载文件

## 阶段 1 · 鞋底滚动修正与跨角色实验 ✅

阶段 0 已推送 [4410c48](https://github.com/Wilson960213/cs440-motion-retargeting/commit/4410c48)，后续提交见 [草稿 PR #9](https://github.com/Wilson960213/cs440-motion-retargeting/pull/9/commits)。

**排错。** 首次把长腿比例用到 Soldier 时，ToeBase 局部缩放超过 269 万倍。原因是脚趾斜向偏移令单轴解不可达，脚部轴缩放接近零。E5 采用正的等比局部缩放匹配骨段长度，并逐帧检查顶点与缩放范围。Soldier 还把世界竖直轴转到骨架的局部 Y，原 XY 锁定会拉错方向。现将世界法线变换到骨架空间再投影。Xbot 旧协议显式使用 legacy_scale，重跑 142 行仍通过，最大差 3.18e-9。冻结协议只用于重现旧 Xbot 表，不应套用到新角色。

**实验。** [study.py](scripts/defense/study.py) 使用 2 角色 × 2 动作 × 3 比例 × 4 方法，锁定同一采样和支撑窗口。raw 为未纠正，travel 为 L2，ankle 为 L4，roll 使用 L4 的 CCD 和贴地，仅调整水平锚点。对每一对连续支撑帧，以前一帧同侧脚部权重 >0.4 的顶点为候选。按顶点编号奇偶分组，各自取最低点以上 12 mm 范围。偶数组估计相对踝关节的局部滚动位移，按世界水平分量取中位数、反向累加到锚点，限幅 50 mm，支撑结束后重置。奇数组使用同一批顶点在两帧间的水平距离中位数评分。每组先平均帧对，再等权平均六组行走。

| 行走实验 | 未修正 | 根运动 | 固定踝 | 滚动锚点 |
|---|---:|---:|---:|---:|
| 鞋底位移 mm/支撑帧对 | 73.68 | 19.88 | 7.87 | 1.21 |
| 原踝位移 m2，按身高归一 | 0.49517 | 0.11699 | 0.00029 | 0.04716 |

**解释。** 80 个行走支撑帧对，六组均值均下降，平均降幅按两个总均值计算约 84.6%。允许踝关节移动，末端相对髋部偏移由 0.00299 增到 0.00319 身高。跑步只有标准比例可测，两角色共 5 对，仅作探索。奇偶顶点属于同一蒙皮且空间相关，支撑窗口来自算法，未人工标注真实接触，不能推断其他角色、手撑、跳跃或所有视觉偏好。结果详见 [48 行汇总](results/defense/surface.csv) 和 [逐对数据](results/defense/pairs.csv)。

```powershell
& $py scripts/defense/study.py "$home440\mesh"
& $py tests/defense_evidence.py
& $py scripts/defense/reproduce.py "$home440\recheck"
```

- [x] E5 与原协议分开保存。回归检查缺失值、逐对均值、共同窗口和接地误差。

## 阶段 2 · 可离线演示的三路对比 ✅

阶段 1 提交 [6bda943](https://github.com/Wilson960213/cs440-motion-retargeting/commit/6bda943)。[20 秒 MP4](results/defense/contact.mp4) 为 1920×1080、24 fps、H.264 yuv420p，无声方便讲解。0–5 秒原速与四倍慢放，5–11 秒为四组左脚支撑帧对，11–18 秒六组行走结果，最后 2 秒定格。画面数值来自 E5，不要与旧版 30 fps 的 root-only 视频混用。

- [x] 从实验回调保存逐帧变形网格。用形态键烘焙 3 个实测角色，每个 28,374 顶点 × 24 帧，保持原始根运动，只给每列加固定展示偏移。此场景支持逐帧查看和改灯光材质，重新求解请改 study.py。
- [x] RTX 5070 OptiX 单进程，8 采样预览两次，调整左列边距后正式渲染 2880×1620、40 采样、降噪，24 张约 188 秒。观察到一次 GPU 98%、显存约 5.2 GB、58°C。Blender 无法写系统缩略图，实际场景与帧均保存成功。重开 .blend 逐顶点复核，最大局部坐标差 5.96e-8 m。FFmpeg 解码 480 帧完整通过。
- [x] 只发布视频、静帧和构建脚本。可再生成的 .blend、NPZ、PNG 序列只留本机。

```powershell
$mesh="$home440\mesh"
$film="$home440\film"
& $bl -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/defense/studio.py -- $mesh $film preview
# 查看 preview_08.png 后再执行正式渲染
& $bl -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/defense/studio.py -- $mesh $film full
& $py scripts/defense/verify_scene.py $mesh "$film\contact.blend"
& $py scripts/defense/film.py $film
```

复现环境要求 OptiX GPU 及 Windows Arial 字体。无显卡的答辩电脑直接播放 MP4，或打开 [对照图](results/defense/comparison.jpg) 和 [数据图](results/defense/findings.png)。

## 阶段 3 · 播放与输入修复 ✅

阶段 2 提交 [8ebd6eb](https://github.com/Wilson960213/cs440-motion-retargeting/commit/8ebd6eb)。

- [x] 网页关闭循环时保留末帧，循环时增加 0.4 秒平滑首尾预览过渡，不改变烘焙姿态或 E5。此段是显示插值，观察原动作时关循环。45 组逐帧与端点回归通过。双击 start_web_demo.bat 使用本机 Python 启动，服务只监听回环，直接映射三套模型，避免旧模型副本。页面、脚本和三套 VRM 本机 HTTP 读取成功。旧动画元数据已改相对路径，帧数量不符时停止合成。
- [x] BVH 使用文件采样率和世界髋高，按静止骨骼基变换在 Blender 与 Y-up 旋转向量之间转换。修复离屏渲染参数数目与写姿态顺序。30 帧每根骨骼矩阵往返通过。另从测试骨架临时导出 FBX 并重导入，L0 输出 5 张流程测试帧。该样本没有角色蒙皮，不能代表任意第三方 FBX。此路径要求 Hips 为根且名称兼容 Mixamo，仍只携带根竖向位移。

```powershell
node tests/playback.mjs
& $py tests/bvh_roundtrip.py
& $py scripts/run_retarget.py --mode bvh --bvh assets/motions/mixamo/walk_test.bvh --prop chibi --out "$home440\tmp\bvh"
& $py scripts/serve_web.py
# 在浏览器打开 http://127.0.0.1:8137/ 后用 Ctrl+C 停止服务
```

## 阶段 4 · 现场材料与协作同步 ✅

- [x] 阶段 3 提交 [b7683bc](https://github.com/Wilson960213/cs440-motion-retargeting/commit/b7683bc)。[9e2fdae](https://github.com/Wilson960213/cs440-motion-retargeting/commit/9e2fdae) 更新演示稿与报告。期间 main 新增 4 次提交，已在 [ab26c49](https://github.com/Wilson960213/cs440-motion-retargeting/commit/ab26c49) 将上游 fef27a8 合入本分支，解决 PDF 与 HTML 冲突。沿用协作者的第 6 条 Kovar 引文，保留 13 条文献和相关工作。没有把答辩分支合入 main。
- [x] 首选 [CS440_Defense.pptx](docs/CS440_Defense.pptx)，12 页均有备注。旧 cs440_final_slides.pptx 保留为构建底稿，旧版第 11 页采样率不适用于答辩。新版第 10 页配合独立的 contact.mp4。已渲染检查页面和第 10 页数据，未在教室 PowerPoint 和投影仪上实测。9 分 10 秒安排包含视频，另有 50 秒缓冲。详见 [答辩手卡](docs/defense_guide.md)。
- [x] Chrome 临时配置导出 [7 页 A4 报告](docs/cs440_final_report.pdf)，检查版面与表 4。E5 段由 docs/e5_report.py 读 CSV 构建，原 E1–E4 正文保留手写内容。报告致谢已写明 Codex 辅助。需组员按课程规定复核实际分工与披露。
- [x] 包装检查会读取 PPT 备注、报告页型、均值和降幅、手卡时长，FFmpeg 完整解码确认 480 帧，验证 ZIP 校验码。按相同输入重建时，视频压缩与 GPU 浮点结果可能有细微差异。

```powershell
# 在仓库根目录，先用阶段 0 的环境变量
& $py docs/build_report.py
# 可选，用带 @oai/artifact-tool 的 Codex Node 环境从底稿生成预览，普通电脑直接打开成品即可。
# RUNTIME_NODE_MODULES 指向该运行时的 node_modules。预览使用纯文本备注，终版另做了格式与布局校验。
# 当时的脚本已更新，当前版本使用阶段 21 的三参数命令。
& $py scripts/defense/package.py "$home440\CS440_Defense.zip"
git log --oneline --first-parent -8
```

### 阶段 4 当时的后续计划（进度见阶段 5–10）

- [ ] 两位组员在演示电脑彩排一次，确认本地 MP4、投影与实际限时。课程平台提交由组员完成。
- [ ] 继续研究时优先采集新动作，独立标注脚跟和脚尖接触，检查膝部加速度和腾空动作。
- [ ] 将未覆盖的 VRoid 角色、匹配的第三方蒙皮 FBX 纳入定量评估，单独核对再分发条件。

## 阶段 5A · 评分范围与五档补偿

- [x] 以 7aaed94 为基线，用 6 组步行 × 5 档补偿复测。固定估计带宽只改变测量带宽，降幅范围 79.7%–85.4%。比较膝角变化，发现短腿 Soldier 的第 5 帧突变。详见[复测步骤](docs/xx-contact.md)与[英文配图](results/defense/probe/CS440_Knee.png)。按作者项目页更正 PadFoot 年份。
- [x] 重跑对照并核对 4 个 CSV 和 HTML。交互图已测试 5 × 4 个组合。获取 HTML 请下载后离线打开。
- [x] 验证支撑解除的不同渐变长度。后续分阶段检查近地判断、躯干碰撞与演示材料。

~~~powershell
& $py scripts/defense/ground_probe.py . results/defense/probe
& $py scripts/defense/build_probe.py results/defense/probe
~~~

## 阶段 5B · E6 离线时序拟合

[五档补偿 41c8dcb](https://github.com/Wilson960213/cs440-motion-retargeting/commit/41c8dcb) 后开始 E6。支撑目标延续 E5 的全补偿。求解前，用原本的踝位置加根运动计算水平修正量 r。在同一连续支撑段加一个公共平移，可改变落脚位置但保留每步目标增量。允许支撑前后两帧的非支撑脚独立调整。求得 x = r + Bc，使 ‖x‖² + 2‖Δ²x‖² 最小。B 的列分别代表一个支撑段或一个临近摆动帧。按脚分别求解，最后用相同 CCD 与贴地流程执行。整段离线处理，短片用稠密求解。默认不启用，旧实验参数保留。

- [x] 6 组步行 × 6 方案。0 为 E5 硬切，1–3 为离开支撑后余弦渐变，center 只将支撑修正去均值，fit 为上述正则化。零档重现 E5。对照[汇总](results/defense/extension/release.csv)与[逐帧骨点](results/defense/extension/legs.csv)。
- [x] 短腿 Soldier 简单渐变让膝角二阶差分绝对峰值由 57.54 升到 62.03°/帧²，fit 降至 42.50。另五组峰值没有下降。按六组等权，最终双膝二阶差分 RMS 从 7.69 到 6.83°/帧²，鞋底从 1.208 到 1.085 mm/支撑帧对，两项各 5/6 组改善。标准 Soldier 两项略升。末端相对髋部平均偏差从身高的 0.319% 升至 0.435%。角度不是观感评分。只居中鞋底均值更低（1.068），但膝角 RMS 升为 8.12。拟合权重为探索性选择，未使用独立测试集。
- [x] 检查最优性、一阶条件、目标增量、窗口和双膝曲线。原 14 项合成检查、E5 检查通过。测试放入 PR 自动检查，真实求解需本地 bpy。

~~~powershell
& $py scripts/defense/release.py --cache "$home440\film2\mesh"
& $py tests/stance_fit_test.py
& $py tests/defense_evidence.py
& $py tests/smoke_test.py
~~~

## 阶段 6 · E7 分区接触与换窗口复测

- [x] [E6 4a9c1ef](https://github.com/Wilson960213/cs440-motion-retargeting/commit/4a9c1ef) 后在原始动作上按绑定姿态的踝至脚趾方向投影。各脚后 35% 和前 35% 顶点定义后跟与前掌候选，按每帧四个区域最低点的时间第 10 百分位估计地面。比较 10/20/30 mm。输出[逐帧状态](results/defense/extension/phases.csv)与[窗口计数](results/defense/extension/phase_counts.csv)。四帧人为抬高 15 cm 只作单元自检，不代表真实腾空验证。free 仅代表未检测到支撑。
- [x] 中间阈值下跑步原踝判定 5 对，分区判定 31 对。未知正确率。步行 80 对和 88 对仅 57 对重合，短腿 Soldier 甚至没有重合。未用这些信号替换 E5 求解或强行推广到跳跃。
- [x] 换用同动作的标准比例分区窗口评分，原求解、目标角色顶点及 12 mm 鞋底测量保持不变。20 mm 时 55 对源观察映射到三种比例，共 165 对。六组等权平均固定踝 24.41、滚动 23.01、时序拟合 21.21 mm。固定踝到滚动降幅仅 5.8%，原 84.6% 仅适用于 E5 判定窗口。标准 Xbot 的 fit 比 roll 更差。10/20/30 mm 三档详情见[复测表](results/defense/extension/rescore.csv)。这是敏感性分析，同源动作不独立，未获得真实接触标签。
- [ ] 在有独立标注的新片段测后跟、前掌和腾空识别的精确率与召回率。确认后再决定是否让支撑判定控制腾空时的贴地。

~~~powershell
& $py scripts/defense/patches.py
& $py tests/contact_windows.py
~~~

## 阶段 7 · E8 手臂与躯干的近似碰撞

- [x] 从 [E7 95db686](https://github.com/Wilson960213/cs440-motion-retargeting/commit/95db686) 继续。单独在原动作测两个骨架 × 两动作 × 三比例，共 249 帧。取首帧躯干蒙皮到脊椎距离第 90 百分位作为胶囊半径。每帧每侧围绕上臂根部向外尝试旋转，代价为该侧最深骨段重叠毫米数加每度 0.15 mm，保留原姿态候选。手动标为需保留接触的一侧可跳过，已测跳过路径，未实现语义识别。
- [x] 第一轮 0/3/6/9/12 度，最大手位变化 140.80 mm，故另做保守版本。对前臂和手部权重 >0.5 的皮肤点先测平均胶囊内深度，低于 0.01 mm 跳过该侧。其余在 0/1/2/3/5/8/12 度中排除手位变化超过 40 mm 的解。
- [x] [保守版](results/defense/extension/arms.csv) 仅修改 132/249 帧，12 组等权骨段深度 31.56 → 30.10 mm，皮肤点平均深度 3.34 → 1.26 mm，平均手移 12.95 mm，最大 39.83 mm。[宽松版](results/defense/extension/arms_wide.csv) 皮肤点平均深度降至 0.89 mm，但平均手移 61.20 mm。两种测量共用同一胶囊，均不能证明网格无穿模。此诊断未并入步行默认流程，仍需评估手臂时序平滑和有意接触。

~~~powershell
& $py scripts/defense/clearance.py
& $py tests/arm_guard.py
~~~

## 阶段 8 · 60 秒离线演示

[上阶段 89281a9](https://github.com/Wilson960213/cs440-motion-retargeting/commit/89281a9)。在 E5 原始输出基础上增加 E6–E8 [60 秒成片](results/defense/extension/showcase.mp4)。0–18 秒看 Xbot 鞋底，18–34 秒看 Soldier 左膝慢放，34–41 秒看六组均值，41–51 秒看不同接触窗口，51–60 秒看手臂胶囊示意。影片使用 24 fps，与实测骨架采样一致。E8 图是正面投影，候选距离在三维中计算。

- [x] 两张小样分别检查第 6、19 帧，随后用 RTX 5070 OptiX、48 采样输出 25 帧 2560×1440。按真实相机投影标出骨点。第 6 帧短腿 Soldier 左膝从硬切的 31.1° 变成拟合后的 56.2°。这是逐帧角度。RMS 比较用整段双膝。
- [x] 重新打开 release.blend 检查全部 25 帧，两网格最大坐标差 5.96e-8 m。系统缩略图写入失败，不影响已核对的场景与帧。H.264 无声成片为 1080p，完整解码 1440 帧。缓存和可逐帧查看的形态键工程留本机。

~~~powershell
# 先按阶段 2 重建 $home440\film 的 E5 渲染，并按阶段 5B 建立缓存
$f2="$home440\film2"
& $bl -b --factory-startup --python-exit-code 1 -P scripts/defense/studio.py -- "$f2\mesh" $f2 preview release
& $bl -b --factory-startup --python-exit-code 1 -P scripts/defense/studio.py -- "$f2\mesh" $f2 full release
& $py scripts/defense/verify_scene.py "$f2\mesh" "$f2\release.blend"
& $py scripts/defense/showcase.py "$home440\film" $f2
~~~

## 阶段 9 · 离线交互实验室

- [x] [成片提交 f8a48c9](https://github.com/Wilson960213/cs440-motion-retargeting/commit/f8a48c9)。下载 [CS440_Lab.html](results/defense/extension/CS440_Lab.html)，与 showcase.mp4 放在同一目录。双击 HTML 可断网使用。它重播实测数据，不会在浏览器里重跑 Blender。两个角色、三种比例，E6 只测试步行，E7 和 E8 可切换跑步。E6 切换支撑解除方法、左右腿与逐帧进度，E7 看三条触地时间线，E8 看手臂轨迹及单帧手移。
- [x] 在临时 Chrome 配置测试 144 种组合、3213 个帧状态，检查空值、控件、首尾、播放切换与默认布局。未连接教室投影进行人工验收。
- [x] 重建命令为仓库根目录运行 `& $py scripts/defense/lab.py`，输入为 results/defense/extension 下的 CSV。原 VRoid 展示和 5 档滚动演示分开保留。

## 阶段 10 · 12 月 18 日现场版与报告复核

- [x] 以[交互实验室 5c77b94](https://github.com/Wilson960213/cs440-motion-retargeting/commit/5c77b94) 为基础更新 PPT 全部 12 页及备注、[问答](docs/cs440_qa_prep.md)与手卡。主讲按 9 分 10 秒彩排。第 10 页单独播放 contact.mp4，再解释两种接触窗口。第 11 页看膝部与姿态偏差。第 12 页总结，并说明跑步和手臂结论的范围。追问时才用 60 秒成片与交互页。
- [x] 报告现为 8 页 A4，表 4 在第 6 页，表 5–7 在第 7 页，讨论、致谢及 13 条参考文献在第 8 页。docs/extension_report.py 按 CSV 生成 E6–E8 表格。缩短第 7 页的图注排版，避免表格跨页。正式 PPT 已做版面及文件结构检查，仓库保留可直接展示的终版。生成预览需阶段 4 所述运行环境，导出文件的内部格式可能不同。
- [x] 重跑合成测试、E5–E8 数据与求解检查、Blender BVH 30 帧回写和 45 段网页播放检查。打包时复算六组步行均值、覆盖数、膝角与姿态代价、12 组手臂结果，对照 PPT、PDF 和手卡。FFmpeg 解码 480 + 1440 帧。检查压缩包校验码，原始帧、缓存、可编辑的 .blend 和隔离环境均留在本机。

~~~powershell
# 先按阶段 0 设置变量。在仓库根目录运行。GitHub 的轻量检查不运行 Blender。
& $py tests/smoke_test.py
& $py tests/defense_evidence.py
& $py tests/stance_fit_test.py
& $py tests/contact_windows.py
& $py tests/arm_guard.py
& $py tests/bvh_roundtrip.py
node tests/playback.mjs
# 已有 PDF 可跳过下一行。重建报告需安装 Chrome。
& $py docs/build_report.py
& $py scripts/defense/package.py "$home440\CS440_Defense_v2.zip"
git log --oneline --first-parent -16
~~~

解压完整目录并先看 START_HERE.txt。演示不依赖网络。报告和数据可以离线查阅，复现实验需克隆上述分支。交互页与 showcase.mp4 保持同一目录。第 10 页的 20 秒视频没有嵌入幻灯片。两组结果的差异说明评分对窗口敏感，不能由此判定哪一组接近真实接触。

### 当前 TODO

- [ ] 12 月 18 日前，两位组员在演示机试播第 10 页，确认投影、英文分工与单组实际限时。按 10 分钟预排，课程说明仅给场次。
- [ ] 12 月 20 日 23:59 前，由组员复核作者分工、课程要求、素材来源和 AI 披露，再按课程渠道提交。
- [ ] 新增独立标注的步行、跑步及腾空片段，检验覆盖率与检测误差。观感盲评、真实意图标签仍待收集。限幅、权重和选区网格复测见阶段 19。

## 阶段 11 · 独立复核修订

自[复核提交 08f4767](https://github.com/Wilson960213/cs440-motion-retargeting/commit/08f4767) 继续。`review/` 已入仓，复核对象为 ef4a181 与 main 的 fef27a8。只改表述与材料，实验数值、CSV 与影片未变。

- [x] 报告 HTML/PDF：按复核统一 m2 为每只脚连续支撑帧对的水平踝位移之和除以身高，再对有定义片段等权平均；142 条运行对应 94 种去重配置（E1 45 含于 E2 75，E3 新增 8，E4 新增 11）；E1 的 m2 有效片段为 5/4/4（标准/短腿/长腿）；m1 改为每段 7 点、6 个间隔，自 15% 起；3.1 分开真实 GLB 简名匹配与合成路径 `joint_map.json`，3.2 改为相对较低脚高度差与逐帧竖直变化且双脚可同时达标，3.5 说明 `build_slides.py` 生成 E1–E4 底稿、`defense.mjs` 派生答辩版；E4 补充覆盖差异（最严 1 对 m2=0，默认 8 对固定窗口仍为 11.074 mm，默认门限下 0.032 mm，`review/evidence/e4_frozen.csv`）；E8 补充选定表面三角面相交（>0.5 为 114→81/249，>0.7 为 111→73，短腿 Soldier 行走 25/25 仍相交）；补充提案动作偏差、VRoid 仅展示不计入 E1–E8 与素材许可边界。收紧报告 CSS 后仍为 8 页 A4，表 4 在第 6 页、表 5–7 在第 7 页。
- [x] 答辩材料：`docs/CS440_Defense.pptx` 同步第 1、2、4、5、6、9、12 页及备注（142 runs/94 configs、m2 求和定义、E4 覆盖、VRoid 展示独立、E8 表面相交；第 2 页备注与图注改为 30 fps 温和短腿的根高度演示）；`docs/build_slides.py`、`docs/defense.mjs`、`docs/defense_guide.md`、`docs/cs440_qa_prep.md` 同步新问答与 “iterative two-bone CCD”；README 顶部加入独立复核三链接并把两处旧机器路径改为仓库相对路径；`src/metrics/real_evaluate.py` 模块注释与实现一致。
- [x] 验证：`docs/build_report.py` 输出 8 页；`scripts/defense/package.py` 通过 `12 slides with notes, 550 s, 8 A4 pages, E5-E8` 与 480/1440 帧解码；`tests/smoke_test.py`、`defense_evidence.py`、`stance_fit_test.py`、`contact_windows.py`、`arm_guard.py`、`bvh_roundtrip.py` 与 `node tests/playback.mjs` 全部通过。未重渲染影片，也未新增独立接触标注。

## 阶段 12 · 收尾清理与来源清单

- [x] Issue #8 残留：删除 13 张历史 `results/blender*/frames/*.png`（`.gitignore` 增加 `results/**/frames/`）、未被引用的 `src/io/glb_loader.py` 与 16 个一次性 `diag_* / probe_* / test_* / bench_real / inspect_glb` 脚本；保留报告与 README 引用的 `probe_ik.py`、`probe_footlock.py`、`probe_stance.py`。
- [x] 新增 `docs/asset_provenance.md`：逐项记录 18 个 Mixamo GLB、3 个 VRoid 样本、Xbot/Soldier/CesiumMan 与 vendor 库的本地元数据、已知来源、未核实项与本地替换步骤；README 顶部与 §7 加链接。授权核查本身仍需组员确认。
- [x] 验证：`tests/smoke_test.py`、`defense_evidence.py`、`stance_fit_test.py`、`contact_windows.py`、`arm_guard.py`、`bvh_roundtrip.py` 与 `node tests/playback.mjs` 通过；`scripts/defense/package.py` 重出 `CS440_Defense.zip`（32 文件）。

## 阶段 13 · 真实风格角色腾空探索

- [x] 新增 `scripts/defense/flight_probe.py`，在现有 `Xbot.glb` 与 `Soldier.glb`（standard、walk/run）上对比 `L0_naive`、`L2_rootmotion`、`L4_full`，输出 `results/defense/extension/flight.csv`（12 行）。结果：Xbot run 8 帧、Soldier run 6 帧最低脚顶点离地 > 5 mm（最高 94.4 / 64.9 mm，均值 38.3 / 39.0 mm）；raw 与 travel 保留 100%，L4 逐帧贴地把这些帧全部压到 0 mm。支撑帧贴地残差均值 raw/travel 为 0.9–2.1 mm，L4 为 0（由贴地定义）。腕相对髋部的位移最大 0.0002 mm，说明腿部修正不动手臂。局限：无独立接触标注，腾空帧仅按未校正最低脚 > 5 mm 定义，现有资产许可仍未确认；只作探索，不进入 E1–E8 或正式报告。
- [x] 阶段 19–20 已测试短腿 Soldier 手臂时间约束和显式保护。残余相交与独立标注仍见最新验收清单。

~~~powershell
& $py scripts/defense/flight_probe.py
~~~

## 阶段 14 · RTX 5070 作品集演示片

- [x] `scripts/portfolio/cinematic.py`：加载 `results/blender_anime/anime_showcase.blend`，把 MToon 发光材质改为带原贴图的 Principled 受光材质，搭暗色影棚地面与青/品红轮廓光、景深与弧线跟拍相机，用 Blender 5.1.2 + Cycles OptiX（RTX 5070，1920×1080，32 spp，降噪）渲染 Cartwheel（AvatarSample_A，85 帧 244 s）与 Salsa_Dancing（AvatarSample_B，121 帧 348 s），同时导出逐帧关节相机投影。
- [x] `scripts/portfolio/compose.py`：加入片头/片尾字卡、投影到 2D 的足/手轨迹尾迹、按脚骨高度着色的接触环与简洁 HUD，经 FFmpeg 编码为 `results/portfolio/portfolio_demo.mp4`（9.67 s，1920×1080，30 fps，290 帧，完整解码通过），并输出 `poster_cartwheel.png`、`poster_salsa.png`。
- [x] 2026-12-17 追加 `--dual`：复制 AvatarSample_A 的骨架与网格并用 `apply_bone_scale` 按 VRoid 骨名映射应用 chibi 比例（腿 ×0.5、头 ×1.9），逐帧从复制后的 Body 皮肤最低点给右侧角色根部贴地；与左侧标准比例同步播放同一 Cartwheel 动作，渲染 85 帧 1920×1080 32 spp，合成到短片末段。成片现为 12.5 s、375 帧、完整解码通过，新增 `poster_dual.png`。
- [x] 穿模高亮与离线包：
  - `scripts/portfolio/collision_still.py` 重放 E8 保守版手臂修正（短腿 Soldier 行走第 6 帧，左右 +8°），用与 `review/evidence/audit_surface.py` 相同的关节权重 >0.5 不共享三角面与 BVH 相交检测：手臂相交面 199→95、相交三角面对 548→232，断言与 `review/evidence/surface_check.csv` 一致；改深色基底材质并高亮手臂相交面（橙红）与躯干相交面（琥珀），Cycles OptiX 渲出前后两幅 960×1080 图。
  - `scripts/portfolio/collision_plate.py` 合成 1920×1080 对比图 `results/portfolio/collision_highlight.png`，标注计数与 E8 皮肤深度 12.04→3.88 mm 的对比；`compose.py` 在片尾字卡前加 3 秒缓推镜头，短片现为 15.5 s、465 帧、完整解码通过。
  - `scripts/defense/package.py` 将 `portfolio_demo.mp4`、3 张海报与 `collision_highlight.png` 加入离线包并验证短片 465 帧/30 fps；重出 `D:\CS440\CS440_Defense.zip`，38 文件、约 27 MB。
- [x] 该短片仅作展示。比例滑块已在后续阶段实现。既有 `contact.mp4`/`showcase.mp4` 已有分屏、慢放与科学叠加，`CS440_Lab.html` 已有 E6–E8 交互。资产许可仍见 `docs/asset_provenance.md`。

~~~powershell
& $bl -b --factory-startup --python scripts/portfolio/cinematic.py -- --clip Cartwheel --out "$home440\tmp\portfolio\cartwheel" --samples 32 --width 1920 --height 1080
& $bl -b --factory-startup --python scripts/portfolio/cinematic.py -- --clip Salsa_Dancing --out "$home440\tmp\portfolio\salsa" --samples 32 --width 1920 --height 1080
& $bl -b --factory-startup --python scripts/portfolio/cinematic.py -- --clip Cartwheel --out "$home440\tmp\portfolio\dual" --samples 32 --width 1920 --height 1080 --dual
& $bl -b --factory-startup --python scripts/portfolio/collision_still.py -- --out "$home440\tmp\portfolio" --samples 32
& $py scripts/portfolio/collision_plate.py "$home440\tmp\portfolio"
& $py scripts/portfolio/compose.py --source "$home440\tmp\portfolio"
~~~

## 阶段 15 · 浏览器实时比例滑杆

- [x] `assets/web/index.html` / `style.css` / `app.js` 新增比例面板：标准/Q版/长腿三个预设与腿、臂、躯干、头四个滑杆（0.5–1.9）；对 22 个映射骨按父级累积因子做局部分布缩放（如 Q版：spine 0.55、upperleg 0.5、head 3.4545，对应世界因子 0.55/0.5/1.9）并以 `(1−腿部因子)` 下移根高度保持脚部贴地；手动拖动即变为“比例自定义”。
- [x] 浏览器实测（Playwright + `serve_web.py`）：默认标准 Salute 画面正常；点击 Q版/长腿/标准预设与手动拖动滑杆均即时生效，骨骼缩放因子与预期一致（head 1.9/0.55、hand 1/0.6、scene.y −0.424 等），无新增控制台错误（仅原有 favicon 404）。
- [x] 这是浏览器内骨骼缩放展示，不是浏览器内重跑求解；与离线轴感知 `apply_bone_scale` 在厚度上不同，不进入 E1–E8。

## 阶段 16 · 答辩现场核对清单

- [x] 新增 `docs/rehearsal_checklist.md`（README 顶部链接）：出发前离线包与文件清单、设备/投影检查、9:10 计时分段与三句关键口径、第 10 页视频操作、应急备选与 12/20 提交复核项；全部为人工核对项，未代填。

## 阶段 17 · 穿模多帧序列与干净案例

- [x] 扩展 `scripts/portfolio/collision_still.py`：支持 `--rig/--motion/--prop/--start/--end`，逐帧与 `review/evidence/surface_check.csv`（权重 >0.5）断言手臂相交面计数。渲出短腿 Soldier 行走第 1–8 帧前后对比序列（如第 1 帧 309→145 面/828→411 对，第 8 帧 192→67 面/520→152 对，全部 25 帧仍有相交）；另渲出短腿 Soldier 跑步第 5 帧干净案例（33→0 面、54→0 对，左右臂 +12°，皮肤深度 3.64→0.71 mm）。
- [x] `collision_plate.py` 改为读 `collision.json` 与 `arm_frames.csv` 动态生成对比图，新增 `results/portfolio/collision_clean_case.png`；`compose.py` 将片尾穿模章节换为 8 帧序列（每帧 16 个视频帧缓入截出）加 3 秒干净案例缓推，短片现为 19.8 s、593 帧、完整解码通过。`package.py` 纳入干净案例图并验证 593 帧，重出离线包 39 文件。

## 阶段 18 · 12 月 17 日，先验收数据与实时接触

- [x] 重算 E1，图 1 分组为 5/4/4，0.210 H 为五段均值，walk 为 0.786 H。重新生成 E1–E3 图、摘要和 8 页 A4 报告。E4 用 1、8、22 对及峰值可达比 1.0722 说明覆盖和几何限制。已将真实 GLB 匹配、模型来源和旧 demo 竖直跨度分开。
- [x] 网页每次从原骨骼缩放出发，比较当前姿势缩放前后的蒙皮最低点，保留源高度。长发不作为支撑点。三角色敬礼与侧手翻、三预设和仅改腿长共 2,040 个姿势，误差门限 0.1 mm。Chrome 另测三角色敬礼和侧手翻第 52 帧的标准、Q 版、长腿、恢复标准。A 的侧手翻约 121.79 mm。该测试检查源高度一致性，无法证明所有动作的接触真实性。
- 复现使用阶段 0 环境。按顺序执行 `python experiments/make_real_figures.py`、`python docs/build_report.py`、`node tests/playback.mjs`、`node tests/web_clearance.mjs`。最后一条可追加临时 CSV 路径。
- [x] E9 见阶段 19，正式 PPT、时间线和离线包见阶段 21。旧审查保存历史原文。

## 阶段 19 · 源高度、参数和手臂时间约束

- [x] 结论与方法见 [验证记录](docs/validation.md)。在原 L4 的 IK 之后加入可选的源高度目标。标准源动作确定高度和窗口，三种比例共用。跑步源高度保留率为 94.4% 与 94.6%。Xbot 行走第 20 帧同时满足支撑和大于 5 mm，代码保留两个标志。该项只验证高度传递。
- [x] 6 个步行案例分别扫描 8 组参数，统一 12 mm 评分区域。短腿 Soldier 手臂新搜索含 42 帧、2 档时间约束、单侧保护接口。步行角度调整的相邻变化 RMS 从 0.58° 降到 0.41°，相交帧仍有 25/25。报告第 7 页加入 71 与 94 对，第 8 页补充 E9、参数与代价。8 页 A4 保留 13 个引用。
- [x] 重新运行 142 条基线，最大误差 3.18e-9。E5 四个本地网格缓存逐数组一致。249 帧蒙皮相交表与原表哈希一致。增加 CI 数值回归、网页回放、可手动运行的 Blender 任务。
- [x] 作品集脚本补齐 8 帧行走序列与跑步第 5 帧的生成步骤，缺失序列时在创建输出前退出。去掉穿模镜头每 16 帧一次的亮度跳变。用已有原始帧重新合成，593 帧全解码。脚本记录了后续重建参数，未重新渲染全部历史帧。
- [x] RTX 5070 OptiX 先 6 采样预览再 48 采样输出 6 张实测姿势图。正式 PPT 采用这些本地渲染，原始帧不上传。
- [ ] 双人独立真值、盲评、未参与调参的新动作、逐项再分发授权和实地投影仍缺外部证据。

~~~powershell
& $py scripts/defense/validation.py
& $py tests/defense_regression.py
& $py review/evidence/audit_baseline_replay.py --out "$home440/recheck"
& $py review/evidence/audit_surface.py --out "$home440/recheck"
& $bl -b --factory-startup --python-exit-code 1 -P scripts/defense/plates.py -- "$home440/tmp/art" preview
& $bl -b --factory-startup --python-exit-code 1 -P scripts/defense/plates.py -- "$home440/tmp/art"
# 复用现有全部渲染帧。新目录完整生成时去掉 -ReuseFrames。
& ./scripts/portfolio/rebuild.ps1 -Python $py -Blender $bl -Source "$home440/tmp/portfolio" -ReuseFrames
~~~

## 阶段 20 · 用相同时间和脚重新计分，扩大实时回归

- [x] `python scripts/defense/fixed_pairs.py` 重放 E1 中 L0 和 L4 的 30 项，对每段使用标准窗口和三比例交集，生成 60 行，保留单侧与帧号。步行固定 22 对时，L4 得到 0.04、19.35、32.45 mm/对。交集仅有两对。报告第 3 页与[补充验证](docs/validation.md)均已注明。
- [x] `node tests/web_clearance.mjs` 扩为三角色各 15 个动作、四种比例设置。标准比例的 B 在 Drop Kick 第 51 帧低于地面 24.26 mm，已修正原比例提前返回。共 15,228 个姿势通过，最大高度残差低于 0.00003 mm。本地 Chrome 对敬礼、侧手翻、飞踢和后空翻各取一帧，在三角色间切换并依次使用标准、短腿、长腿和恢复标准，共 48 次检查通过。实际网页动作集没有普通步行，实验步行另由 E1 验证。
- [x] 依据验证记录的 JSON 示例保护双侧，短腿 Soldier 步行第 6 帧两档时间权重下的手位移均为 0，548 对相交保持原样。该用例检验保护接口，不能证明系统识别出了有意接触。

## 阶段 21 · 统一课件、投影备份与离线包

- [x] 在 `d160221` 的量化结果上更新 12 页和备注。Wang 第 1–5 页共 215 秒，Luo 第 6–12 页共 335 秒，第 10 页含 20 秒短片。手卡提供逐页要点。时间为预算，真实语速尚未测量。
- [x] 第 4 页是单帧对，第 6 页区分累计归一化和固定帧对的毫米值，第 7 页分开相交面、相交帧和胶囊深度，第 8 页只解释高度传递，第 9 页不诊断未标注的误锁，第 12 页展示源窗口反例。第 2 页改用 24 fps 实验图。旧 30 fps 视频保留在其演示目录。
- [x] 相交特写先以 420×420、5 采样预览，再以 1120×1120、48 采样输出。第 6 帧核对 548→232 对相交三角面，199→95 个手臂面。两幅图与前六组姿势图均嵌入 PPT，原始渲染帧保留在本机。
- [x] 检查 12 张重导入预览和本机演示软件导出的 12 页横版 PDF。四张表在副本上修改并重新导出成功。校验文件结构、版式和备注，逐页比对投影 PDF 的文字。教室设备仍需实测。
- [x] 打包校验 8 页 A4、讲者交接、E1–E9、离线实验室与三段 1080p 成片。文件清单动态生成，包含检查记录、资产说明、离线窗口图、现场核对单、原始结果 CSV 与补充表格。`manifest.json` 记录完整文件总数及其余各项 SHA-256。
- [ ] 新动作与人体接触标注、盲评、素材再分发证明、课堂投影、实际限时和最终提交仍须独立确认。配音、跟读视频与提词器排在内容确认之后。

### 复现课件

只检查现成材料时，直接运行下方最后两条 Python 命令。重新排版时，使用阶段 0 的 Python 和 Blender 及已安装的演示文稿运行环境。`RUNTIME_NODE_MODULES` 指向含 `@oai/artifact-tool` 的依赖目录，`SKILL_DIR` 指向含 `container_tools` 的演示文稿工具目录，`RUNTIME_PYTHON` 指向对应校验环境的 Python。该排版环境需另备，仓库没有随附这些依赖。原稿固定为提交 `d160221`，需本地具备该提交。输入文件 SHA-256 为 `ccf10a7c9201568a38abc6fcc4e03c8173ceb4c331c63a3ee883802129d4c0ed`。

~~~powershell
$dir = Join-Path $home440 'tmp/deck-rebuild'
New-Item -ItemType Directory -Force $dir | Out-Null
& $py -c "import pathlib,subprocess,sys;pathlib.Path(sys.argv[1]).write_bytes(subprocess.check_output(['git','show','d160221:docs/CS440_Defense.pptx']))" "$dir/source.pptx"
& $bl -b --factory-startup --python-exit-code 1 -P scripts/defense/plates.py -- "$dir/art" preview
& $bl -b --factory-startup --python-exit-code 1 -P scripts/portfolio/collision_still.py -- --out "$dir/art" --detail --width 420 --height 420 --samples 5
# 检查小样后再运行
& $bl -b --factory-startup --python-exit-code 1 -P scripts/defense/plates.py -- "$dir/art"
& $bl -b --factory-startup --python-exit-code 1 -P scripts/portfolio/collision_still.py -- --out "$dir/art" --detail --width 1120 --height 1120 --samples 48
node docs/defense.mjs "$dir" "$dir/source.pptx" review
# 查看 $dir/build/page1.png 至 page12.png。使用新的版本名可防止覆盖已校验文件。
# 审阅后将 $dir/final/review.pptx 复制为 docs/CS440_Defense.pptx。
# 用演示软件导出全部幻灯片到 docs/CS440_Slides.pdf，保留文本和原始页面比例。
& $py tests/defense_deck.py
& $py scripts/defense/package.py "$home440/CS440_Defense_1217.zip"
~~~

## 阶段 22 · E10 网格约束与留出测试登记

- [x] 短腿 Soldier 先验证 walk 和 run，再重跑两角色、三比例、两动作全部 249 帧。E8 数据完全保留。新方法独立搜索左右上臂，在肘、腕、肘腕差和肘的镜像向量构造的四种外展轴上取 0–40°，步长 2°。用包含手指的区域搜索，按旧版前臂、手和躯干阈值 0.5 与 0.7 复验，拒绝增加相交数的候选。解算只写上臂旋转，未删面或缩小身体。
- [x] 对无相交的可行候选优先选路径，其余帧保留有代价的相交。局部代价 0.001×腕移毫米数² + 0.01×角度² + 0.2×相交对数，时序项 0.18×局部旋转向量变化²。在原 E8 的 40 mm 预算下，114 帧中仍相交的从旧法 81 帧降为 74 帧。125 mm 是单独的宽松档，峰值 107.0419 mm，249 个采样帧在三个选区检查下均未发现相交。短腿 Soldier 步行从 25/25 变为 0/25。不能外推到帧间、全身或有意接触。保护第 6 帧双臂时保留原 548 对相交，腕位移为零。
- 复现 `python scripts/defense/mesh_guard.py --sample --out sample.csv`、`python scripts/defense/mesh_guard.py`、`python tests/guard_replay.py`。首条只跑短腿 Soldier。对原动作每次重设姿势，单独使用 `guard.apply` 回放 CSV 两侧角度与轴索引。
- [x] 预先指定留出动作 Soldier Idle 与 Xbot 上转入的 Sprint（已有动作文件 SHA-256 `b137982f4f3b08dc3158afde8f8e0955da84f997fd35eb93361e251f93299dfc`）。二者没有进入 E8–E10 调参。固定当前 40/125 mm、三比例、0.5 与 0.7 阈值、时序权重和全片 24 fps，原样报告失败帧。只是动作留出，角色仍来自现有库。

## 阶段 23 · 固定参数留出与 VRoid 实测

- [x] E11 采用 1b8a693 冻结的求解器。转入 Sprint 13 帧、原生 Idle 48 帧各跑三比例。选区相交 66/183，40 mm 档为 58，125 mm 档为 3（Sprint 短腿 2、长腿 1），峰值 118.97 mm。未按留出结果重新调参。
- [x] E12 三个原始比例 VRoid 各 15 段，30 fps，3807 帧，22 骨的目标与实算最大角差 0.000054°。A 的短裤模板有透明的长裤网格，静态最低点 −54.90 mm，鞋底 −0.92 mm。已核对其低于 0.60 m 的顶点 UV 不落入非透明行。旧 A 在重新选择的支撑帧上平均鞋底绝对误差 55.84 mm。现在以鞋材质的顶点求根位移，在旧网页数据上叠加等价的垂直残差，过滤该透明区域。3655 个所选帧拟合为零是构造结果，身体下界修正前仍有 12 帧低于 −1 mm。浏览器对下界再限幅。网页 15228 个姿势通过检测，包含三个预设和仅缩腿对照。控制面板默认收起，换角色和关闭时还原。此处不评判动作自然度。
- 复算顺序为 `python scripts/defense/holdout.py`、`python scripts/defense/avatar_check.py`、`python tests/guard_replay.py`、`node tests/web_clearance.mjs`。前两项需本地资产与 bpy。第二项会生成相对原始 `export_anime_web.py` 数据的鞋底残差，不能重复叠加。

## 阶段 24 · 把真实角色迁移放到主讲

- [x] 用 A 做三种静态造型。对网格、表情键、关节原点做一致的分区形变，保留贴图、蒙皮权重与骨轴，动态缩放为一。静态鞋底至头顶约 1.56、1.31、1.08 m。没有新下载、手工重拓扑或声称三套独立角色。先预览，再用 RTX 5070 OptiX 渲染。隐藏服装层和裁切问题在小样时暴露，最终单独渲染原版，未裁切三人画面拼出单人。
- [x] 复现 `scripts/portfolio/rebuild.ps1 -Python $py -Blender $bl -Source $frames`，需本地原场景、模型与动作。`avatar_variants.py` 经 `--preview --pick 30 62 92` 小样后分别出三人、单人、第二舞段、封面和鞋图。`transfer.py` 合成 120 帧源骨架与 A 同步、120 帧三造型、90 帧 B、120 帧三造型第二段，共 450 帧。现场解说版无音轨。影片不含旧双人缩放与发光相交镜头。`film.py` 和 `showcase.py` 分别重出 480 帧与 1440 帧，后者仅展示膝盖区域和测量示意。
- [x] 沿阶段 21 的课件流程，新增工作区 `art/hero.png` 与 `art/shoePair.png`，另外两张带说明的图取自 results/portfolio。PPT 重建和实际 PowerPoint 导出通过，检查 12 页、备注、四张可编辑表、550 秒预算、8 页 A4。第 2 页 15 秒视频和第 10 页 20 秒均计入预算，Wang 在 3:35 交棒。E4 留在第 9 页备注与问答。第 9 页主讲 A 的 Salsa，比较旧落地与鞋面法。`python docs/build_report.py`、`python tests/defense_deck.py`、`python scripts/defense/package.py CS440_Defense.zip`。

## 阶段 25 · 离线放映与现场证据

- [x] `python scripts/defense/fieldkit.py` 生成 `results/defense/CS440_Field.html`。源为标准 Xbot walk、Sprint 和 Soldier Idle，共 85 帧 170 只脚，各自投影到平均脚尖方向，按 32 个横向区间记录上下轮廓并量化到毫米。片内最低点作参考。侧视图排除了横向深度和纹理。盲评为 E5 固定踝和滚动锚点的六组步行，共 147 对同步画面。左右共享地面、比例和镜头，顺序随机。此工具不评估全身自然度。
- [x] `python scripts/defense/package.py CS440_Defense.zip` 从当前 12 页投影版和两段主片内嵌生成 `CS440_Stage.html`。翻页时按空格播放、结束自动回到同页。可全屏、暂停、重播和跳转。会场可单独使用，不需联网或模型。
- [x] 断网检查加载、标注后导出、重复编号拒绝、四类一致率与 κ、完整问卷识别、两段本机播放、12 次翻页和逐项现场记录。模拟输入不随包分发。
- [ ] 两名真实观察者、独立观众、两人完整计时、N319 投影和课程回执仍待现场记录。原始资产新增分发仍须逐项核实。已有分支的历史原件没有清除。详见 `docs/rehearsal_checklist.md`。

## 阶段 26　12 页答辩稿与放映顺序

基于 `b7a3163` 的现有课件和录像。项目暂停新角色建模。上台使用本分支 [PPT](docs/CS440_Defense.pptx) 或解压后的 `CS440_Stage.html`，备用 [PDF](docs/CS440_Slides.pdf) 与 PPT 同版。[手卡](docs/defense_guide.md) 给出逐页讲解和交接句。

- [x] 第 1 页用原版 B 引出问题。第 2 页播放关节与 A 同步的 4 秒，再看 B 的 3 秒。E12 是三套原版各 15 段，共 3,807 帧。开场只展示两套。第 3 页转入 Xbot 的可控骨长变化。旧版三种造型保留在归档片里，课堂放映包只使用原版 A 和 B。
- [x] 第 4 页把同一左脚的踝位移和鞋底位移分开。第 5、6 页区分 142 条运行、94 种配置和有效支撑帧对。Wang 负责前 5 页，总计时 3:35 换 Luo。第 7 页对照腕位移上限及剩余相交，保留 3/183 留出结果。第 8 页说明跑步腾空，第 9 页说明 A 的透明衣物与鞋底间隙。
- [x] 第 10 页 6:25 开始，6:40 播放 20 秒鞋底对照。80 对从 7.87 降至 1.21 mm，165 对从 24.41 降至 23.01 mm。两者各按六组等权，使用同一批解和不同的选帧规则。第 11 页交代膝部平滑的代价。第 12 页解释共同 71 对和源窗口额外 94 对的变化。9:10 结束，预留 50 秒。
- [x] 使用 WPS 演示导出 PDF，逐页核对投影版。在临时副本修改第 5、6、7、12 页表格的首个数据单元格和末格，重新打开核对。自动检查覆盖 12 页英文备注与来源、逐页计时、原始 CSV、备用 PDF 文字、8 页报告和视频帧数。开场剪段在打包时生成，离线页面嵌入与包中相同的两段 MP4。
- [ ] 目前是讲者现场解说版。尚无两人真实限时、N319 投影、独立人工接触标注或观众盲评记录。后续配音及排练视频等课件确认后再做。未补充原素材再分发证明。

### 复现放映包

在仓库根目录使用项目 Python 环境。第二步从现有 30 fps 归档片按零基帧号选取 0–119 和 240–329，去掉归档进度条，输出共 210 帧的 `transfer.mp4`。不需新增素材或启动 Blender。

```powershell
python tests/defense_deck.py
python scripts/defense/package.py CS440_Defense.zip
```

### 修改并重建课件（历史版本 c5fcd57，现版见阶段 27）

沿用阶段 21 的本地演示文稿运行环境。先将当前 PPT 复制到新工作目录的 `source.pptx`，在改动前提取本次已核验的图片。媒体序号仅适用于本阶段原始文件。在其他软件另存后请重新核对图片。

```powershell
$dir = Join-Path $env:TEMP ("cs440-deck-" + [guid]::NewGuid().ToString())
New-Item -ItemType Directory -Path "$dir/art" -Force | Out-Null
Copy-Item docs/CS440_Defense.pptx "$dir/source.pptx"
python -c "from zipfile import ZipFile; from pathlib import Path; import sys; d=Path(sys.argv[1]); z=ZipFile(d/'source.pptx'); files={'image.jpeg':'Salsa.jpg','image3.jpeg':'height.jpg','image4.jpeg':'shoe.jpg','image5.jpeg':'roll.jpg','image6.jpeg':'flight.jpg','image.png':'shoePair.png'}; [(d/'art'/v).write_bytes(z.read('ppt/media/'+k)) for k,v in files.items()]" "$dir"
node --check docs/defense.mjs
node docs/defense.mjs "$dir" "$dir/source.pptx" review
```

封面取自归档片第 255 帧，左上角为像素 (540,174)，范围 880 × 900。其余实验图沿用阶段 21、24。检查 `final/review.pptx` 后替换分支主文件，导出保留文本的 16∶9 PDF，再运行上面的两项检查。

## 阶段 27　答辩配图与左右小腿相交检查

第 9 页的旧图把两张合成在一起，单独移动图片无法分开相互遮挡的小腿。回到原始舞步核查，Avatar A 第 70 帧有 67 对左右小腿三角面相交，鞋对鞋为 0。第 2 页也用了这一帧。

- [x] 封面用原版 B 的第 50 帧。第 2 页用 A 的第 92 帧展示骨架和目标，文字放在图外。第 9 页用这一帧的两个独立近景，固定机位、姿势和地面，只改变竖直偏移。最低鞋底距地从 55.19 mm 到 0。51.43 mm 是原方法 121 帧平均绝对距离。
- [x] 第 3 页用短腿 Xbot 跑步第 16 帧对比落地前后，右侧仍是五段原始均值。第 4 页重取脚部近景，保留步行第 7 到 8 帧。第 8 页用标准 Xbot 跑步第 5 帧，源高度 94.35 mm。第 10 页改为六行可编辑步行数据，按案例等权，突出影片所用短腿 Xbot。
- [x] WPS 导出 12 页 PDF。第 2、3、4、8、9 页的成对图片之间分别约有 18.7、15.0、8.5、15.1 和 18.1 磅间隔。第 5、6、7、10、12 页的表格在临时副本中修改、保存并重新打开验证。第 5、6、7、11、12 页与上一版 PDF 逐页渲染一致。两人分工、9 分 10 秒和两段影片不变。
- [ ] 全段仍存在局部相交。左右腿统一平移无法解决这类问题。原视频保留原动作，不能用选中的静帧代替全段质量评估。尚未取得新的人评、投影测试或授权材料。

### 复核方法

在原版 A、B 身上分别读取 Salsa Dancing 的 30–150 帧，含两端，按 30 fps 的源序号取样。按鞋材质、静止姿势时全部顶点低于 0.46 m 的小腿皮肤三角面及主导骨骼权重区分左右。逐帧测试左右两组形变三角面是否相交。命中数是三角面对数，不能解释为相交深度。正面 X 轴间隔只用于挑选取景，负值也可能来自前后遮挡。封面为斜视角。

[原版 A](results/defense/checks/shoe_A.csv) 有 30/121 帧命中，[原版 B](results/defense/checks/shoe_B.csv) 有 38/121 帧命中。A 第 92 帧和 B 第 50 帧在该检查中均为 0。该检查不覆盖全身，和 E8 手臂实验独立。完整动作及原统计保留。

### 复现现版

从仓库根目录执行。核对成品和打包只需要项目 Python 环境。需要从原动作重新核查时，在已有合法来源素材的机器上使用 Blender 5.1.2。保留原始帧在仓库外。

```powershell
python tests/defense_deck.py
python scripts/defense/package.py CS440_Defense.zip

$dir = Join-Path $env:TEMP ("cs440-deck-" + [guid]::NewGuid().ToString())
New-Item -ItemType Directory -Path "$dir/art" -Force | Out-Null
blender -b --offline-mode --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/defense/shoe_visibility.py -- "$dir/art" render
blender -b --offline-mode --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/defense/shoe_visibility.py -- "$dir/art" B cover
blender -b --offline-mode --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/defense/plates.py -- "$dir/art"
```

第 2 页使用 `scripts/portfolio/transfer.py` 输出的 `results/portfolio/source_target.jpg`，取第 92 帧叠加标题前的两半，每张 960 × 1080。仅改课件时，按阶段 21 设置运行环境，直接复用课件内图片即可，无需重新渲染。以下序号适用于本阶段提交的课件。重建后导出投影 PDF 并重新运行上方两项检查。

```powershell
Copy-Item docs/CS440_Defense.pptx "$dir/source.pptx"
python -c "from zipfile import ZipFile; from pathlib import Path; import sys; d=Path(sys.argv[1]); z=ZipFile(d/'source.pptx'); names=['source92left','source92right','short_before','short_after','shoe','roll','std_floor','std_lift']; files={('image'+(str(i) if i>1 else '')+'.jpeg'):n+'.jpg' for i,n in enumerate(names,1)}; files.update({'image.png':'B_50_-42.png','image2.png':'before_92.png','image3.png':'after_92.png'}); [(d/'art'/v).write_bytes(z.read('ppt/media/'+k)) for k,v in files.items()]" "$dir"
node --check docs/defense.mjs
node docs/defense.mjs "$dir" "$dir/source.pptx" review
```

## 阶段 28　仓库与交付整理（12 月 18 日）

以答辩分支 `6967e1d` 为起点，在独立副本中复核。主讲文件名、讲者、时长、PPTX、投影 PDF、报告和两个视频内容保持不变。该阶段不改变求解算法、原始资产、测量结果或历史审查结论。

### 查找与迁移

| 任务 | 新入口 |
|---|---|
| 选择放映文件与提交材料 | [答辩与提交](docs/README.md)，Windows 双击 `open_defense.bat` |
| 查 E1–E12 数据、分母与图像来源 | [结果索引](results/README.md) |
| 安装、只读核对和复现 | [运行指南](scripts/README.md) |
| 旧 README 的方法、运行示例和 Blender 调试细节 | [基线技术文档](docs/baseline.md) |
| 旧 `docs/cs440_final_slides.pptx` | [E1–E4 归档底稿](docs/archive/E1-E4_baseline.pptx)，保留原二进制内容 |
| 根目录早期 `open_*.bat` 和 `run_all*.bat` 六个入口 | [scripts/windows](scripts/windows/)。旧 real 批处理不再重建正式报告。 |
| 三个 `scripts/probe_*.py` | [scripts/diagnostics](scripts/diagnostics/)。新路径已实跑。 |

### 从仓库根目录核对

先按运行指南配置环境。只检查已有记录和打包时安装 `requirements-defense.txt` 即可。重新计算 E1–E4 使用完整环境。以下命令中 `python` 指向相应环境。

```powershell
python tests/repository.py
python tests/defense_deck.py
python scripts/defense/package.py dist/CS440_Defense.zip
python scripts/defense/package.py --submission dist/CS440_Submission.zip
python scripts/defense/reproduce.py work/replay
python scripts/defense/reproduce.py work/replay --compare-only
```

- [x] Blender 5.1.2 在 24 fps 下隔离重算 142 行。除耗时字段，最大绝对差 3.18e-9。历史审查的 18 项哈希保持一致。
- [x] 测试通过合成路径、接触和膝角实验、姿势与手臂约束、留出动作、课件数据和时序。网页核对 45 条时间线与 15,228 个蒙皮姿势。
- [x] 离线放映包包含清单共 64 项，课程交接包仅两项。额外放入测试 CSV 后，离线包没有收录该文件。用提交模式误指定已有放映包会报错，原文件校验值不变。
- [x] 用工作副本模拟课程说明与主分支 `4595aa5` 的文本合并，没有冲突。没有向主分支写入内容。
- [ ] 现场投影、两人真实计时、独立标注、观众盲评和提交回执仍需实际记录。原始资产授权以可核实材料为准。第 27 阶段的双腿相交限制继续适用。

## 阶段 29　报告与答辩证据同步

- [x] 将 E9–E12 单列为第 5.9 节和表 8。分开报告控制变量实验、未参与调参的动作与原版 VRoid 迁移。Mini 和 Chibi 不计为独立角色。
- [x] 通过 `python docs/build_report.py` 重新生成报告。逐页核实共 8 页 A4，表 4 位于第 6 页，表 5–7 位于第 7 页，表 8、局限和 13 条参考文献位于第 8 页。
- [ ] 125 mm 腕部预算对开发集的局部相交有效，留出动作仍有 3/183 帧。独立观察者数据缺失，不能以算法回放代替。

## 12 月 18 日动态版定稿

此前的页码、影片时刻和生成步骤对应各阶段底稿。当前请按[答辩入口](docs/README.md)和[重建说明](scripts/README.md)操作。Wang 讲 1–5 页，Luo 讲 6–12 页。第 2 页 0:25 放开场，第 7 页 4:35 放接触对照。新版 8 页报告表 8 覆盖 E9–E12。另附[审核记录](docs/closeout.md)与[独立问答](docs/CS440_QA.pdf)。历史变形展示保留在 [archive](results/portfolio/archive/)。
