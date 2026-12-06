# 六轿厢电梯仿真项目进度

更新于 2026 年 12 月 6 日。阶段 3 调度控制器已验收，发布标签为 `stage-3-complete` 和 `controllers-complete`。[阶段 3 验收记录](stage-3-controllers.md)

## 当前断点

- **等待负责人确认进入阶段 4。** N、F、T 共用预测器、预约校验和恢复。80 项通过，阶段末验收提交可用 `git rev-parse 'stage-3-complete^{commit}'` 定位。上一笔策略测试提交为 `9ab0556`。手算、午间切换和成对输入证据见[验证章节](../report/05-testing-and-evaluation.md)。
- 确认后先在干净的 `main` 同步，建立阶段 4 分支。阅读[开题报告 §3.3.7–8](../proposal/proposal.md#section-245118858)和[系统模型 R7–R8](../requirements/system-model.md)，从 `src/elevator/engine.py` 的 `step()`、`snapshot()`、`events`、`timestamps()` 接入回放、截止状态和导出。先用 [README 单人行程](../../README.md#running-a-short-journey)复核不同回放速度下的事件与服务指标。
- 非参考楼层分区仍在[决策日志](DECISIONS.md)待定清单中。阶段 5 标定、冻结及阶段 6 正式配对实验尚待开展。

## 阶段状态

| 阶段 | 状态 | 完成日期及标签 |
| --- | --- | --- |
| 0 仓库、资料与交接框架 | 已完成 | 2026-12-06 · `stage-0-complete` |
| 1 需求与模型规格 | 已完成 | 2026-12-06 · `stage-1-complete` |
| 2 事件引擎与物理服务 | 已完成 | 2026-12-06 · `stage-2-complete` · `physical-model-verified` |
| 3 调度控制器与恢复 | 已完成 | 2026-12-06 · `stage-3-complete` · `controllers-complete` |
| 4 界面、回放、导出与验证 | 未开始 | — |
| 5 需求标定与基准冻结 | 未开始 | — |
| 6 正式实验、敏感性实验与分析 | 未开始 | — |
| 7 报告、可复现包与演示 | 未开始 | — |
