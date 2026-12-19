# 复核记录及复现

2026-12-16 · [PR #9 固定提交](https://github.com/Wilson960213/cs440-motion-retargeting/tree/ef4a1816bc8fec341b0001dc8c72173aad54f7fa) · 复核附件

本目录是对 ef4a181 的补充复核。先读 CS440_Review.html 或同名 Markdown。交互页 CS440_Window_Check.html 可独立离线打开。所有复测程序及数据位于 evidence 子目录。未随包分发角色、动画、视频、原始帧、项目源码或课程材料。

## 已完成

- [x] 对照两个固定版本、GitHub 草稿与实际 CI，核查报告、PPT 正文及备注、课程摘要和提案原文。
- [x] 用隔离 Python 3.13、bpy 5.1.2 重跑 E1–E4，排除时间，逐字段对照。另取 L0/L4 的 30 条 E1 记录和全部 12 条 E4，重建踝轨迹和计分窗口。
- [x] 在真实演示使用的 30 fps 下，分别走新旧缩放函数，对齐两套角色骨骼和所有帧的足部最低点。未重渲染影片。
- [x] 按固定 E5/E7 姿态重放评分，在 10、20、30 mm 标准角色窗口上分解帧对。核对六组等权均值。
- [x] 先测短腿行走 49 帧，再测 E8 全部 249 帧。核对原有转角后，在两个选区阈值上检查三角面交集。本检测不使用胶囊打分，但被测姿态来自胶囊优化。
- [x] 运行合成、E5–E8、BVH、网页时间线、答辩材料核验。项目代码和已发布材料保持不变。

## 复现方式

已有可用仓库时，请确认是上述提交并从其根目录运行，先激活已安装 bpy 的 Python 环境。示例将压缩包解压到系统临时目录下的 CS440-Review 子目录，实际位置不同请修改 $ev。若使用其他机器，先看仓库 xx.md 的阶段 0 或 scripts/defense/windows-py313.lock。资源解压到与仓库不同的目录。脚本会重写附件目录下的同名结果表，建议使用解压副本保留原始包。不要加 -O。无需启动 Blender 窗口、MCP 或渲染服务。

~~~powershell
$py = (Get-Command python).Source
$ev = Join-Path $env:TEMP 'CS440-Review\evidence'
$env:PYTHONUTF8 = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
git rev-parse HEAD
& $py "$ev\summary.py"
& $py "$ev\audit_baseline_replay.py"
& $py "$ev\audit_contact.py"
& $py "$ev\audit_demo.py"
& $py "$ev\check_overlap.py"
& $py "$ev\audit_surface.py" --sample
& $py "$ev\audit_surface.py"
& $py "$ev\summary.py"
~~~

只运行第一条 summary.py 即可用 Python 标准库和已有 CSV 汇总 E5–E8。需要重放动作的脚本会导入仓库和本机 bpy。不具备原项目环境时可直接查阅下表，不能声称完成了独立复跑。

| 文件 | 内容 |
|---|---|
| replay_deltas.csv | 原始实验四表逐字段误差及缺失数。行号从首条数据行算起。 |
| e1_coverage.csv | E1 的 L0、L4 支撑对数量、累计值和每对均值。m2_H 为累计脚踝水平位移除以身高，缺失记 nan。 |
| e4_frozen.csv | 12 种设置各自的支撑对与固定 8 对的对照。默认阈值用于定义固定窗口，存在选择偏差。 |
| demo_check.csv | 新旧模式下两角色各 6 个贴地量，另附全帧最大差。 |
| overlap.csv | 逐对足底位移，单位 mm。frame 为首帧，从 1 起算。both 指目标踝与标准比例区域判定同时选中。 |
| comparison.csv | E6、E7 按六组等权汇总，E8 按 12 组等权。change_pct 为相对变化，负数表示下降。ee_fraction 是身高比例，乘 100 得百分数。 |
| surface_sample.csv、surface_check.csv | 每帧每个权重门槛一行。pairs_before 与 pairs_after 是两组选区相交的三角面对数。用大于零转成帧数。两档分别统计，同一帧不能重复相加。 |

## 后续

- [ ] 统一正式讲稿、备注和报告的 m2 定义、m1 采样和 E1 有效分母。新版出包后在演示机全屏演练。
- [ ] 留存课程审批、组员贡献、许可与原始素材来源记录。确认实际适用的条款再决定公开分发范围。
- [ ] 独立接触标注、未调参片段验证、VRoid 定量迁移和残余相交处理均尚未完成。
