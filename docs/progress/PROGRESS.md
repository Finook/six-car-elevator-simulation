# 六轿厢电梯仿真项目进度

更新于 2026 年 12 月 6 日。项目负责人已确认进入阶段 1。当前工作位于 `stage-1-requirements`。[阶段 1 记录](stage-1-requirements.md)

## 当前断点

- [开题报告原文](../proposal/proposal.md) 已与 Word 核对。六幅编号图及封面图保存在同目录的 `assets/`。
- [主要风险审查](../proposal/review.md) 记录了开题时的六项风险。2026 年 12 月 6 日，负责人确认了三项服务规则，见[决策日志](DECISIONS.md)。
- 阶段 0 基线为 `stage-0-complete`，首条提交说明为 `Initialize project repository and proposal baseline`。使用 `git rev-parse 'stage-0-complete^{commit}'` 查看确切提交。
- [系统模型](../requirements/system-model.md)和[控制器规格](../requirements/controller-contract.md)已纳入 D1 空车预测载重归零、D2 等满 120 s 触发恢复、D3 开始上客时锁定名单。负责人已逐项确认 A，交接时以正式规则为准。
- 当前断点是复核八组需求与边界样例，再根据[阶段记录](stage-1-requirements.md)验收发布。[英文方法章节](../report/03-methodology.md)已整理参考系统、控制器观察范围、三项已确认规则和拟验证的数值样例。规格决定见 `44d58f9`。本次章节提交为 `Document the stage one methodology`，最近发布标签为 `stage-0-complete`。

## 阶段状态

| 阶段 | 状态 | 完成日期及标签 |
| --- | --- | --- |
| 0 仓库、资料与交接框架 | 已完成 | 2026-12-06 · `stage-0-complete` |
| 1 需求与模型规格 | 进行中，三项决定已写入规格，待验收 | — |
| 2 事件引擎与物理服务 | 未开始 | — |
| 3 调度控制器与恢复 | 未开始 | — |
| 4 界面、回放、导出与验证 | 未开始 | — |
| 5 需求标定与基准冻结 | 未开始 | — |
| 6 正式实验、敏感性实验与分析 | 未开始 | — |
| 7 报告、可复现包与演示 | 未开始 | — |
