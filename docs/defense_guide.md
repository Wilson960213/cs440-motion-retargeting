# 12 月 18 日答辩手卡

**主讲 9 分 10 秒，含第 2 页 7 秒舞蹈和第 10 页 20 秒鞋底演示。** 预留 50 秒缓冲。先打开 CS440_Defense.pptx，另开 transfer.mp4 和 contact.mp4，均停在开头。两个片段都由主讲人现场解说。视频外置，断网可用。若视频无法播放，保留 PPT 静帧并照常讲。

**单文件放映任选。** 打开离线包中的 `CS440_Stage.html`，使用全屏放映。按空格推进，到第 2、10 页时第一次按空格播放，结束后仍停在原页，再按空格翻页。V 重播，方向键直接翻页，F 切换全屏。它内置投影版页面和两段视频。需要查看备注或改字时请用 PowerPoint。

## 开场与分工建议

Wang 负责第 1–5 页，讲清角色比例、支撑检测与根运动，目标 3 分 35 秒。Luo 负责第 6–12 页，在 6 分 25 秒时进入第 10 页。两位都需能解释表 4 的统计单位，并按实际工作说明分工及 AI 使用情况。

| 页码 | 用时 | 英文讲述要点 |
|---|---:|---|
| 1 | 0:25 | Watch the shoes as this dancer turns. A common way to stop sliding is to fix the ankle in place. Would that keep the whole shoe still? We transferred a dance to VRoid avatars, then tested that question on two rigs where we could measure the soles. |
| 2 | 0:45 | Watch the dancer turn with the skeleton. Now the same salsa drives a second avatar. We map rotations at 22 joints and scale hip travel to the new leg length. We checked 15 motions on each of three original VRoid avatars, covering 3,807 frames. That lets us check the transfer and shoe height. To isolate why a shoe moves, we need to hold the character and the motion constant. |
| 3 | 1:00 | To isolate the problem, we tested Xbot with the same motion and different bone lengths. The short setting halves both leg segments. Now look at the orange pose and its shadow. Across five clips the feet float by 0.438 m on average. Blue shows the corrected pose. We also tested the opposite extreme. Longer legs sink 0.470 m into the floor. These are controlled stress tests. They tell us which part of the solver needs to change. They do not measure how natural the dancer looks. |
| 4 | 0:40 | First we move the hips to set height and recover forward travel. A two-bone solver then positions the ankle. We use the shoe surface to set the final height. Look at the left foot from frame seven to eight. With a fixed target the ankle moves just 0.07 mm, yet the sole moves 14.09 mm. Letting the ankle travel 12.28 mm in response to foot roll reduces sole drift to 1.44 mm. |
| 5 | 0:45 | We ran 142 trials across 94 distinct configurations. The first experiment repeats part of the second. We checked arm overlap, ground height and changes to the original pose. For the ankle score, we sum horizontal travel while the same foot supports the body in consecutive frames. Then we divide by height. Without a pair, the score is undefined. Luo will show why the choice of frames changes our answer. |
| 6 | 0:45 | Standard Xbot averaged 0.210 H across five clips. Walking alone scored 0.786 H. Short and long legs each have four valid clips because running gave no consecutive support pairs. On the same 22 standard walk pairs, L4 drift was 0.04, 19.35 and 32.45 mm per pair. Only two pairs qualified on all three rigs. |
| 7 | 0:40 | The capsule method reduced depth from 3.34 to 1.26 mm. A wrist moved up to 39.83 mm. In 249 frames, hits fell from 114 to 81. Checking the mesh reduced that to 74. A wider limit cleared all 25 Soldier walk frames but let a wrist move 107.04 mm. That could break a deliberate touch. On two held-out motions, 3 of 183 frames still intersected. |
| 8 | 0:45 | Recovering travel cut the ankle score by 68.7%. Grounding every frame also erased the gap during running. The green version transfers sustained source height unless a foot registers support. We retained 94.4% on Xbot and 94.6% on Soldier. This tests height transfer. We still need independent labels to evaluate contact detection. |
| 9 | 0:40 | Remember the dancer? The original solver placed a transparent piece of clothing on the floor. Look at the space between her shoes and their shadows. Across 121 frames the mean gap fell from 51.43 mm to under 0.1 mm when we used the soles. The legs or shoes still intersect in 30 of 121 frames. So we fixed height. What about sideways slip? |
| 10 | 1:30 | First point to the highlighted row for the 8-pair example, then play contact.mp4 for 20 seconds. For the six walks, target timing gives 7.87 to 1.21 mm per pair on 80 pairs, down 84.6%. Source timing gives 24.41 to 23.01 mm on 165 pairs, down 5.8%. See the four cues below. |
| 11 | 0:50 | Watch the left knee at frame six. The hard release ends abruptly. We fitted one shift per support period and adjusted two neighboring frames on either side. The knee angle second-difference RMS fell from 7.69 to 6.83 degrees per frame squared. End-effector error rose from 0.319% to 0.435% of height. Standard Soldier got slightly worse on both knee variation and sole drift. |
| 12 | 0:25 | A fixed ankle can hide a sliding shoe. On 71 shared pairs, sole drift fell from 5.50 to 0.87 mm. On 94 extra pairs, it rose from 39.47 to 41.00 mm. We need independent contact labels to judge those frames. Thank you. |

## 第 2 页 · 先看迁移

0–5 秒指向支撑脚。总计时 0:30 时播放 transfer.mp4。前 4 秒对照左边的 Mixamo 关节和右边的原版 A，后 3 秒看原版 B 跳同一段萨尔萨。0:37 回到第 2 页，解释 22 个关节与髋位移。1:10 翻到第 3 页。播放失败就对照第 2 页的骨架与脚尖，不重启视频。第 1 页是原版 B 的第 50 帧。第 2 页和第 9 页都取自原版 A 的第 92 帧。三套原版角色都参与 E12，片中只出现 A、B。

**交接句**　Wang 在 3:35 前说完 “Luo will show why the choice of frames changes our answer.” Luo 翻到第 6 页，先指标准行。第 7 页说明手臂碰撞是另一种约束代价，第 8 页回到脚下，举跑步时必须离地的反例。

## 第 9 页 · 对照图怎么读

先指左侧鞋底和影子之间的空隙，再指右侧最低点。两张图共用第 92 帧、同一镜头和地面。单帧最低点从 55.19 mm 到 0，右侧统计覆盖全部 121 帧。左右鞋和小腿在第 92 帧没有检出相交，A 的全段仍有 30 帧检出。视频保留了原始动作。不要把鞋底落地说成解决了穿模。

## 第 10 页 · 90 秒现场演示

**0–15 秒，指表格中高亮的 Xbot short 行。** “Across eight pairs, sole drift fell from 7.65 to 1.10 millimetres. How can an ankle stay still while a shoe slides? Watch the left foot.”

**15–35 秒，切到视频全屏播放。** 橙色保留原动作，蓝色固定踝，绿色允许锚点随脚掌滚动。近景慢放时说 “In frames seven to eight, the blue ankle moves only 0.07 millimetres. The sole moves 14.09. The green sole moves 1.44.” 这三个数是单帧对，切勿说成整段均值。

**35–65 秒，回到 PPT。** “We keep the same stance windows and estimate how the sole rolls with one set of vertices. The ankle target moves in the opposite direction. We then measure displacement using a separate set of vertices. The left image is one Xbot example. The right numbers average the six walking cases equally.”

**65–90 秒，解释窗口。** “On 80 pairs from the target detector, drift fell from 7.87 to 1.21 millimetres, down 84.6 percent. We kept the poses fixed. On 165 pairs from the source timing, drift fell from 24.41 to 23.01 millimetres, down 5.8 percent. Neither rule gives us independent labels.”

## 追问时打开离线实验室

打开 CS440_Lab.html，默认是短腿 Soldier 左腿第 6 帧。点 −1、+1 来回看第 5、6 帧。绿色曲线显示调整后的膝角保持了更长时间。点 E7 看三行时间窗。点 E8 对照手位上限。换电脑时将所有文件一同解压。60 秒 showcase.mp4 可代替页面，18 秒开始讲膝盖，41 秒开始讲接触时机，51 秒开始讲手臂。

- **84.6% 和 5.8% 矛盾吗？** 同一批求解结果，前者用目标踝判定的 80 对，后者用标准比例角色的脚跟或前掌距估计地面 20 mm 内的 55 个源帧对映射三种比例，共 165 对。这些帧可能包括摆动期。两种结果都按六组等权。不要把 5.8% 说成最终真实改善。
- **E6 为什么有用？** 每段支撑只允许整段目标共同平移，保留目标在段内的逐帧增量。与 E5 滚动方案比，整段双膝屈曲角二阶差分 RMS 均值下降约 11.2%，末端位置误差从身高的 0.319% 增至 0.435%。只有短腿 Soldier 的单帧绝对峰值下降。
- **E8 解决了穿模吗？** 只说明前臂和手部顶点相对同一躯干胶囊的平均内陷深度从 3.34 降至 1.26 mm。随后对选定的前臂、手和躯干网格检查三角面相交，249 帧中有 114 帧相交降到 81 帧（权重 >0.5；>0.7 为 111 到 73），短腿 Soldier 在 E8 行走 25 帧仍全部相交。E10 放宽至 125 mm 后该段为 0/25，E11 留出仍有 3/183。动作接触意图仍需检查。
- **m2 到底怎么算？** 每只脚把连续两帧都判为支撑的水平踝位移逐对相加，除以身高，再对有定义的片段等权平均；没有连续支撑对的片段无定义。它不是“每个支撑帧平均位移”。
- **142 次实验是独立样本吗？** 142 条运行记录对应 94 种去重配置：E1 的 45 种都包含在 E2 的 75 种中，E3 新增 8 种，E4 新增 11 种。各取值为确定性计算且共用片段，不是 142 个独立样本。
- **E4 的覆盖偏差是什么？** 最严门限 (0.002, 0.02) 只有 1 对，m2=0，但换用默认门限选出的 8 对固定窗口，同一结果平均仍有 11.074 mm 踝位移；默认门限下该固定窗口为 0.032 mm。宽门限为 6.058 mm，最大伸展比 1.0722。必须把覆盖对数和 m2 一起报告。

## 追问准备

- **第 6 页两种单位如何对应？** 上表是各自支撑窗口内的累计踝位移除以身高，按片段等权。下行统一用标准 Xbot 的 22 个步行帧对，单位是 mm/对。三组都认可的只有右脚 1–2 帧和左脚 16–17 帧。统一时间可能纳入其他比例的摆动期。
- **第 8 页是不是检测准确率？** 只比较高度。两条 17 帧跑步各有 8 和 6 帧高于 5 mm，移植后的均值分别为 36.134 和 36.866 mm。行走第 20 帧既高于阈值又有支撑信号。
- **第 12 页为什么要分组？** 共同的 71 对由 5.50 降至 0.87 mm，源窗口独有的 94 对由 39.47 升至 41.00 mm。另 9 对只在目标窗口。每种统计都先按案例求均值再等权，不能按总对数直接还原降幅。打开 CS440_Window_Check.html 查看。
- **视频从哪里来？** 主片使用 Blender 实验轨迹和变形网格离线制作，网页单独提供交互回放。作品集使用 Cycles 离线渲染。答辩时不依赖实时求解。

- **为什么选择 12 mm 和 50 mm？** 12 mm 界定每只脚近底部的顶点带，50 mm 限制锚点累计偏移。估计参数固定。只改变评分带宽，6/12/24 mm 的降幅为 85.4%/84.6%/79.7%。另将评分带固定在 12 mm，限幅取 25、50、75 mm 时，六组均值为 2.204、1.208、1.137 mm/对。该扫描复用同一批数据。
- **为什么要分奇偶顶点？** 分开估计和评分使用的顶点编号，降低直接重测求解目标的影响。相邻点共用蒙皮，仍有相关性。80 个帧对也不等于 80 个独立受试者。
- **是否所有方法都改善？** Soldier 标准比例行走只做根运动时是 1.64 mm，固定踝后反而是 3.54 mm，滚动后是 0.48 mm。这个反例正好解释为何需要观察鞋底。
- **是否证明了 VRoid 的效果？** E5 使用 Xbot 与 Soldier 的比例变体。E12 另测原始 VRoid 的关节旋转与落地，网页沿用独立接触插值。原版 A、B 出现在第 2 页短片中。归档的两套衍生造型不参与跨角色统计。
- **为什么 E1 的 0.438 m、旧视频的 0.370 m 和新实验的 0.415 m 不同？** 三者依次是原比例实验五段均值、较温和比例的 30 fps 单段演示、E5 原比例下 24 fps 的 walk 单段。
- **两套角色有哪些技术区别？** Soldier 的局部竖直方向与 Xbot 不同，水平误差应投影到世界地面。长腿脚趾方向也可能导致单轴缩放奇异，E5 在这一情况下使用局部等比缩放。
- **下一步最值得做什么？** 对新动作独立标注足跟和脚尖接触，比较接触窗口、鞋底漂移与膝部抖动，加入有腾空阶段的片段。不能把每帧最低点强行贴地套用到跳跃。

## 现场备选

投影失败时打开 comparison.jpg 与 findings.png。时间只剩一分钟时直接讲第 10 页，再交代跑步样本不足。原始证据在报告第 6 页表 4、第 7 页表 5–7 与数据表。pairs.csv 的 frame_index 从 0 开始，值 7 对应画面第 7 至第 8 帧。
