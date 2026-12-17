# CS440 答辩与提交

[项目首页](../README.md) ｜ [实验数据](../results/README.md) ｜ [复现与重建](../scripts/README.md) ｜ [整理和复核记录](../xx.md)

## 上台用哪一份

**主讲用 [CS440_Defense.pptx](CS440_Defense.pptx)**，共 12 页，含讲者备注。[投影 PDF](CS440_Slides.pdf) 的每页与主讲版对应。[早期底稿](archive/)仅用于追溯 E1–E4。

场次为 12 月 18 日 15:30–18:20，N319，Group 23，第 19 顺位。组内规划 9 分 10 秒，两段视频已经计入，另留 50 秒。现场时长以老师安排为准。

| 总计时 | 谁讲 | 现场动作 |
|---|---|---|
| 0:00–3:35 | Wang，第 1–5 页 | 第 2 页在 0:25 播放 [transfer.mp4](../results/defense/transfer.mp4)，0:32 返回。跟着骨架看 A，再看三名角色的同一段舞步。说明动作迁移、落脚和测量方法。 |
| 3:35–7:05 | Luo，第 6–9 页 | 第 6 页看脚踝和鞋底。第 7 页在 4:35 播放 [contact.mp4](../results/defense/contact.mp4)，4:55 返回。第 8 页解释两种接触判定，第 9 页讲腾空。 |
| 7:05–9:10 | Luo，第 10–12 页 | 限制手腕位移的代价、鞋底高度与双腿相交、两种接触判定的共同帧和新增帧。 |

- **放映**　[生成离线包](../scripts/README.md)后完整解压，在 Chrome 中打开 `CS440_Stage.html`。空格播放或翻页，方向键直接翻页，V 重播，S 切换半速，暂停后用逗号和句号逐帧查看。8 处动图和两段影片都在页面内。
- **备份**　PPTX 内嵌 8 幅 GIF，放映时另开两段 MP4。若设备不支持，直接用 [投影 PDF](CS440_Slides.pdf) 第 6–8 页讲单帧对、六组均值和接触窗口。
- **排练**　第二台设备打开 `CS440_Prompter.html`，保留同目录的 `rehearsal.mp3`。R 遮稿，Q 查看问答。按[逐页讲稿](defense_guide.md)练习，参考双声线合成示范。用[现场核对清单](rehearsal_checklist.md)记录真人时间。
- **问答**　[6 页备片](CS440_QA.pptx)和[备片 PDF](CS440_QA.pdf)独立于主讲版。[双语回答](cs440_qa_prep.md)包含数字与边界。膝角追问可打开 `CS440_Lab.html`，保留同目录的 `showcase.mp4`。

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
