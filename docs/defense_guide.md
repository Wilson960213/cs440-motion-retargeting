# 12 月 18 日答辩手卡

**主讲 9 分 10 秒，包括 20 秒视频，按 10 分钟彩排预留 50 秒。** 仓库只标注了场次时间，单组限时以老师现场安排为准。请提前打开 CS440_Defense.pptx 与 contact.mp4，视频停在开头。演示全程可以断网。第 10 页为静帧，视频单独播放。无需在现场安装 Blender 或打开 MCP。

## 开场与分工建议

第一位同学负责第 1–5 页，讲清角色比例、支撑检测与根运动，目标 3 分 35 秒。第二位同学负责第 6–12 页，在 6 分 25 秒时进入第 10 页。两位都需能解释表 4 的统计单位，并按实际工作说明分工及 AI 使用情况。

| 页码 | 用时 | 英文讲述要点 |
|---|---:|---|
| 1 | 0:25 | When we shorten the legs of an animated character, the same joint rotations can leave it floating. We asked what it takes to keep the feet planted. |
| 2 | 0:45 | The short-legged character floats by about 44 centimetres on average in our five Xbot clips. Shorter arms also bring the hands closer to the torso. We measure those problems separately. |
| 3 | 1:00 | We build the target proportions once. A constant shift adjusts the hips. We recover travel from the median motion of the supporting feet, then use two-bone inverse kinematics to hold the ankle horizontally. Finally we adjust the root height. |
| 4 | 0:40 | The solver changes the leg rotations and restores the foot orientation. The floor test reads the lowest deformed foot vertex. The experimental scene samples each clip at 24 frames per second. |
| 5 | 0:45 | The original 142 trials use five Xbot clips. We measure penetration, ankle drift, ground distance and pose change. Our new test also uses Soldier and measures points on the sole. |
| 6 | 0:45 | The ankle score falls sharply because we target the ankle directly. Watch what happens when we change the point we measure. |
| 7 | 0:40 | A root correction fixes floor height. It leaves the arms alone, so penetration stays nearly unchanged. Zero ground error follows from how we set the height. |
| 8 | 0:45 | Recovered travel accounts for about 69 percent of the initial reduction in ankle drift relative to baseline. Locking the ankle removes most of the remainder at a small pose cost. |
| 9 | 0:40 | We varied a constant strength. The response is nearly linear by design. A loose contact threshold can hold a swinging foot. We therefore kept the original threshold for running. |
| 10 | 1:30 | Use the sequence below, including the video. |
| 11 | 0:50 | The support detector defines the evaluation window. Nearby vertices share skin weights. Only five running pairs qualify across both rigs. We need independent contact annotations and longer clips before generalizing. |
| 12 | 0:25 | The choice of what to hold still matters. Allowing the ankle to move as the foot rolls reduced measured sole motion in each of the six walking cases. Thank you. |

## 第 10 页 · 90 秒现场演示

**0–15 秒，指中间蓝色角色。** “The blue character holds its ankle almost still. But the foot rotates, so a point on the shoe can still move. Let’s watch the left foot.”

**15–35 秒，切到视频全屏播放。** 橙色保留原动作，蓝色固定踝，绿色允许锚点随脚掌滚动。近景慢放时说 “In frames seven to eight, the blue ankle moves only 0.07 millimetres. The sole moves 14.09. The green sole moves 1.44.” 这三个数是单帧对，切勿说成整段均值。

**35–65 秒，回到 PPT。** “We keep the same stance windows and estimate how the sole rolls with one set of vertices. The ankle target moves in the opposite direction. We then measure displacement using a separate set of vertices. The left image is one Xbot example. The right numbers average the six walking cases equally.”

**65–90 秒，解释取舍。** “Across 80 support pairs we see a drop from 7.87 to 1.21 millimetres per pair. That is a reduction of 84.6 percent in the mean of six case means. The original ankle score gets worse. We accept that trade-off when the goal is a steadier sole.”

## 追问准备

- **为什么选择 12 mm 和 50 mm？** 12 mm 界定每只脚近底部的顶点带，50 mm 限制锚点累计偏移。两者都是本轮固定的工程参数，没有完成专门的敏感性实验。
- **为什么要分奇偶顶点？** 分开估计和评分使用的顶点编号，降低直接重测求解目标的影响。相邻点共用蒙皮，仍有相关性。80 个帧对也不等于 80 个独立受试者。
- **是否所有方法都改善？** Soldier 标准比例行走只做根运动时是 1.64 mm，固定踝后反而是 3.54 mm，滚动后是 0.48 mm。这个反例正好解释为何需要观察鞋底。
- **是否证明了 VRoid 的效果？** E5 使用 Xbot 与 Soldier 的比例变体。VRoid 网页展示跨骨架动作迁移，采用独立的接触插值，用于展示，未计入 E5。
- **为什么 E1 的 0.438 m、旧视频的 0.370 m 和新实验的 0.415 m 不同？** 三者依次是原比例实验五段均值、较温和比例的 30 fps 单段演示、E5 原比例下 24 fps 的 walk 单段。
- **两套角色有哪些技术区别？** Soldier 的局部竖直方向与 Xbot 不同，水平误差应投影到世界地面。长腿脚趾方向也可能导致单轴缩放奇异，E5 在这一情况下使用局部等比缩放。
- **下一步最值得做什么？** 对新动作独立标注足跟和脚尖接触，比较接触窗口、鞋底漂移与膝部抖动，加入有腾空阶段的片段。不能把每帧最低点强行贴地套用到跳跃。

## 现场备选

投影失败时打开 comparison.jpg 与 findings.png。时间只剩一分钟时直接讲第 10 页，再交代跑步样本不足。原始证据在报告第 6 页表 4 与两份 CSV。pairs.csv 的 frame_index 从 0 开始，值 7 对应画面第 7 至第 8 帧。
