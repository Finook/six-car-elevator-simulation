# 六轿厢电梯仿真项目进度

更新于 2026 年 12 月 6 日。阶段 1 需求、系统模型与控制器信息边界已验收，发布标签为 `stage-1-complete`。[阶段 1 验收记录](stage-1-requirements.md)

## 当前断点

- [开题报告原文](../proposal/proposal.md) 已与 Word 核对。六幅编号图及封面图保存在同目录的 `assets/`。
- [主要风险审查](../proposal/review.md) 记录了开题时的六项风险。2026 年 12 月 6 日，负责人确认了三项服务规则，见[决策日志](DECISIONS.md)。
- 阶段 0 基线为 `stage-0-complete`，首条提交说明为 `Initialize project repository and proposal baseline`。使用 `git rev-parse 'stage-0-complete^{commit}'` 查看确切提交。
- [系统模型](../requirements/system-model.md)和[控制器规格](../requirements/controller-contract.md)已纳入 D1 空车预测载重归零、D2 等满 120 s 触发恢复、D3 开始上客时锁定名单。负责人已逐项确认 A，交接时以正式规则为准。
- [英文方法章节](../report/03-methodology.md)记录了参考系统、信息边界、三项决定及配对实验设计。规则提交为 `44d58f9`，英文方法章节提交为 `ac6f586`。本阶段最后提交为 `Accept stage one requirements and model specification`，可用 `git rev-parse 'stage-1-complete^{commit}'` 获取完整提交号。
- **当前断点：等待项目负责人确认进入阶段 2。** 收到确认后先检查 `git status -sb`，在干净的 `main` 上同步后新建 `stage-2-event-engine`。先读系统模型 R2–R4，以单车一次行程核对运动、门时和乘客守恒，再展开并发与预约规则。待定的可配置楼层分区、需求标定、超时配对和敏感性实验，按决策日志所列阶段处理。

## 阶段状态

| 阶段 | 状态 | 完成日期及标签 |
| --- | --- | --- |
| 0 仓库、资料与交接框架 | 已完成 | 2026-12-06 · `stage-0-complete` |
| 1 需求与模型规格 | 已完成 | 2026-12-06 · `stage-1-complete` |
| 2 事件引擎与物理服务 | 未开始 | — |
| 3 调度控制器与恢复 | 未开始 | — |
| 4 界面、回放、导出与验证 | 未开始 | — |
| 5 需求标定与基准冻结 | 未开始 | — |
| 6 正式实验、敏感性实验与分析 | 未开始 | — |
| 7 报告、可复现包与演示 | 未开始 | — |
