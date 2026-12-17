# One motion, different bodies

Wang 负责第 1–5 页，3:35 交给 Luo。第 12 页结束为 9:10。10 分钟按组内排练预算计算，保留 50 秒。两段短片已经包含在时间内，边播边讲。

解压离线包。投影端打开 CS440_Stage.html，在第 2 页总时间 0:25 按空格播放 transfer.mp4，0:32 回到原页。第 7 页总时间 4:35 按空格播放 contact.mp4，4:55 回到原页。两片静音。箭头直接翻页，V 重播，S 切换半速，空格暂停，暂停后按逗号或句号逐帧看。PPTX 内置八幅 GIF，若用幻灯片放映请单独打开两个 MP4。

在第二台设备打开 CS440_Prompter.html，保持 rehearsal.mp3 同目录。用 R 遮稿回忆，Q 打开双语追问。计时器按计划走，投影页由人操作。合成音频只用于排练。计时与验收的真实记录请在 CS440_Field.html 单独保存。

| 页 | 时长 | 英文讲稿 |
|---|---|---|
| 1 | 0:20 | Watch the dancer’s shoes as she turns. If we hold her ankle still, can her shoe still slide? We transferred one dance to three avatars. Then we measured how the shoe moves on two test rigs. |
| 2 | 0:45 | Here is the same salsa step on three different bodies. Follow the skeleton, then watch all three dancers change direction together. We start with joint rotations from a Mixamo clip. We map twenty-two joints and adjust the distance the hips travel to match the new leg length. Each avatar keeps its own model and clothing. We checked fifteen motions on each of three original avatars, covering three thousand eight hundred and seven frames. To isolate the effect of proportions, we need a more controlled test. |
| 3 | 0:45 | Look at the orange runner and the shadow below it. Both runners use the same short-leg rig. Blue shows what happens when we correct its height. Copying the rotations leaves a gap. Across five clips, the short legs float by about forty-four centimetres on average. Making the legs longer reverses the error. The feet sink about forty-seven centimetres. These settings let us stress the solver in both directions. The blue runner shows the corrected height. But how do we recover forward travel? |
| 4 | 0:55 | Start at the hips. We map the rotations and set bone scales. A parent’s scale can stretch a moving shin as the knee bends. We then look for a low foot that changes little in height. That foot gives us a support interval. For a clip that runs in place, we estimate forward travel from how far the supporting foot moves backwards. Then we rotate the thigh and shin to bring the ankle closer to its target. Finally we shift the body vertically until the lowest foot vertex meets the floor. That step almost guarantees a small height error. It says little about sideways movement, or about a runner in the air. |
| 5 | 0:50 | Our contributions are a retargeting pipeline, a rolling anchor for the sole, and a way to test how contact timing affects the score. The first four experiments cover a hundred and forty-two runs and ninety-four distinct settings. For ankle travel, we add horizontal movement only when the same foot supports the body in two consecutive frames. We divide that total by character height. A run without such a pair gets no score. Standard Xbot averaged about a fifth of its height before correction. A tiny final value tells us the lock works. Luo will show why the sole can still move. |
| 6 | 0:45 | Think of a shoe turning around the ankle. The ankle is near the centre of rotation, while the heel and toe travel in arcs. We can measure that difference directly. From frame seven to eight, the blue ankle moves less than a tenth of a millimetre. Yet the sole slips by fourteen millimetres. Watch the green ankle move to compensate for the rotation. It travels about twelve millimetres, and the remaining sole drift falls to about one and a half. This is one frame pair. How often does it work? |
| 7 | 1:05 | We tested two rigs at three sets of proportions. The highlighted row shows short-leg Xbot. Its detector selects eight pairs of consecutive frames. Watch the left foot as the clip slows down. The blue side holds the ankle still. In green, the ankle moves as the foot rolls. Watch the close-up and compare the lower bars for the sole. Even when the green ankle moves farther, the surface can slide less. We fit and score different vertex numbers on the same skin. Some points share a position. All six walks improve. Giving each walk equal weight, drift drops from seven point eight seven to one point two one millimetres per pair. That sounds like a large improvement. But the detector also chooses which steps count. What if we change that choice? |
| 8 | 0:55 | Keep every pose exactly the same. Now replace the target detector with timing from the standard rig. We count a pair when the heel or forefoot stays near the floor in both frames. With a twenty millimetre band, we score a hundred and sixty-five pairs instead of eighty. The measured improvement falls from eighty-four point six percent to five point eight percent. Narrowing or widening the band changes the answer again. Why? The larger set includes moments near the edge of contact. Some may belong to swing. Both detectors use geometry. We need independent observers to tell us which moments really belong to support. |
| 9 | 0:45 | There is a second trap. If we put the shoe on the floor in every frame, our height score looks excellent. But the blue runner never leaves the ground. In green, we transfer sustained clearance from the source and suppress isolated peaks. On the selected run frames, both rigs retain about ninety-four percent of the original height. This measures height transfer. We also tested smoother releases in walking. The knee angle changes less abruptly, but the hands and feet deviate a little farther from their original positions. |
| 10 | 0:45 | We also checked whether the forearm or hand passes through the torso. Instead of relying only on a simplified arm shape, we tested intersections between selected triangles. With a forty millimetre wrist limit, the mesh search leaves seventy-four flagged frames. A wider limit clears all selected hits in the development set. But one wrist moves more than ten centimetres. That much movement could break an intentional touch. On two held-out motions we still find three hits, all in the sprint. We cannot claim a general collision solution. |
| 11 | 0:45 | Now look back at the dancer. On the left you can see space between the shoes and their shadows. The solver found a lower point on a transparent piece of clothing. When we use visible shoe vertices instead, the mean gap falls from about fifty-one millimetres to less than a tenth of a millimetre. That is exactly what the constraint enforces. Lowering the body cannot separate the legs. Out of a hundred and twenty-one frames each, we found intersections in thirty for A, thirty-eight for B and twenty-nine for C. |
| 12 | 0:35 | On the seventy-one pairs both detectors select, allowing ankle motion makes the sole steadier. On the extra ninety-four pairs from source timing, drift actually increases. Measure the sole and report which frames count as support. Our next test is to have independent observers label heel and toe contact on new walks. Thank you. We welcome your questions. |

## 两人分工与记忆线索

**1　0:00–0:20　Wang**　开场只问一个问题。让观众盯着鞋，再看脚踝。

**2　0:20–1:05　Wang**　第 5 秒播放 7 秒原版角色对照。结束后解释 22 根骨骼的旋转与髋部位移。

**3　1:05–1:50　Wang**　橙色看离地，蓝色看接地。长腿使误差反向，两个大数都是五段动作均值。

**4　1:50–2:45　Wang**　先找低且高度变化小的脚，再用支撑脚后移的中位数估计前进，最后用双骨 CCD 锁踝、用最低点落地。

**5　2:45–3:35　Wang**　解释总次数和独立配置数。H 是身高，缺少连续支撑时分数未定义。最后一句交给 Luo。

**6　3:35–4:20　Luo**　指向同一只左脚。先讲蓝色，再讲绿色。读的是第 7 到 8 帧，非整段均值。

**7　4:20–5:25　Luo**　指表中第二行。页内第 15 秒放 20 秒实验片。蓝色固定踝，绿色允许踝移动。视频结束后指回六行表。

**8　5:25–6:20　Luo**　强调只是换评分窗口，没有重新优化动作。80 对和 165 对来自不同窗口，不能混为一组。

**9　6:20–7:05　Luo**　蓝色强制接地，绿色保留持续腾空。两个百分数指保留高度。再用膝角解释平滑的代价。

**10　7:05–7:50　Luo**　图示标准 Soldier，数据表汇总 249 帧。区分胶囊深度和网格命中。手腕位移会破坏有意接触。

**11　7:50–8:35　Luo**　A 的旧算法把透明衣物当作接地点。两侧同机位。鞋或小腿相交仍有 A 30 帧、B 38 帧、C 29 帧，分母各 121。

**12　8:35–9:10　Luo**　最后解释 71 对与新增 94 对。不要把 84.6% 说成通用提升。留 50 秒机动。

## 追问时核对的读数

- 第 2–3 页。3,807 帧来自 22 个关节、3 个原版角色、每位 15 个动作。短腿离地 0.438 m，长腿下沉 0.470 m，取五段未校正 Xbot 的均值。
- 第 4–5 页。142 次运行，94 种配置，121 次踝指标有定义。标准 Xbot 五段为 0.210 H，步行为 0.786 H。固定 22 对时，三组 L4 为 0.04、19.35 和 32.45 mm/对。固定默认 8 对，严格、默认和宽松门限分别为 11.074、0.032、6.058 mm/对，最大可达比 1.0722 是求解前的几何比值。
- 第 6–7 页。固定踝和鞋底分别为 0.07 mm 和 14.09 mm，滚动后分别为 12.28 mm 和 1.44 mm。第 7 到 8 帧为单例。六组等权，80 对，7.87 降至 1.21 mm，降幅 84.6%。奇偶顶点编号分开，空间上有重合。
- 第 8 页。20 mm 源门限选 165 对，24.41 降至 23.01 mm，降幅 5.8%。同一批动作，评分帧不同。
- 第 9 页。Xbot 保留高度 94.4%，Soldier 为 94.6%。膝角二阶差分 RMS 从 7.69 降至 6.83 °/帧²，末端误差从 0.319% 上升到 0.435%。
- 第 10 页。249 帧的局部命中数依次为 114、81、74 和 0。胶囊平均表面深度 3.34 降至 1.26 mm，最大腕移 39.83 mm。网格宽档允许 125 mm，实测峰值 107.04 mm。留出动作有 3 of 183 帧命中，均在 Sprint。
- 第 11 页。旧解算器的 51.43 mm 均值针对 A 的 121 帧。相交计数为 A 30/121、B 38/121、C 29/121。
- 第 12 页。共同 71 对从 5.50 降至 0.87 mm，源独有 94 对从 39.47 升至 41.00 mm。另有 9 对只在目标窗口。
