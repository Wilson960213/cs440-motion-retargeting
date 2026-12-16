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
| 5 | 0:45 | The original 142 runs cover 94 distinct configurations on five Xbot clips. Ankle drift sums horizontal ankle motion over consecutive stance pairs and divides by height. We measure penetration, ankle drift, ground distance and pose change. Our new test also uses Soldier and measures points on the sole. |
| 6 | 0:45 | The ankle score falls sharply because we target the ankle directly. Watch what happens when we change the point we measure. |
| 7 | 0:40 | A root correction fixes floor height. It leaves the arms alone, so penetration stays nearly unchanged. Zero ground error follows from how we set the height. |
| 8 | 0:45 | Recovered travel accounts for a reduction of about 69% in ankle drift relative to baseline. Locking the ankle removes most of the remainder at a small pose cost. |
| 9 | 0:40 | We varied a constant strength. The response is nearly linear by design. A loose contact threshold can hold a swinging foot; the strictest leaves one pair with zero drift but 11.07 mm on the default eight. We therefore kept the original threshold for running. |
| 10 | 1:30 | Use the sequence below, including the video. |
| 11 | 0:50 | Watch frame six. When we release the left foot immediately, the knee snaps back. We fitted one shift for each support period and allowed two nearby swing frames on either side to adjust. The average second difference of knee angles fell from 7.69 to 6.83 degrees per frame squared. We paid for it with more pose error. Standard Soldier got slightly worse. |
| 12 | 0:25 | Contact timing changed the size of the benefit. Only five running pairs qualified in E5. In a separate test we reduced arm overlap with a torso capsule while keeping hand displacement under four centimetres. Our next step is independent contact labels. Thank you. |

## 第 10 页 · 90 秒现场演示

**0–15 秒，指中间蓝色角色。** “The blue character holds its ankle almost still. But the foot rotates, so a point on the shoe can still move. Let’s watch the left foot.”

**15–35 秒，切到视频全屏播放。** 橙色保留原动作，蓝色固定踝，绿色允许锚点随脚掌滚动。近景慢放时说 “In frames seven to eight, the blue ankle moves only 0.07 millimetres. The sole moves 14.09. The green sole moves 1.44.” 这三个数是单帧对，切勿说成整段均值。

**35–65 秒，回到 PPT。** “We keep the same stance windows and estimate how the sole rolls with one set of vertices. The ankle target moves in the opposite direction. We then measure displacement using a separate set of vertices. The left image is one Xbot example. The right numbers average the six walking cases equally.”

**65–90 秒，解释窗口。** “The drop is 84.6 percent on the 80 pairs selected by our ankle detector. We kept the same poses and changed which frames we scored. With the standard rigs’ timing, we measured a 5.8 percent reduction over 165 pairs. Neither detector gives us ground truth.”

## 追问时打开离线实验室

打开 CS440_Lab.html，默认是短腿 Soldier 左腿第 6 帧。点 −1、+1 来回看第 5、6 帧。绿色曲线显示调整后的膝角保持了更长时间。点 E7 看三行时间窗。点 E8 对照手位上限。换电脑时将所有文件一同解压。60 秒 showcase.mp4 可代替页面，18 秒开始讲膝盖，41 秒开始讲接触时机，51 秒开始讲手臂。

- **84.6% 和 5.8% 矛盾吗？** 同一批求解结果，前者用目标踝判定的 80 对，后者用标准比例角色的脚跟或前掌距估计地面 20 mm 内的 55 个源帧对映射三种比例，共 165 对。这些帧可能包括摆动期。两种结果都按六组等权。不要把 5.8% 说成最终真实改善。
- **E6 为什么有用？** 每段支撑只允许整段目标共同平移，保留目标在段内的逐帧增量。与 E5 滚动方案比，整段双膝屈曲角二阶差分 RMS 均值下降约 11.2%，末端位置误差从身高的 0.319% 增至 0.435%。只有短腿 Soldier 的单帧绝对峰值下降。
- **E8 解决了穿模吗？** 只说明前臂和手部顶点相对同一躯干胶囊的平均内陷深度从 3.34 降至 1.26 mm。随后对选定的前臂、手和躯干网格检查三角面相交，249 帧中有 114 帧相交降到 81 帧（权重 >0.5；>0.7 为 111 到 73），短腿 Soldier 行走 25 帧仍全部相交。动作接触意图仍需检查。
- **m2 到底怎么算？** 每只脚把连续两帧都判为支撑的水平踝位移逐对相加，除以身高，再对有定义的片段等权平均；没有连续支撑对的片段无定义。它不是“每个支撑帧平均位移”。
- **142 次实验是独立样本吗？** 142 条运行记录对应 94 种去重配置：E1 的 45 种都包含在 E2 的 75 种中，E3 新增 8 种，E4 新增 11 种。各取值为确定性计算且共用片段，不是 142 个独立样本。
- **E4 的覆盖偏差是什么？** 最严门限 (0.002, 0.02) 只有 1 对，m2=0，但换用默认门限选出的 8 对固定窗口，同一结果平均仍有 11.07 mm 踝位移；默认门限下该固定窗口为 0.03 mm。必须把覆盖对数和 m2 一起报告。

## 追问准备

- **为什么选择 12 mm 和 50 mm？** 12 mm 界定每只脚近底部的顶点带，50 mm 限制锚点累计偏移。估计参数固定。只改变评分带宽，6/12/24 mm 的降幅为 85.4%/84.6%/79.7%。尚未独立扫描 50 mm 限幅。
- **为什么要分奇偶顶点？** 分开估计和评分使用的顶点编号，降低直接重测求解目标的影响。相邻点共用蒙皮，仍有相关性。80 个帧对也不等于 80 个独立受试者。
- **是否所有方法都改善？** Soldier 标准比例行走只做根运动时是 1.64 mm，固定踝后反而是 3.54 mm，滚动后是 0.48 mm。这个反例正好解释为何需要观察鞋底。
- **是否证明了 VRoid 的效果？** E5 使用 Xbot 与 Soldier 的比例变体。VRoid 网页展示跨骨架动作迁移，采用独立的接触插值，用于展示，未计入 E5。
- **为什么 E1 的 0.438 m、旧视频的 0.370 m 和新实验的 0.415 m 不同？** 三者依次是原比例实验五段均值、较温和比例的 30 fps 单段演示、E5 原比例下 24 fps 的 walk 单段。
- **两套角色有哪些技术区别？** Soldier 的局部竖直方向与 Xbot 不同，水平误差应投影到世界地面。长腿脚趾方向也可能导致单轴缩放奇异，E5 在这一情况下使用局部等比缩放。
- **下一步最值得做什么？** 对新动作独立标注足跟和脚尖接触，比较接触窗口、鞋底漂移与膝部抖动，加入有腾空阶段的片段。不能把每帧最低点强行贴地套用到跳跃。

## 现场备选

投影失败时打开 comparison.jpg 与 findings.png。时间只剩一分钟时直接讲第 10 页，再交代跑步样本不足。原始证据在报告第 6 页表 4、第 7 页表 5–7 与数据表。pairs.csv 的 frame_index 从 0 开始，值 7 对应画面第 7 至第 8 帧。
