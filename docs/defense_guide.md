# 12 月 18 日答辩手卡

**主讲 9 分 10 秒，含第 2 页 15 秒舞蹈和第 10 页 20 秒鞋底演示。** 预留 50 秒缓冲。先打开 CS440_Defense.pptx，另开 portfolio_demo.mp4 和 contact.mp4，均停在开头。两个片段都由主讲人现场解说。视频外置，断网可用。若视频无法播放，保留 PPT 静帧并照常讲。

**单文件放映任选。** 打开离线包中的 `CS440_Stage.html`，使用全屏放映。按空格推进，到第 2、10 页时第一次按空格播放，结束后仍停在原页，再按空格翻页。V 重播，方向键直接翻页，F 切换全屏。它内置投影版页面和两段视频。需要查看备注或改字时请用 PowerPoint。

## 开场与分工建议

Wang 负责第 1–5 页，讲清角色比例、支撑检测与根运动，目标 3 分 35 秒。Luo 负责第 6–12 页，在 6 分 25 秒时进入第 10 页。两位都需能解释表 4 的统计单位，并按实际工作说明分工及 AI 使用情况。

| 页码 | 用时 | 英文讲述要点 |
|---|---:|---|
| 1 | 0:25 | Imagine you have animated a dance for a game. Now the same character needs a miniature version. What happens to the footsteps if you reuse that dance? We kept the face and outfit, changed the body and tested the motion. |
| 2 | 0:45 | Play portfolio_demo.mp4 for 15 seconds. Follow the skeleton on the left and the dancer on the right. Now watch all three versions step together. The second dancer is another VRoid model. We transfer 22 joint rotations and scale hip travel to leg length. We checked 15 clips on each of 3 original avatars, covering 3,807 frames. The two smaller builds are edits of Avatar A. |
| 3 | 1:00 | To isolate the problem, we tested Xbot with the same motion and different bone lengths. The short setting halves both leg segments. Now look at the orange pose and its shadow. Across five clips the feet float by 0.438 m on average. Blue shows the corrected pose. We also tested the opposite extreme. Longer legs sink 0.470 m into the floor. These are controlled stress tests. They tell us which part of the solver needs to change. They do not measure how natural the dancer looks. |
| 4 | 0:40 | L1 adjusts root height. L2 recovers travel from supporting feet. L3 uses iterative two-bone CCD to lock the ankle horizontally. L4 grounds the foot mesh. Now watch the sole. From frame seven to eight it moves 14.09 mm with the ankle fixed. Letting the target roll cuts that to 1.44 mm. |
| 5 | 0:45 | The 142 runs cover 94 distinct configurations. We measure arm overlap using a capsule, ankle drift from joint motion, floor distance from foot vertices, and pose change from joint rotations and end points. For m2 we sum horizontal ankle travel over consecutive support pairs and divide by height. Luo will show why the window matters. |
| 6 | 0:45 | Standard Xbot averaged 0.210 H across five clips. Walking alone scored 0.786 H. Short and long legs each have four valid clips because running gave no consecutive support pairs. On the same 22 standard walk pairs, L4 drift was 0.04, 19.35 and 32.45 mm per pair. Only two pairs qualified on all three rigs. |
| 7 | 0:40 | The capsule edit cuts depth from 3.34 to 1.26 mm with a peak hand shift of 39.83 mm. Across 249 frames, intersections fall from 114 to 81. A mesh search leaves 74 at the same wrist limit. A wider limit clears all 25 Soldier walk frames, but one wrist moves 107.04 mm. On two held-out motions, 3 of 183 frames still intersect. A wide correction can break an intentional touch. |
| 8 | 0:45 | Recovering travel cut the ankle score by 68.7%. Grounding every frame also erased the gap during running. The green version transfers sustained source height unless a foot registers support. We retained 94.4% on Xbot and 94.6% on Soldier. This tests height transfer. We still need independent labels to evaluate contact detection. |
| 9 | 0:40 | Remember the dancer? Her shoes floated even when the solver reported contact. Part of the original clothing mesh was transparent and extended below the shoes. Over 121 salsa frames, Avatar A had a mean absolute shoe gap of 51.43 mm. We now ground the actual shoe vertices. This solves height on the fitted frames. Can the foot still slide sideways? |
| 10 | 1:30 | Use the sequence below, including the video. |
| 11 | 0:50 | Watch the left knee at frame six. The hard release ends abruptly. We fitted one shift per support period and adjusted two neighboring frames on either side. The knee angle second-difference RMS fell from 7.69 to 6.83 degrees per frame squared. End-effector error rose from 0.319% to 0.435% of height. Standard Soldier got slightly worse on both knee variation and sole drift. |
| 12 | 0:25 | Our dancer can reuse the motion. But a claim about slip depends on timing. Drift fell from 5.50 to 0.87 mm on 71 shared pairs and rose from 39.47 to 41.00 on the 94 extra pairs. Next we need independent contact labels. Thank you. |

## 第 2 页 · 先看迁移

0–5 秒请观众看脚。第 5 秒播放 15 秒短片，前 4 秒左边是原始 Mixamo 关节，右边是 A。接着 4 秒让观众看三个造型，然后同舞换 B，最后 A 的三种造型换动作。第 20 秒回到 PPT，解释 22 骨映射与髋位移。只在备用问答中打开 HTML。动画慢或断网时第 1、2、9、12 页就是故事线。

## 第 10 页 · 90 秒现场演示

**0–15 秒，指中间蓝色角色。** “The blue character holds its ankle almost still. But the foot rotates, so a point on the shoe can still move. Let’s watch the left foot.”

**15–35 秒，切到视频全屏播放。** 橙色保留原动作，蓝色固定踝，绿色允许锚点随脚掌滚动。近景慢放时说 “In frames seven to eight, the blue ankle moves only 0.07 millimetres. The sole moves 14.09. The green sole moves 1.44.” 这三个数是单帧对，切勿说成整段均值。

**35–65 秒，回到 PPT。** “We keep the same stance windows and estimate how the sole rolls with one set of vertices. The ankle target moves in the opposite direction. We then measure displacement using a separate set of vertices. The left image is one Xbot example. The right numbers average the six walking cases equally.”

**65–90 秒，解释窗口。** “The drop is 84.6 percent on the 80 pairs selected by our ankle detector. We kept the same poses and changed which frames we scored. With the standard rigs’ timing, we measured a 5.8 percent reduction over 165 pairs. Neither detector gives us ground truth.”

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
- **是否证明了 VRoid 的效果？** E5 使用 Xbot 与 Soldier 的比例变体。E12 另测原始 VRoid 的关节旋转与落地，网页沿用独立接触插值。两套衍生造型只展示动作效果，不参与跨角色统计。
- **为什么 E1 的 0.438 m、旧视频的 0.370 m 和新实验的 0.415 m 不同？** 三者依次是原比例实验五段均值、较温和比例的 30 fps 单段演示、E5 原比例下 24 fps 的 walk 单段。
- **两套角色有哪些技术区别？** Soldier 的局部竖直方向与 Xbot 不同，水平误差应投影到世界地面。长腿脚趾方向也可能导致单轴缩放奇异，E5 在这一情况下使用局部等比缩放。
- **下一步最值得做什么？** 对新动作独立标注足跟和脚尖接触，比较接触窗口、鞋底漂移与膝部抖动，加入有腾空阶段的片段。不能把每帧最低点强行贴地套用到跳跃。

## 现场备选

投影失败时打开 comparison.jpg 与 findings.png。时间只剩一分钟时直接讲第 10 页，再交代跑步样本不足。原始证据在报告第 6 页表 4、第 7 页表 5–7 与数据表。pairs.csv 的 frame_index 从 0 开始，值 7 对应画面第 7 至第 8 帧。
