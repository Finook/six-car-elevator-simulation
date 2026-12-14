# 阶段 4 · 界面、回放、导出与验证

本文记录 2026 年 12 月 7 日的原始验收，标签 `stage-4-complete` 保留在 `48a077e`。12 月 14 日复核发现小数时间和长文件名问题，后续修复及 138 项测试结果见[阶段 4 发布后复验](stage-4-boundary-fixes.md)。

负责人于 2026 年 12 月 6 日确认进入本阶段。以 `daf2334` 为基线，在 `stage-4-replay-export` 分支落实[开题报告 §3.3.3、§3.3.7–8](../proposal/proposal.md#section-245118854)及[系统模型 R7–R8](../requirements/system-model.md)。

## 编码前核算

在六车、早高峰参考场景登记一名 1→5 层乘客。0 s 开门，2 s 全开，3 s 登梯。4 s 开始关门，6 s 离站，四层共 16 m，行驶 8 s。14 s 到站，16 s 全开，17 s 下客。N、F 的 1 号车在 20 s 关门，日历清空。T 派 2 号车，20 s 离开 5 层，28 s 抵达 1 层并清空日历。三种策略的等候均为 3 s，全程均为 17 s。

用 README 的示例实跑，三组时间戳、车号及尾段均与手算一致。Python 3.13.7、Tcl/Tk 8.6.15，基线 `.\.venv\Scripts\python.exe -m pytest -q` 得到 80 项通过。重点验证截止恰在事件上、截止落在运动中、服务结束后仍有待机或午间事件，以及 Tk 定时器对回放结果的影响。

## 场景和计量验证

`scenario.py` 从同一份 CSV 字节校验输入并生成摘要，检查楼层、时窗、容量与字段。两个手工示例放在 `data/examples/`，正式冻结输入目录留给阶段 5。`run.py` 在最后一人完成或绝对截止时保存快照与服务指标，再记录截止内可观察到的待机到达及日历清空。回放所需的位置沿用引擎的加减速函数。双人示例在 10 s 有 1 人候梯、1 人在车，两辆运动轿厢分别已行驶 8 m、32 m。全套 104 项通过。

## 批处理与文件核对

`python -m src.elevator.batch configs/short-journey.json configs/cutoff.json --output outputs/stage-4/batch-check --resume` 导出了 3 份全员完成、3 份截止记录。每个目录含规范化配置、原字节乘客输入、摘要、车辆与乘客表、服务终点快照、完整事件流和文件校验清单。校验复跑逐一比对版本、源码、配置、输入、策略、终止状态与文件摘要；损坏的输出保留，新运行另存。106 项通过。

## 桌面回放与导出

从 `python -m src.elevator.gui --policy T --output outputs/stage-4/window-check` 打开 Windows 窗口，点击“执行”。3.48 s 画面上 2 号车为 1 人、75 kg；在 6.21 s 暂停，窗口显示该车门闭上行。在暂停位置点击“导出本次运行”，再从 1 倍改至 16 倍并继续，最后停在 28 s，六车均在 1 层。复读导出的 23 条事件与乘客表，得到 0/3/17 s，摘要中服务距离 16 m、含返回的距离 32 m。独立 Tk 测试操作真实控件和 spawn 工作进程，核对暂停、重播、单步、批量运行、错误后重新选择场景和截止导出。全套 115 项通过。

## 边界验收

六车示例使用早高峰 T，每个分区一名乘客，6 s 六车同时发车，7 s 均在 1.125 层，每车 1 人、75 kg。在另一例中，1 号乘客 0 s 从 1 层去 5 层，2 号乘客 100 s 从 5 层去 1 层；三个实测时刻分别是最后空车抵达待机层 28 s、全员下客 125 s、日历清空 128 s。慢开门样例产生 120 和 121 s 两个等候，严格超过 120 s 的比例为 0.5，P95 为 120.95 s。

在 150 kg 的单车样例中将截止设于 4.5 s，最后进入的乘客正退出，回放显示 170 kg；快照保留 80 kg 已登梯者合计及 170 kg 秤读数。默认参数的双人样例在 Windows 实机显示 19 层 1 人候梯、1 号车载 1 人经过 3 层、2 号空车经过 9 层。[原始窗口画面](../report/figures/stage-4-cutoff.jpg)。文件复读得 `cutoff`、总 40 m、空驶 32 m。全套 119 项通过。

## 验收与复现

阶段 4 于 2026 年 12 月 7 日发布。验收复跑时，第二个桌面用例新建 Tcl 解释器曾报找不到 `init.tcl`，同机检查该文件存在。测试改为在一个 Tk 解释器中为每个用例创建独立窗口，随后连续三轮全套各 119 项通过。程序正常入口原本即使用单个解释器。

在仓库根目录使用 PowerShell。第一条运行全部测试，第二条从窗口观察六车同时发车，第三条运行三种策略的成功/截止对照，重复第三条可核验续跑。

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m src.elevator.gui --scenario configs/six-car-morning.json --policy T
.\.venv\Scripts\python.exe -m src.elevator.batch configs/short-journey.json configs/cutoff.json --output outputs/stage-4/release --resume
```

核对运行目录中的 `summary.csv`、`passengers.csv`、`cars.csv`、`service-state.json` 和 `events.jsonl`。计时单列在 `decision_ns`。同一输入与版本的 Tk 和批处理运行，事件、乘客表、车辆表和终点快照逐字节相同；剔除墙钟耗时后摘要逐字段相同。用 `scenario.json` 可在界面重新打开同一配置和输入。

实现位于 `src/elevator/` 的 `scenario.py`、`run.py`、`export.py`、`batch.py`、`worker.py`、`replay.py` 和 `gui.py`。测试见 `tests/test_scenario_run.py`、`test_export.py`、`test_replay.py` 和 `test_gui.py`。发布分支为 `stage-4-replay-export`，阶段标签为 `stage-4-complete`。[英文实施章节](../report/04-implementation.md#45-desktop-replay-and-the-service-endpoint) · [英文验证章节](../report/05-testing-and-evaluation.md#56-replay-equivalence-and-cutoff-verification)

本阶段使用手工样例验证机制。正式的到达率、冻结乘客文件及策略表现须等阶段 5 标定和后续实验取得。非参考楼层 T 分区、标定通过口径和超时区组的分析仍见[决策日志](DECISIONS.md)。阶段 5 等待负责人确认。
