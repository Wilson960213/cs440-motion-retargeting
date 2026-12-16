# E5 补充复测 · 鞋底更稳，膝盖也更平顺吗？

2026-12-16，基于 [PR #9 的 7aaed94](https://github.com/Wilson960213/cs440-motion-retargeting/commit/7aaed945e386393c73cdd36a1a1a3a3d7acacc55)。这是现有步行数据的探索性复测，未改仓库、演示稿或报告。按下方步骤在本地核对。[交互页面](../results/defense/probe/CS440_Contact_Lab.html)请下载后使用浏览器打开。

## 现场用 25 秒说清楚

打开 CS440_Contact_Lab.html，先点 0%，再点 100%。英文配图 CS440_Knee.png 可放在答辩备用页。主视频用的是 Xbot，本例换为 Soldier 短腿比例。

> Look at the left knee in frame five. With rolling compensation, the sole moves just 3.25 millimetres instead of 28.44 over one frame pair. But the knee bends more sharply before the constraint switches off. That gives us two things to measure next time, sole drift and motion smoothness.

上图鞋底数字只对应第 4→5 帧、左脚。第 4/5/6 帧的左膝屈曲角，固定踝为 29.9° / 52.4° / 31.1°，全补偿为 29.9° / 59.3° / 31.1°。支撑检测在第 6 帧解除左脚约束。图中为三个分别居中的世界 YZ 平面投影，角度用三维骨点计算。图上横坐标不表示跨帧位移。局部现象与约束切换同时出现，尚未通过干预证明因果。

## 做了哪些检查

- [x] 用 Xbot 和 Soldier 各三种比例，复用 E5 同一段 walk、24 fps、相同窗口。每组先生成未修正动作，再运行 5 档补偿，共 6 个参考动作和 30 个求解结果。端点与仓库 160 条鞋底记录逐项核对，最大差小于 0.001 mm。每档观测 80 个相同的支撑帧对，不能把五档视为 400 个独立样本。
- [x] 保留完整 IK，先按原方法将锚点偏移限幅 50 mm，再乘以 0、0.25、0.5、0.75、1。与 E3 改变锁踝整体强度不同，这里只改变滚动偏移。
- [x] 估计始终用偶数组 12 mm 近底顶点。只改变奇数组评分顶点范围。先对同侧同一对帧的顶点水平位移取中位数，再按各组帧对求均值，最后六组等权平均。各个范围下鞋底平均位移均降低，不能据此证明人体真实接触或视觉偏好。

| 评分口径 | 帧对数 | 固定踝 mm | 全补偿 mm | 降幅 |
|---|---:|---:|---:|---:|
| 6 mm | 80 | 7.96 | 1.16 | 85.4% |
| 12 mm | 80 | 7.87 | 1.21 | 84.6% |
| 24 mm | 80 | 7.24 | 1.47 | 79.7% |
| 12 mm 且相对近地 | 64 | 11.33 | 1.90 | 83.3% |

相对近地要求该脚最低候选点在原动作相邻两帧中，与同帧双脚最低候选点的高度差均 ≤10 mm。16 对未通过，短腿 Soldier 只保留 2/7 对，故该组对筛选后均值影响很大。此规则可过滤部分高于另一只脚的候选帧，不能识别双脚同时离地，也不是人工真值。窗口、阈值和反例均为事后探索。

## 膝盖变化的代价

用髋到膝、膝到踝两个三维向量计算屈曲角，完全伸直为 0°。对两膝全片段逐帧取前后相邻角度之和减去当前角度的两倍，去掉端点，合并两侧取均方根（°/帧²）。下表每个数字均为六组等权均值，保留每帧单位便于在同一帧率下比较。角度变化急可能来自原动作，不能直接等同于感知抖动。

| 补偿幅度 | 0% | 25% | 50% | 75% | 100% |
|---|---:|---:|---:|---:|---:|
| 鞋底 mm/支撑帧对 | 7.87 | 6.06 | 4.27 | 2.54 | 1.21 |
| 膝角二阶差分 RMS | 7.34 | 7.41 | 7.49 | 7.58 | 7.69 |

全补偿时 3 组膝角变化加剧，另 3 组减小。短腿 Soldier 从 12.60 增至 14.87（约 +18%），长腿 Soldier 从 6.35 降至 6.00。未确定通用最佳档位。表格字段 knee_total_rms_deg_per_frame2 测量最终姿势，knee_delta2_rms_deg_per_frame2 另测相对原始姿势的修正量，二者勿混用。

## 下一步与参考资料

- [ ] 测试在接触开始和结束附近给非支撑帧加入 1–3 帧的渐变，与硬切换使用同一接触窗口，记录鞋底位移、膝角变化、脚尖离地高度和原始姿态偏差。先检查短腿 Soldier，再把所有组都列出。参考 [Kovar 等的足滑清理示例](https://research.cs.wisc.edu/graphics/Gallery/kovar.vol/Cleanup/)。
- [ ] 用新片段独立标注脚跟、前掌接触与腾空，同步报告接触检测精确率、召回率和有效覆盖。参考 [UnderPressure](https://arxiv.org/abs/2208.04598) 和 [PadFoot](https://jiyewise.github.io/projects/PadFoot/)。仓库资料表中的 PadFoot 年份应按作者页面核对为 SIGGRAPH Asia 2026。
- [ ] 对手臂穿模另做局部对照，记录穿透深度和有意接触是否丢失。参考 [MeshRet 官方实现](https://github.com/abcyzj/MeshRet) 与[自适应锚点论文](https://arxiv.org/abs/2605.19355)。本轮没有复现或跑分这些外部模型。

## 复现

从仓库复现时先进入 scripts/defense，从离线包复现时在解压目录打开 PowerShell。沿用 [xx.md](https://github.com/Wilson960213/cs440-motion-retargeting/blob/7aaed945e386393c73cdd36a1a1a3a3d7acacc55/xx.md) 中的隔离 Python、bpy 5.1.2、NumPy 和仓库真实资产。脚本只读仓库，在当前目录新建 replay，重跑前确保使用 7aaed94 的代码和相同输入。

~~~powershell
$repo='D:\CS440\repo'
$py='D:\CS440\venv\Scripts\python.exe'
$env:PYTHONDONTWRITEBYTECODE='1'
& $py .\ground_probe.py $repo .\replay
& $py .\build_probe.py .\replay
~~~

probe_cases.csv 为组均值，probe_pairs.csv 为逐帧对，probe_knees.csv 为双膝角度及接触状态，probe_leg.csv 为示例左腿三维骨点，单位米。图表完全离线。打开重建的 CS440_Contact_Lab.html 可交互，在地址末尾加 #slide 可只显示英文答辩图。
