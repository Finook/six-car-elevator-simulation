# 阶段 4 发布后复验

2026 年 12 月 14 日。负责人要求修复四项问题，纳入正式测试，更新论文和交接资料，完成后推送到 GitHub。阶段 5 未启动。原始版本 `stage-4-complete` 保留在 `48a077e`。本次分支为 `stage-4-boundary-fixes`，带说明的发布标签为 `stage-4-boundary-fixes-complete`。

## 复现与修复

依据[原报告 §3.3.3](../proposal/proposal.md#section-245118854)、[§3.3.7–8](../proposal/proposal.md#section-245118858)、[已确认的 D2 和 D3](DECISIONS.md)及系统模型 R2、R5、R7、R8。提交 `23e6021` 先将 9 项时间回归和 1 项工具栏回归纳入仓库，在旧实现上全部失败。提交 `e099bc9` 统一时间处理并增加 9 项补充检查，`f9873d6` 修复工具栏并通过实际运行、导出检查。

| 检查 | 原结果 | 修复后 |
| --- | --- | --- |
| 六车早高峰，两名 75 kg 乘客均从 1 层去 5 层，登记从 0、2 s 整体平移到 0.28、2.28 s | 第二人赶上锁定名单，三种策略均在 4.28 s 登梯 | 2.28 s 先锁名单再登记，N 和 F 在 5.28 s、T 在 9.28 s 登梯，等待与平移前一致。提前 1 ns 登记仍能赶上本次停站 |
| 0.06 s 登记，1→5 层，截止 17.06 s | 三种策略均误判超时 | 均在截止时完成，平均全程 17 s。提前 1 ns 截止仍未完成 |
| 开门 119 s，8.3 s 登记，128.3 s 登梯 | 超过 120 s 的比例为 1 | 三种策略均为 0，且没有恢复事件。开门延长 1 ns 后该比例为 1，恢复资格在 128.3 s 触发 |
| 窗口宽度 850 和 1110 像素，文件名分别为 59 和 100 字符 | 批量按钮被截断或导出按钮消失 | 执行、批量和导出均完整可见。两次实际执行并导出的场景 ID 都与所选文件相符 |

[时钟](../../src/elevator/clock.py)采用整数纳秒，外部保持秒单位。事件日历、运动和门时、路线预测、暂停及回放、服务和尾段截止、等待时长均按同一刻度处理。[决策记录](DECISIONS.md#阶段-4-发布后的时间边界修复)说明取整和精度限制。桌面工具栏给文件名分配可伸缩的列，选中文件时状态栏显示完整文件名。

## 验证证据

- Windows，Python 3.13.7，pytest 8.2.0，Tcl/Tk 8.6.15，`pip check` 通过。正式测试从 119 项增至 138 项，连续三次全套各 138 项通过，无跳过。时间专项 18 项、Tk 专项 3 项。补充用例包括 1.6/2.4 s 门时、根式行驶时间、运动中暂停预测、回放回退、1800 s 午间切换、到达窗口及舍入为零的时长。
- 独立复跑审查时的 10 项用例均通过。另以十进制算术核算单人 1→5 行程，登记时刻分别为 0.06、0.28、8.3、1797.72、3599.999999999 s，开关门各取相同的 1.6、2 或 2.4 s。理论下客时刻为登记时刻加 11 s 再加三倍门时。分别提前 1 ns、恰好、延后 1 ns 截止，5 × 3 × 3 × 3 种组合的三策略状态、登梯、下客、等待和回放共 135 例一致。
- 本机 `outputs/stage-4` 下 20 份历史导出均通过清单校验。按导出的场景重新执行，与原事件、终止状态及服务指标一致。墙钟耗时和历史版本号不参与相等判定。三个示例各运行 N、F、T，获得 6 份完成、3 份截止，组内输入及配置摘要一致，再执行复用全部 9 份。
- 15 组小型混合输入 × 3 策略，共 45 次，累计 864 人次完成、20 次拒载、160 次独占恢复分配和 15 次午间切换。反序输入事件一致，逐时刻核对乘客、占用、载重、预约和回放，并独立复算平均等待、平均全程、峰值队列、停站及距离。以上额外复核与正式测试分别计数。

## 从仓库根目录复跑

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q tests/test_time_boundaries.py tests/test_gui.py
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m src.elevator.batch configs/short-journey.json configs/cutoff.json configs/six-car-morning.json --policies N F T --output outputs/stage-4-fixes/release --resume
```

重复最后一条命令核对 9 条 `reused`。切换提交后，版本核验会让旧导出保留并生成新目录。正式测试所用场景由测试构造，独立审查脚本和历史导出只存于原机忽略目录 `outputs/`，全套 pytest 不依赖它们。

## 交接

论文已同步[第 3 章](../report/03-methodology.md#34-planned-verification-and-evaluation)、[第 4 章](../report/04-implementation.md#41-event-time-and-car-movement)、[第 5 章](../report/05-testing-and-evaluation.md#57-decimal-time-and-desktop-regression-tests)。原始开题报告、三种策略的定义、实验范围与指标口径保持不变。没有开始需求标定、生成冻结输入或进行正式配对实验。后续以[进度](PROGRESS.md)和[待定事项](DECISIONS.md#可在后续阶段决定)为准。
