# One motion, different bodies

解压后在 Chrome 或 Edge 中打开 CS440_Stage.html。使用扩展桌面，只让观众看到课件窗口。选择“演讲者模式”或按 P，在本机保留讲稿窗口。若只有镜像显示，改用普通放映，避免将备注投到大屏。

在课件窗口按 F 全屏，在讲稿窗口按 T 开始计时。方向键翻页。第 2 页和第 7 页按空格播放 22 秒短片，M 静音，V 重播。视频结束后回到原页。计时提示不会自动翻页。

Wang 讲第 1–5 页，3:50 交接。Luo 讲第 6–12 页，9:27 收尾。第 2 页在 0:25 开播，第 7 页在 4:50 开播。

CS440_Defense.pptx 每页原生备注含英文讲稿和中文提醒。用 PowerPoint 放映时启用演示者视图。两段短片另附 Slide_02_Transfer.mp4 和 Slide_07_Sole.mp4。PDF 只含观众页。

defense_guide.md 提供完整双人台词和核对读数。CS440_QA.pptx 与 PDF 用于追问。CS440_Lab.html 和 showcase.mp4 保持同目录。

## 第 12 页的项目分工

项目提案第 6 节规定，Wang Ruifan 准备素材、映射骨骼并归一化骨长。Luo Weicheng 负责 IK 锁脚、接地修正、指标和数据分析。两人共同完成实验、报告和幻灯片。

## 双人讲稿

### 1　One motion, different bodies

**Wang Ruifan　0:00–0:20**　开场先指舞者的鞋，再看脚踝。提问后停一拍。

**0:00**　We’re Group 23. I’m Wang Ruifan, and my teammate is Luo Weicheng.

**0:06**　Watch the dancer’s shoe as she turns. If the ankle stays still, can the sole still slide?

**0:15**　We transferred the same dance to three avatars to explore that question.

### 2　One dance drives three VRoid avatars

**Wang Ruifan　0:20–1:20**　第 5 秒播放第 2 页短片，边播边讲。短片结束后回到三人对照。

播放文件为 Slide_02_Transfer.mp4。

**0:20**　Let’s start with the same salsa step on three different bodies.

**0:25**　Follow the skeleton on the left. Now watch all three dancers change direction together.

**0:33**　On this shorter character, the ring marks where the foot landed. Watch the dot slide away.

**0:40**　Moving the arm out of the belly helps, but correcting the pose can lift the foot.

**0:47**　Back to our three dancers. We map twenty-two joint rotations from a Mixamo clip and scale hip travel to match each avatar’s leg length.

**1:01**　Each model keeps its own skeleton, clothing and skin weights. We tested fifteen motions on each avatar, covering 3,807 frames in total.

**1:14**　To isolate the effect of leg length, we changed just one rig.

### 3　Leg length changes where the feet land

**Wang Ruifan　1:20–2:05**　先指橙色人物脚下的空隙，再指蓝色。两个高度值来自五段动作的平均。

**1:20**　Look at the orange runner and the space between the feet and the floor. We shortened the legs but kept the same animation and skin weights.

**1:34**　Across five clips, the short legs leave a gap of about forty-four centimetres on average. Longer legs reverse the error. The feet sink about forty-seven centimetres below the floor.

**1:51**　The blue runner shows the height correction. That takes care of vertical position. What keeps a planted foot from sliding backwards?

### 4　How we place the foot

**Wang Ruifan　2:05–3:00**　按支撑、髋部前进、锁踝的顺序指图。最后区分垂直误差和水平滑动。

**2:05**　First, we map the rotations and scale the bones. Scaling a parent bone can also change how far the shin reaches as the knee bends.

**2:18**　We look for a foot that stays low and changes little in height. That gives us a likely support interval.

**2:29**　For motion recorded in place, we estimate forward travel from the median backward movement of the supporting foot.

**2:40**　Then inverse kinematics rotates the thigh and shin to bring the ankle towards its target. We shift the body vertically until the lowest foot vertex meets the floor.

**2:54**　That last step controls height. We still need to measure sliding.

### 5　What did the 142 runs test?

**Wang Ruifan　3:00–3:50**　区分 142 次运行和 94 种配置。H 表示身高。最后一句交给 Luo。

**3:00**　We ran 142 tests across 94 distinct configurations. The four experiments vary body proportions, correction stages, lock strength and support thresholds.

**3:13**　To measure ankle travel, we need the same foot to support the body in two consecutive frames. We add its horizontal movement across those pairs and divide by the character’s height.

**3:29**　Only 121 runs had a valid score. Without a pair, the score is undefined. A missing score does not mean zero sliding.

**3:41**　The corrected ankle barely moves on standard Xbot. Luo will show why the shoe can still slide.

### 6　A fixed ankle can hide a sliding sole

**Luo Weicheng　3:50–4:35**　Luo 接讲。同一只左脚，第 7 到 8 帧。先指蓝色，再指绿色。

**3:50**　Imagine turning a shoe around the ankle. The heel and toe sweep through an arc, even if the centre of rotation hardly moves.

**4:02**　Look at the blue foot from frame seven to eight. The ankle moves just 0.07 millimetres. The sole slides more than fourteen.

**4:14**　In green, the rolling anchor allows the ankle to move about twelve millimetres as the foot rotates. That compensation cuts sole drift to 1.44 millimetres.

**4:29**　That’s one pair of frames. Does the pattern hold across walks?

### 7　The rolling anchor reduces drift in six walks

**Luo Weicheng　4:35–5:42**　第 15 秒播放第 7 页短片。看蓝、绿两侧的鞋底读数。播完回到表格第二行。

播放文件为 Slide_07_Sole.mp4。

**4:35**　We tested two rigs with three sets of proportions each. In the highlighted row, the detector found eight consecutive support pairs for short-legged Xbot. Watch the left foot.

**4:50**　Compare the blue and green shoes.

**4:54**　With the ankle fixed, the sole slides fourteen millimetres here. The rolling anchor cuts that to about one and a half.

**5:05**　Across six walks, the improvement depends on which frames we count.

**5:12**　Back in the table, the highlighted row averages all eight pairs. Sole drift falls from 7.65 to 1.10 millimetres. We see a reduction in every row.

**5:26**　Giving each walk equal weight, the mean falls from 7.87 to 1.21 millimetres. The target detector chose those frames. What happens if we change that choice?

### 8　Contact timing changes the measured gain

**Luo Weicheng　5:42–6:37**　强调姿势完全相同，只换评分帧。先指 80 对，再指 165 对。

**5:42**　We kept every pose exactly the same. Then we used the standard rig to decide when the foot was supporting the body.

**5:54**　We count a pair if the heel or forefoot stays within twenty millimetres of the floor in both frames. That gives us 165 pairs instead of 80.

**6:08**　The measured reduction in drift falls from 84.6 percent to 5.8 percent. Changing the threshold again changes the score.

**6:20**　The wider window includes moments near the edge of contact. Some may belong to swing. Both rules infer contact from geometry, so we still need independent labels.

### 9　The solver can erase a runner’s flight

**Luo Weicheng　6:37–7:22**　蓝色强制接地，绿色保留腾空。94% 指保留的高度。

**6:37**　If we put the shoe on the floor in every frame, the height error looks excellent. But the blue runner loses the flight phase.

**6:49**　For the green runner we preserve sustained clearance from the source and suppress isolated peaks. On the selected running frames, Xbot and Soldier each retain about ninety-four percent of the source height.

**7:07**　We also smoothed the release during walking. The knee angle changes less abruptly, but the hands and feet move a little farther from their original positions.

### 10　More arm clearance costs wrist motion

**Luo Weicheng　7:22–8:07**　先读 40 mm 限制下的 74 帧，再读 125 mm 那行。开发集与留出集分开讲。

**7:22**　We checked whether selected triangles on the hand or forearm intersect the torso. With a forty-millimetre wrist limit, the mesh search leaves seventy-four flagged frames out of 249.

**7:37**　Increasing the limit clears every selected hit in the development set. But one wrist moves more than ten centimetres. That could break an intentional touch.

**7:52**　On two held-out motions, three of 183 frames still have intersections. All three occur during the sprint. We still need to protect intentional contact.

### 11　The solver grounded the wrong surface

**Luo Weicheng　8:07–8:52**　对照鞋面与影子。51.43 mm 是 A 的整段均值。左右腿相交是另一项检查。

**8:07**　Look at the dancer’s shoes again. On the left, a transparent part of the clothing extends below the visible sole. The solver chose that lower point.

**8:21**　When we fit visible shoe vertices instead, the mean gap falls from 51.43 millimetres to under a tenth of a millimetre. That’s what the height constraint directly enforces.

**8:36**　Lowering the whole body cannot separate the legs. Across 121 frames per avatar, we found shoe or shin intersections in thirty frames for A, thirty-eight for B and twenty-nine for C.

### 12　Which frames should count as contact?

**Luo Weicheng　8:52–9:27**　先说 71 对和 94 对的差异，再指分工。说完留在本页，邀请提问。

**8:52**　On the 71 pairs both detectors select, the sole slides less. On the extra 94 pairs selected by source timing, drift increases slightly.

**9:04**　That’s why we report which frames count. Next, we’d ask independent observers to label contact.

**9:12**　Wang prepared the assets and mapped the skeletons. I handled foot locking, grounding and evaluation. We ran the experiments and wrote the report and slides together.

**9:24**　Thank you. We welcome your questions.

## 追问时核对的读数

- 第 2–3 页。3,807 帧来自 22 个关节、3 个原版角色、每位 15 个动作。短腿离地 0.438 m，长腿下沉 0.470 m，取五段未校正 Xbot 的均值。
- 第 4–5 页。142 次运行，94 种配置，121 次踝指标有定义。标准 Xbot 五段为 0.210 H，步行为 0.786 H。固定 22 对时，三组 L4 为 0.04、19.35 和 32.45 mm/对。固定默认 8 对，严格、默认和宽松门限分别为 11.074、0.032、6.058 mm/对，最大可达比 1.0722 是求解前的几何比值。
- 第 6–7 页。固定踝和鞋底分别为 0.07 mm 和 14.09 mm，滚动后分别为 12.28 mm 和 1.44 mm。第 7 到 8 帧为单例。六组等权，80 对，7.87 降至 1.21 mm，降幅 84.6%。奇偶顶点编号分开，空间上有重合。
- 第 8 页。20 mm 源门限选 165 对，24.41 降至 23.01 mm，降幅 5.8%。同一批动作，评分帧不同。
- 第 9 页。Xbot 保留高度 94.4%，Soldier 为 94.6%。膝角二阶差分 RMS 从 7.69 降至 6.83 °/帧²，末端误差从 0.319% 上升到 0.435%。
- 第 10 页。249 帧的局部命中数依次为 114、81、74 和 0。胶囊平均表面深度 3.34 降至 1.26 mm，最大腕移 39.83 mm。网格宽档允许 125 mm，实测峰值 107.04 mm。留出动作有 3 of 183 帧命中，均在 Sprint。
- 第 11 页。旧解算器的 51.43 mm 均值针对 A 的 121 帧。相交计数为 A 30/121、B 38/121、C 29/121。
- 第 12 页。共同 71 对从 5.50 降至 0.87 mm，源独有 94 对从 39.47 升至 41.00 mm。另有 9 对只在目标窗口。
