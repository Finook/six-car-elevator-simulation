# 六轿厢电梯仿真项目进度

更新于 2026 年 12 月 6 日。项目负责人已确认进入阶段 1。当前工作位于 `stage-1-requirements`。[阶段 1 记录](stage-1-requirements.md)

## 当前断点

- [开题报告原文](../proposal/proposal.md) 已与 Word 核对。六幅编号图及封面图保存在同目录的 `assets/`。
- [主要风险审查](../proposal/review.md) 按严重程度列出六项问题，并给出最小检验或待确认方案。当前没有已批准的模型变更。
- 阶段 0 基线为 `stage-0-complete`，首条提交说明为 `Initialize project repository and proposal baseline`。使用 `git rev-parse 'stage-0-complete^{commit}'` 查看确切提交。
- 已整理[需求与系统模型](../requirements/system-model.md)。当前断点是补齐调度器快照的字段、禁止访问的数据、两个调用的返回值和待确认方案。阶段分支首个工作提交为 `Specify requirements and shared elevator model`，最近发布标签为 `stage-0-complete`。
- 进入模型规格工作时，先核对审查第 1、4 项的预约和恢复规则。实验设计冻结前确认第 2、3、5 项，并记录最终选择及其依据。

## 阶段状态

| 阶段 | 状态 | 完成日期及标签 |
| --- | --- | --- |
| 0 仓库、资料与交接框架 | 已完成 | 2026-12-06 · `stage-0-complete` |
| 1 需求与模型规格 | 进行中 | — |
| 2 事件引擎与物理服务 | 未开始 | — |
| 3 调度控制器与恢复 | 未开始 | — |
| 4 界面、回放、导出与验证 | 未开始 | — |
| 5 需求标定与基准冻结 | 未开始 | — |
| 6 正式实验、敏感性实验与分析 | 未开始 | — |
| 7 报告、可复现包与演示 | 未开始 | — |
