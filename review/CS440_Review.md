# CS440 答辩前独立复核

2026 年 12 月 16 日 · Group 23 · [草稿 PR #9](https://github.com/Wilson960213/cs440-motion-retargeting/pull/9) · [核验提交 ef4a181](https://github.com/Wilson960213/cs440-motion-retargeting/tree/ef4a1816bc8fec341b0001dc8c72173aad54f7fa)

**建议锁定答辩分支，先改测量定义与讲解，再考虑增设算法。** 本次复核对照了代码、逐帧数据、报告和讲稿，发现数处需要修正的测量定义。原始实验数值可复算。当前最强的研究结论是，接触窗口的选择会大幅影响观察到的收益。最有说服力的反例是，手臂胶囊指标改善后，短腿 Soldier 步行的网格相交仍然存在。

## 1　版本与评分依据

| 检查项 | 实际证据 | 建议 |
|---|---|---|
| 版本快照 | 本次对照 main 的 fef27a8 和答辩分支的 ef4a181。下列统计均按这两个提交计算。 | 展示时使用固定提交的[报告](https://github.com/Wilson960213/cs440-motion-retargeting/blob/ef4a1816bc8fec341b0001dc8c72173aad54f7fa/docs/cs440_final_report.pdf)和[幻灯片](https://github.com/Wilson960213/cs440-motion-retargeting/blob/ef4a1816bc8fec341b0001dc8c72173aad54f7fa/docs/CS440_Defense.pptx)，避免从 main 临时下载。 |
| PR 状态 | 核验 ef4a181 时为开放草稿，未合并。当时共 14 个提交、77 个文件、+10,184 / −121。原 E1–E4 的 4 份 CSV 没有变化。 | 不必为答辩合并。页数差异是 7 → 8。两版的基线数据一致。 |
| 课程交付 | [课程摘要](https://github.com/Wilson960213/cs440-motion-retargeting/blob/ef4a1816bc8fec341b0001dc8c72173aad54f7fa/docs/course_requirements.md)列出实施 15、写作 15、展示 10。8 页 A4 有引言、相关工作、方法、结果和讨论。12 张答辩页均有备注。 | 课程摘要明确说未收录政策 PDF。本次也未在相关本地位置找到该原件，无法从它独立确认组队规则、评分细则或单组限时。 |
| 组队和提交 | [提案 PDF](https://github.com/Wilson960213/cs440-motion-retargeting/blob/ef4a1816bc8fec341b0001dc8c72173aad54f7fa/docs/cs440_project_proposal.pdf)明写两人且经教师批准。仓库有提案文件。 | 留存审批及提交回执。文件的存在本身无法证明按时提交，不能据此推定扣分。 |
| 演示和截止 | 仓库列 12 月 18 日 15:30–18:20、N319、第 19 顺位。报告截止为 12 月 20 日 23:59，UTC+8。 | 15:30 是场次开始。9 分 10 秒是彩排预算，含第 10 页单独播放的 20 秒影片。未在教室实测。 |

课程摘要仅提供分项权重，无法据此预判具体得分。选择 option 2 有提案和实验支撑，项目的技术贡献适合落在应用验证及误差分析上。

## 2　提交前优先纠正的表述

### 2.1　m2 的分母会改变读者怎样理解结果

[报告第 4 节](https://github.com/Wilson960213/cs440-motion-retargeting/blob/ef4a1816bc8fec341b0001dc8c72173aad54f7fa/docs/cs440_final_report.html#L109)与 PPT 第 5 页写成了平均踝位移。[真实评估函数](https://github.com/Wilson960213/cs440-motion-retargeting/blob/ef4a1816bc8fec341b0001dc8c72173aad54f7fa/src/metrics/real_evaluate.py#L86-L108)把每只脚连续两帧都判为支撑的水平位移累加，再除以角色高度 H。它没有除以帧对数。随后才在有定义的片段之间取等权均值。提案第四节原本也写了求和，所以保留原数据，修正文案即可。

用身高 2 m、同一脚连续两次各移动 10 mm 的例子，实际返回 0.010，逐对平均再除以身高才是 0.005。Xbot 短腿行走的未校正动作中，8 对累计约 274 mm，m2 为 0.19758，平均每对约 34.25 mm。三个数各有含义。E5 的鞋底位移另用 mm/帧对，不能把两套指标直接相减。

| 初始 Xbot | 行走支撑对 | 跑步支撑对 | 站立、点头、摇头支撑对 | m2 有效片段 | 跨有效片段均值 |
|---|---:|---:|---:|---:|---:|
| 标准 | 22 | 3 | 120、88、122 | 5/5 | 0.2100 |
| 短腿 | 8 | 0 | 120、88、122 | 4/5 | 0.0835 |
| 长腿 | 13 | 0 | 120、88、122 | 4/5 | 0.1706 |

**短腿的 0.0835 不能单独证明它天然滑得更少。** 支撑时长、有效片段、角色高度和逐对位移都在变。原报告表 2 的数字成立，图 1 与部分备注中笼统的五片段均值需修正。PPT 第 6 页提到的 0.2100 是标准角色的五片段均值，单独 walk 是 0.7860。第 2 页备注还把老版根高度对比图称为完整流程。该图应标注为 30 fps、温和短腿比例的根高度演示。

### 2.2　四个指标用了不同的几何量

| 项目 | 代码实际做了什么 | 答辩中要避免什么 |
|---|---|---|
| m1 | 上臂与前臂骨段采点，对脊柱胶囊求每帧最大内陷，再跨帧平均。半径由皮肤点估计。[循环](https://github.com/Wilson960213/cs440-motion-retargeting/blob/ef4a1816bc8fec341b0001dc8c72173aad54f7fa/src/metrics/real_evaluate.py#L52-L78)每段 6 个间隔、7 个点，从每段 15% 处开始。 | 报告和 PPT 第 5 页写每段 6 个点，备注把全部指标说成直接网格测量。 |
| m2 | 两脚在连续支撑帧对上的水平踝位移之和除以高度。锁定与评估共用窗口。 | 把近零踝漂移等同于鞋底不滑，或把未检出的跑步填成 0。 |
| m3 | 每帧最低足部蒙皮顶点到地面的绝对距离。表中报告米制值。 | L4 正用该点贴地。近零只验证这个约束，不能证明正确保留腾空。 |
| m4 | 相对同一目标比例下的未校正姿态，比较旋转与去除髋部平移后的末端位移。[实现](https://github.com/Wilson960213/cs440-motion-retargeting/blob/ef4a1816bc8fec341b0001dc8c72173aad54f7fa/src/metrics/real_evaluate.py#L116-L152)将弧度与按高度归一的位移相加。 | 把 0.0028 当作 0.28% 的整体动作误差，或直接等同于观众偏好。 |

### 2.3　提案偏差应集中说明

- **角色与动作。** 提案计划 walk、run、jump、turn、wave。真实 E1 保留前两项，后三项改成 idle、agree、headShake。程序生成比例属于提案第 6 节预留的后备思路，但没有记录证明当时启动后备路线的具体经过。不能把 VRoid 侧手翻演示补算进 E1。
- **映射。** [真实 GLB 路径](https://github.com/Wilson960213/cs440-motion-retargeting/blob/ef4a1816bc8fec341b0001dc8c72173aad54f7fa/src/io/real_asset.py#L172-L211)沿用同一绑定并按短骨名查找骨骼。报告 3.1 把合成路径的 joint_map.json 写成真实实验入口，需分开。[VRoid 路径](https://github.com/Wilson960213/cs440-motion-retargeting/blob/ef4a1816bc8fec341b0001dc8c72173aad54f7fa/src/io/anime_rig.py#L38-L110)通过 GLB 副本导入并做跨骨架映射。预渲染影片含 11 个片段，共 881 帧，浏览器则有 3 个角色各 15 段、22 个映射骨骼。新版报告结尾已说明这条展示路径，正式 PPT 正文和备注仍未提到 VRoid。
- **阶段与 IK。** 比例在所有阶段建模时已设置。L1 加常量根高度，L2 根据检测到的支撑估计匀速根移动，L3 用[手写迭代 CCD](https://github.com/Wilson960213/cs440-motion-retargeting/blob/ef4a1816bc8fec341b0001dc8c72173aad54f7fa/src/retarget/real_pipeline.py#L129-L181)锁定水平踝位，L4 对每帧做贴地。提案写内置约束。报告已说明改动，英文问答里的 “analytic two-bone CCD” 要改成 “iterative two-bone CCD”。合成路径另有解析 IK。
- **接触判据。** [代码](https://github.com/Wilson960213/cs440-motion-retargeting/blob/ef4a1816bc8fec341b0001dc8c72173aad54f7fa/src/retarget/real_pipeline.py#L44-L65)比较每帧垂直变化和相对较低脚的高度差，容许双脚同时达标。报告 3.2 和第 4 页所写的必须是较低脚过严。不能把每帧阈值直接当成 m/s。
- **E3、E4。** E3 对每次运行固定一个强度，5 个跑步 m2 均无定义，未做逐帧相位自适应。E4 的 12 组只在短腿 Xbot 行走上跑过，有限的阈值扫描无法给出跨动作普适性。

## 3　这次重新跑出了什么

### 3.1　142 行可复算，覆盖量应单独报告

在临时进程设 CUDA_VISIBLE_DEVICES=-1，重跑真实 GLB 基线全部 142 行。按列比较，忽略耗时，核对 NaN 位置，最大绝对差约 3.18×10⁻⁹。此测试在装有显卡的机器上执行，未验证无独显电脑的整套安装和影片渲染。未调用 Cycles 渲染。

| 表 | 记录行数 | m2 有值 | 解释 |
|---|---:|---:|---|
| E1 | 45 | 39 | 三个方法都缺短腿和长腿跑步 |
| E2 | 75 | 65 | 五个阶段均缺相同两组 |
| E3 | 10 | 5 | 短腿跑步五档均缺 |
| E4 | 12 | 12 | 部分设定只测到 1 对 |
| 总计 | 142 | 121 | 按实验设置去重共 94 种 |

去重键为动作、比例、阶段、锁定强度、速度及高度阈值，缺失的参数按真实默认值补齐。E1 的 45 个设置都包含在 E2 中。E3 只新增 8 个设置，E4 新增 11 个。因此可说 142 条实验记录，不宜说 142 个互相独立的样本。

### 3.2　新增复测发现，原阈值扫描存在覆盖差异

逐一重跑 E4，先按每种阈值各自检测的帧对评分，再统一用默认配置检测的 8 个帧对评分。固定窗口列按真实水平踝位移求均值。它只用于控制评分范围，不是独立接触标注。

| 速度 / 高度阈值 | 本身检测到的对数 | 本身 m2 | 固定 8 对上的踝位移均值 | 最大水平可达比 |
|---|---:|---:|---:|---:|
| 0.002 / 0.020 | 1 | 0 | 11.074 mm | 0.4054 |
| 0.008 / 0.035 | 8 | 0.000186 | 0.032 mm | 0.4342 |
| 0.016 / 0.035 | 15 | 0.000292 | 0.034 mm | 0.8121 |
| 0.016 / 0.050 | 22 | 0.067886 | 6.058 mm | 1.0722 |

最严格一档只留下一个位移样本。根速度又从这批位移估计，出现零值并不奇怪。最宽松一档的目标水平距离超过当下两段腿长之和，提供了几何上的困难证据。没有独立标签，不能断言唯一原因是把腾空脚锁住。第 9 页应同时展示覆盖数和误差。

### 3.3　E5 到 E7 解释了为什么两种降幅都成立

340 条逐对记录按方法还原 48 行汇总，最大非空均值差小于 3×10⁻¹⁴ mm。步行六组等权均值依次为原动作 73.68、恢复根移动 19.88、固定踝 7.87、滚动锚点 1.21 mm/帧对。原 80 对里有 9 对不在标准比例窗口中。

| 固定踝对比滚动锚点 | 帧对 | 固定踝 | 滚动 | 变化 |
|---|---:|---:|---:|---:|
| 原目标踝窗口 | 80 | 7.87 | 1.21 | −84.6% |
| 标准比例 20 mm 窗口 | 165 | 24.41 | 23.01 | −5.8% |
| 两者都选中 | 71 | 5.50 | 0.87 | −84.2% |
| 仅标准比例窗口选中 | 94 | 39.47 | 41.00 | +3.9% |

这里复用同一批求解结果，改变计分窗口。每行先按每种骨架和比例求均值，再把六组等权平均。百分比取自未四舍五入的结果，不能直接对 71 和 94 做帧数加权还原 165。165 对实际来自 55 对源时序在三种比例上的复用。10、20、30 mm 三档下，共同选中的帧对在六组均有改善。按目标自身脚掌区域得到的 57 对重合属于另一种对照，不应与本表 71 对混淆。

滚动补偿允许踝部移动，所以累计踝漂移均值从 0.00029 H 上升到 0.04716 H。答辩时先讲清楚锁定点和测量点的差别。E6 在滚动方案上继续做时序拟合，膝屈曲角二阶差分 RMS 从 7.69 降到 6.83°/帧²，末端位置偏差从身高 0.319% 升到 0.435%。去掉改善最大的短腿 Soldier 后，其余五组均值降幅为 5.4%。这是事后敏感性检查。

### 3.4　E8 对穿模有效到什么程度

原 E1–E4 没有调整手臂。E8 的 12 组独立实验总计 249 帧，骨段相对胶囊的深度为 31.56 → 30.10 mm，降低约 4.6%。皮肤点相对同一胶囊的均值为 3.34 → 1.26 mm，降低约 62.1%。最大手位移为 39.83 mm。两种测量都借用了同一胶囊。

本次逐帧重放 E8，核对每帧左右臂旋转选择与原表一致。对最大网格使用不共享顶点的两组面。每个三角面的三个顶点都必须满足相应骨群的合计蒙皮权重门槛。分别选择前臂与手、髋部至颈部躯干，用 Blender BVH 在变形后的世界坐标中检测三角面相交。每帧只记有或无，两个门槛复用相同帧。

| 蒙皮权重门槛 | 调整前相交帧 | 调整后相交帧 | 转为无相交 | 新增相交 |
|---|---:|---:|---:|---:|
| 大于 0.5 | 114 / 249 | 81 / 249 | 33 | 0 |
| 大于 0.7 | 111 / 249 | 73 / 249 | 38 | 0 |

短腿 Soldier 行走在两个门槛下都是 25 → 25 帧。以 0.5 门槛下的第 6 帧为例，有相交的前臂及手部面数从 199 降到 95，仍存在相交。选区忽略部分边界、附属网格、上臂等，无法判别刻意接触、完全包裹或连续时间的碰撞。帧数有时序相关性。此复核没有进入原 8 页报告。

### 3.5　旧演示、工程和自动检查

- **旧演示可保留。** 两个骨架分别以旧、新缩放设置重建 30 fps 旧演示，Xbot 30 帧、Soldier 32 帧。67 与 49 根骨骼的缩放分量、贴地前后逐帧脚底最低点，两模式最大差均为 0。每组 6 个汇总值按四位小数与原 JSON 一致。未重渲染旧视频，结果只覆盖该温和短腿配置。旧脚本直接调用 apply_bone_scale。
- **另有字段名问题。** 旧 metrics.json 的 target.height_m 取最高点世界坐标，包含悬空高度。两例的 1.878 和 1.900 m 对应首帧真实竖直范围约 1.510 和 1.532 m。README 5.2 的身高表已经用对了范围。不要拿旧字段作 m2 的 H。
- **CI 有 5 个入口。** [这次运行](https://github.com/Wilson960213/cs440-motion-retargeting/actions/runs/49819401366/job/153497349712)成功。[工作流](https://github.com/Wilson960213/cs440-motion-retargeting/blob/ef4a1816bc8fec341b0001dc8c72173aad54f7fa/.github/workflows/smoke.yml)除合成 smoke 外，还有 E5 表、E6 求解与轨迹、E7 窗口、E8 手位检查。没有在 GitHub 执行 Blender、实际蒙皮重建或渲染。本机另跑通过 30 帧 BVH 回写、45 段网页时间线、双片全解码和打包核验。
- **Issue #8 仍开放。** [原问题](https://github.com/Wilson960213/cs440-motion-retargeting/issues/8)记录的是更早的 53464e7。Pillow、单独的 run_all_real.bat、合成数值回归和部分 BVH 问题已有处理。仍有 13 张历史 frames PNG，约 5.39 MiB，未见实际 Python 入口引用 glb_loader.py。工作树跟踪文件逻辑大小约 153.46 MiB，本机 Git 包文件约 166.57 MiB。两者不能混用。
- **文档入口。** 答辩版 meta.json 的 11 条路径已为相对路径。README 仍有两处旧工作目录，建议改成仓库相对路径。xx.md 是指定的复现记录，保留文件名。旧 PPT 是 docs/defense.mjs 的输入，删除会影响重建。docs/build_slides.py 单独生成的是 E1–E4 底稿，报告 3.5 需更新相应说明。

## 4　素材和文献

公开仓库里这些素材早已存在于 main，本 PR 未新增这 18 个动作 GLB 和 3 个 VRM。在检查前后的差异中，assets 下有网页播放逻辑变更。此次复核包不含人物模型、可编辑动作、纹理或渲染帧。

| 对象 | 证据与边界 | 建议 |
|---|---|---|
| 18 个独立 Mixamo GLB | 每个文件有 1 段动画、66 个节点、无网格。[仓库注明的上游集合](https://github.com/MisterYI/deevid-mixamo-assets/blob/main/README.md)称从 Mixamo 的 FBX 转换而来，并指向 Adobe 条款。 | 最高优先核查原始动作单独下载的授权。项目使用与单独提供动作文件是两个问题。[Adobe FAQ](https://helpx.adobe.com/creative-cloud/faq/mixamo-faq.html)说明项目使用范围，[通用条款 3.6](https://www.adobe.com/legal/terms.html)限制脱离最终作品的独立分发。仅转格式或补署名不足以据此确认可公开分发。 |
| 3 个 AvatarSample | 本地元数据的 licenseName 是 Other，其他许可链接为空。[pixiv 示例说明](https://vroid.pixiv.help/hc/en-us/articles/4402614652569-Do-VRoid-Studio-s-sample-models-come-with-conditions-of-use)明确列出 A、B、C。 | [对应条款](https://vroid.pixiv.help/hc/en-us/articles/4402394424089-VRoidPreset-A-Z)允许广泛使用，有明确限制，例如不得改标 CC0 或有偿再分发样本数据。核对实际版本与出处，保留原条件。不要将 Other 解读成一律禁止。 |
| Xbot、Soldier 与 CesiumMan | 本地前两个文件的版权字段缺失或为空。[three.js 项目自身的媒体许可讨论](https://github.com/mrdoob/three.js/issues/23089)也单列了两个模型。 | 暂不将 three.js 的代码许可概括为每个模型的许可。CesiumMan 另查 [Khronos 的模型许可](https://github.com/KhronosGroup/glTF-Sample-Assets/blob/main/Models/CesiumMan/LICENSE.md)，记录出处、署名、许可与修改情况。 |
| 未来引入学习模型 | 现有复测是几何评估，未训练第三方模型。[Adobe 发布的 Mixamo 附加条款](https://wwwimages2.adobe.com/content/dam/cc/en/legal/servicetou/Mixamo-Addl-Terms-en_US-20210623.pdf)另列机器学习使用限制。 | 若要做学习方法的训练或评测，先确认适用条款，使用明确允许该用途的独立数据。 |

这是按现有材料作出的发布风险判断，尚未取得每个文件的独立授权证明。不要对老师承诺全部资产可以自由再分发。优先用幻灯片、报告、成片和汇总表展示。若后续整理公开版，先制作来源清单与本地导入说明，再评估移除源文件及历史版本的必要性。单独删除最新提交中的文件不会清除旧版本。

**参考文献可追溯，但不应说成跑过 13 个对照。** 报告列 13 个条目，其中 4、5 是 [Mixamo](https://www.mixamo.com/) 与 [Blender API](https://docs.blender.org/api/5.1/)。其余 11 项是论文、会议文章或技术报告。按条目核查到下列资料，未逐句复核每一项论文主张。

| 方向 | 公开记录 | 对当前项目的用处 |
|---|---|---|
| 运动约束与足滑 | [1 Gleicher](https://graphics.cs.wisc.edu/Papers/1998/Gle98/)、[2 Popović 与 Witkin](https://homes.cs.washington.edu/~zoran/sigg99/preprint.pdf)、[6 Kovar 等](https://graphics.cs.wisc.edu/Papers/2002/KSG02/) | 用于解释锁脚与过渡。 |
| 接触检测 | [7 Ikemoto 等](https://experts.illinois.edu/en/publications/knowing-when-to-put-your-foot-down/)、[8 UnderPressure](https://arxiv.org/abs/2208.04598) | 说明为什么要独立确认触地时机。 |
| 角色和几何 | [3 UniRig](https://arxiv.org/abs/2504.12451)、[9 Yamane 等](https://diglib.eg.org/items/9fc2b35c-ffb3-4287-af86-4c52aecdac2e)、[10 SAME](https://sunny-codes.github.io/projects/same.html)、[11 MeshRet](https://proceedings.neurips.cc/paper_files/paper/2024/hash/e3ed7183233afa8e5485ff8f6c3f18b1-Abstract-Conference.html) | 区分角色绑定、跨骨架迁移与网格交互。 |
| 视频领域背景 | [12 Kling-MotionControl](https://arxiv.org/abs/2603.03160)、[13 OmniHuman-1](https://arxiv.org/abs/2502.01061) | 适合放在相关工作，不能用于声称本文算法在相同任务上优于这些系统。 |

## 5　按答辩收益排序

1. **首先统一证据。** 在报告 3.1、3.2、3.5、4、5.1、5.3，PPT 第 2、4、5、6、9 页和问答中修正指标、工作流、阈值与覆盖表述。使用固定版本，保留 xx.md。同步核查公开资产源文件的授权。改动完成后应重新出包，检查讲稿和文件版本。
2. **把最能解释原理的反例放到台前。** 第 9 页讲 1 对与 8 对。第 10 页先播 20 秒对照，再用 71 / 94 对解释敏感性。第 11 页用同一帧的膝部变化讲姿态代价。第 12 页把胶囊与实际相交分开。追问再用交互图和 60 秒片。若补 VRoid，只需一小段已有展示加明确标签，避免算入原 E1。
3. **最有价值的新研究。** 两名观察者互不参照，隐藏方法输出，独立标注新片段中双脚的后跟、前掌、腾空和模糊帧，同时报告一致性和有效覆盖。固定参数，保留未参与调参的动作，以相同帧对报告踝、鞋底、膝角与姿态代价。随后才比较自适应接触权重。现有数据不足以确定哪一套窗口最接近真实触地。
4. **再做真实风格角色验证。** 在许可明确的角色与动作上，先跑一个有支撑的动作和一个含腾空的动作，对比未校正、根修正与接触约束。单独记录贴地残差、腾空高度保留和腕部位移。对短腿 Soldier 的残余相交增加手位随时间的约束，并保留有意接触。未经测试不要重写主线或更换求解器。
5. **演示与复现。** 以答辩电脑实测换片和投影。若有剩余时间，再考虑把低分辨率的真实资产计算加入可手动触发的 CI。视觉升级优先同步镜头、慢放与关键帧标记，暂缓全面重渲染。

## 6　可直接采用的英文修订

**报告方法与提案差异**

The original plan included jumping, turning and waving. The controlled Xbot study used walking, running and three stationary clips available on the same rig. We changed proportions at rig construction so that each method saw the same target. The first ablation step shifts root height. Our implementation uses iterative two-bone CCD to correct horizontal ankle positions. We demonstrated cross-skeleton transfer separately in the VRoid showcase. The current measurements do not establish performance during flight.

**报告指标与第 5 页**

We sum horizontal ankle displacement over consecutive detected support frames for each foot and divide the total by character height. A clip without such pairs has no defined ankle score. We average only the defined clip scores. For the arm metric, we sample seven points per segment and measure overlap with a torso capsule. Grounding uses the lowest deformed foot vertex.

**第 2、4、6 页讲述**

The opening comparison isolates root-height correction. Both feet can qualify for support in the same frame. The standard character’s mean ankle score was 0.210 across five clips. Its walking clip alone scored 0.786. Running had no valid pairs for the short-leg or long-leg versions, so their means cover four clips.

**第 9、10 页讲述**

The strictest setting scored zero drift on just one pair. On the eight pairs picked by the default rule, the same result averaged 11.07 millimetres of ankle motion per pair. This shows why coverage matters. We then measured points on the sole. With the poses held fixed, changing the scoring window changed the measured benefit from 84.6 to 5.8 percent.

**第 12 页可能被追问的问题**

Did you fix arm penetration? The original foot pipeline leaves the arms unchanged. A separate adjustment reduced average skin depth inside a torso capsule. In a follow-up check of selected forearm, hand and torso surfaces, the number of frames with intersections fell from 114 to 81 out of 249. The short-leg Soldier still showed intersections in every walking frame.

**使用限制**　复测代码和结果见同目录的 evidence 文件夹及离线压缩包。本次审查所用的答辩材料版本为 [ef4a181](https://github.com/Wilson960213/cs440-motion-retargeting/blob/ef4a1816bc8fec341b0001dc8c72173aad54f7fa/xx.md)。若引用新增数字，需一并提供对应方法、数据和限定条件。
