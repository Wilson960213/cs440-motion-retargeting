# CS440 答辩与提交

[项目首页](../README.md) ｜ [实验数据](../results/README.md) ｜ [复现与重建](../scripts/README.md) ｜ [整理和复核记录](../xx.md)

## 老师查看前端

下载 HTML 后，用桌面版 Chrome 或 Edge 打开本地文件。三个页面均可离线运行。3D 页面需要浏览器支持 WebGL 2。

| 入口 | 怎样复看 |
|---|---|
| [奶龙 3D 交互演示](https://github.com/Wilson960213/cs440-motion-retargeting/releases/download/cs440-lab-v2/Nailong_Motion_Lab.html) | 点击右上角「中文」。选行走，拖动腿长、臂长或头部滑杆可暂停。用「原比例」与「调整后」对比同一帧。C 切换肢体避碰，G 切换接地，B 显示骨骼，R 复位视角。 |
| [接触实验](https://github.com/Wilson960213/cs440-motion-retargeting/releases/download/cs440-lab-v2/CS440_Lab.html) | 在 E7 Contact 切换 10、20、30 mm，观察同一步里哪些帧会算作支撑。E6 和 E8 分别展示膝盖和手臂数据。 |
| [答辩放映页](https://github.com/Wilson960213/cs440-motion-retargeting/releases/download/cs440-lab-v2/CS440_Stage.html) | 第 2、7 页按空格播片。扩展桌面按 P 打开讲稿，T 开始计时。 |

[发布页](https://github.com/Wilson960213/cs440-motion-retargeting/releases/tag/cs440-lab-v2)含 104 秒完整版、44 秒短版和配乐。[原片与制作脚本](../demo/)保留组员的制作记录。原片可从[视频目录](../results/demo/)查看。

奶龙页面使用组员上传的两个 GLB 和 10 段动作。预览独立调整关节和最低点高度。极端比例可能改变动作或出现局部相交。报告 E12 的三位 VRoid 角色及原始实验结果保持不变。

## 答辩记录

[主讲课件](CS440_Defense.pptx)有 12 页，每页含演讲备注，末页说明两人分工。另有[投影 PDF](CS440_Slides.pdf)、[逐页讲稿](defense_guide.md)、[问答备片](CS440_QA.pptx)和[双语问答](cs440_qa_prep.md)。

按讲稿计时，Wang 负责第 1–5 页，0:25 播放[动作迁移](../results/defense/Slide_02_Transfer.mp4)。Luo 从 3:50 接手，4:50 播放[鞋底对照](../results/defense/Slide_07_Sole.mp4)，9:27 结束。两片各 22 秒。离线包 archive 目录保留旧版排练录音。

## 交给课程组

按[课程说明](course_requirements.md)和主分支记录的[12 月 14 日通知](https://github.com/Wilson960213/cs440-motion-retargeting/blob/4595aa5/docs/course_requirements.md)，答辩后由一位组员提交全组的一份材料。截止时间为 **12 月 20 日 23:59，UTC+8**。以 Moodle 原通知中的提交入口为准。

1. 核对 [PPTX](CS440_Defense.pptx) 与 [A4 报告](cs440_final_report.pdf)。报告为 8 页，表 4 在第 6 页，表 5–7 在第 7 页，表 8 在第 8 页。
2. `CS440_Submission.zip` 将以上两份文件放在一起，方便交接。若课程入口要求单独上传文件，请先解压。演示视频可选。内部离线包还含手卡、复核数据和采集工具。
3. 两位组员共同核对姓名、学号、引用、AI 使用说明和[素材出处](asset_provenance.md)。保存实际提交回执。仓库中未收录两人组队批准的原始记录。

## 现场证据和历史版本

[现场采集页](../results/defense/CS440_Field.html)供两位观察者独立标注、盲评、双人计时和投影验收。导出文件保存在本地。工具可用不代表已有参与者或教室试播记录。尚待处理的事项见[验收清单](closeout.md)。

| 需要追溯的内容 | 入口 |
|---|---|
| 提案与算法选择 | [原提案](cs440_project_proposal.pdf) · [文献与项目](references.md) · [E1–E4 方法细节](baseline.md) |
| 数字与结论 | [实验索引](../results/README.md) · [补充检查](validation.md) · [接触窗口实验](xx-contact.md) |
| 早期审查和最新回应 | [历史审查快照](../review/CS440_Review.md) · [逐项验收](closeout.md) · [按阶段记录](../xx.md) |
