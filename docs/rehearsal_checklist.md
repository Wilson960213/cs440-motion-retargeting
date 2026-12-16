# 12 月 18 日答辩现场核对清单

场次：12 月 18 日 15:30–18:20，N319，第 19 顺位。单组限时以老师现场安排为准；彩排预算为主讲 9 分 10 秒（含第 10 页 20 秒视频）+ 50 秒缓冲。详细讲稿与追问口径见 [defense_guide.md](defense_guide.md) 和 [cs440_qa_prep.md](cs440_qa_prep.md)。

## 出发前（12/17 晚或 12/18 上午）

- [ ] 将 `CS440_Defense_1217.zip` 整包解压到独立目录。文件总数与各项 SHA-256 见 `manifest.json`。
- [ ] 确认同目录有：`CS440_Defense.pptx`、`CS440_Slides.pdf`、`contact.mp4`、`showcase.mp4`、`CS440_Lab.html`、`cs440_final_report.pdf`、`defense_guide.md`、`cs440_qa_prep.md`、`comparison.jpg`、`findings.png`、`portfolio_demo.mp4`、`poster_*.png`、`collision_highlight.png`、`CS440_Window_Check.html`、`closeout.md`。
- [ ] 断网试放：PPT 打开正常、`contact.mp4` 从头能播放、`CS440_Lab.html` 双击可交互、`portfolio_demo.mp4` 可播。
- [ ] 备一份 U 盘 + GitHub 仓库链接（`codex/defense-motion-lab`，草稿 PR #9）；不要临时从 main 下载，main 是旧版 7 页报告。
- [ ] 把 `contact.mp4` 暂停在开头，PPT 打开在第 1 页，关闭通知/休眠/屏保。

## 设备与投影

- [ ] 确认投影分辨率与比例（16:9），PPT 第 10 页静帧与视频全屏切换不黑屏；如双屏，提前确定视频在哪块屏全屏。
- [ ] 测试空格播放/暂停、←/→ 翻页；`contact.mp4` 无声，不需要音响。
- [ ] 准备手机秒表；确认翻页器（如有）与键盘空格不冲突。

## 计时彩排（两位组员完整走一遍）

- [ ] 第 1–5 页：**3 分 35 秒**，第 5 页结束处换人。
- [ ] 第 6–9 页：到第 10 页前应约 **6 分 25 秒**。
- [ ] 第 10 页：**90 秒**（0–15 指中间蓝色角色；15–35 切 `contact.mp4` 全屏播 20 秒并讲 0.07 / 14.09 / 1.44 mm；35–65 回 PPT 讲六组均值与固定窗口；65–90 讲 84.6% 与 5.8% 的窗口差异）。
- [ ] 第 11–12 页：结束时约 **8 分 55 秒–9 分 10 秒**，留 50 秒缓冲。
- [ ] 复述关键口径：
  - m2 是连续支撑帧对水平踝位移之和 ÷ 身高，再对有定义片段等权平均（Xbot E1：5/4/4 片段）。
  - 标准 Xbot 五段平均为 0.210 H，单独步行为 0.786 H。固定 22 对步行时，三组 L4 是 0.04、19.35、32.45 mm/对。
  - E8 的 199 和 95 指单帧面数。249 帧中有相交的帧数从 114 降至 81。短腿 Soldier 步行仍有 25/25 帧相交。
  - E9 只验证高度传递。E4 没有独立标签，不能把最宽门限的误差直接归于误锁。
  - 142 条运行 = 94 种去重配置；E1 的 45 种全部包含在 E2 的 75 种里。
  - E5 的 84.6% 只属于踝检测器选出的 80 对；换标准比例 20 mm 窗口的 165 对是 5.8%。

## 现场应急

- [ ] PPT 异常先切到 `CS440_Slides.pdf`，视频也打不开时用 `comparison.jpg`、`findings.png` 口述第 10 页。
- [ ] 时间只剩 1 分钟：直接讲第 10 页，再说明跑步样本不足。
- [ ] 追问交互：PPT 最小化后 `CS440_Lab.html`（默认短腿 Soldier 腿第 6 帧；E7/E8 标签切换），或播 `showcase.mp4`（18 s 膝盖，41 s 窗口，51 s 手臂）。
- [ ] 展示类追问：`portfolio_demo.mp4`（19.8 秒：二次元角色、标准 vs Q 版同步、穿模多帧序列与干净案例）、`collision_highlight.png` 与 `collision_clean_case.png`；网页实时比例面板需按 README §1d 启动本地服务，不能直接双击。
- [ ] 数据与限制口径见 `asset_provenance.md`：不承诺全部资产可自由再分发；VRoid 展示不计入 E1–E9。

## 答辩后（12 月 20 日 23:59 UTC+8 前）

- [ ] 由两位组员核对作者姓名/学号（Wang Ruifan 1230027498 / Luo Weicheng 1230024266）、课程要求、素材来源与 AI 披露。
- [ ] 按课程渠道提交报告 PDF（8 页）与最终材料，保留提交回执/截图。
- [ ] 提交前最后确认：`cs440_final_report.pdf` 为 8 页，表 4 在第 6 页、表 5–7 在第 7 页；`CS440_Defense.pptx` 12 页含备注；仓库工作树干净。
