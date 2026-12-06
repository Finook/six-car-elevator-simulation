# 六轿厢电梯仿真项目进度

更新于 2026 年 12 月 6 日。阶段 2 事件引擎与物理服务已验收，阶段标签为 `stage-2-complete`，物理模型里程碑为 `physical-model-verified`。[阶段 2 验收记录](stage-2-event-engine.md)

## 当前断点

- **等待负责人确认进入阶段 3。** 阶段 2 已完成单车核算、六车并发、按区段预约、实载反馈、拒载与独占恢复。30 项测试通过。最近的代码提交为 `7391cdb`，阶段末提交为 `Accept stage two physical model and record verification evidence`。用 `git rev-parse 'stage-2-complete^{commit}'` 定位发布提交。
- [阶段 1 规格](../requirements/system-model.md)和[控制器合同](../requirements/controller-contract.md)仍是行为依据。D1–D3 均执行已确认的 A 方案。刚清空的车如何衔接锁定名单和独占恢复，见[决策日志](DECISIONS.md)。
- [英文实现章节](../report/04-implementation.md)说明时钟、路线和转移。[英文验证章节](../report/05-testing-and-evaluation.md)记录手算、成对重量案例和逐时刻守恒结果。
- 收到确认后，先检查 `git status -sb`，在干净的 `main` 上同步，建阶段 3 分支。先读 `src/elevator/routes.py`、`model.py` 及控制器合同，用一个有旧预约的可见快照手算插入前后的接送时刻与式 (3-2)，再接入三种策略、待机及午间切换。公共恢复已由引擎执行。楼层集合改变或车数超过上层数时如何划分 T 分区，列在决策日志中，按扩展需求与负责人确定。

## 阶段状态

| 阶段 | 状态 | 完成日期及标签 |
| --- | --- | --- |
| 0 仓库、资料与交接框架 | 已完成 | 2026-12-06 · `stage-0-complete` |
| 1 需求与模型规格 | 已完成 | 2026-12-06 · `stage-1-complete` |
| 2 事件引擎与物理服务 | 已完成 | 2026-12-06 · `stage-2-complete` · `physical-model-verified` |
| 3 调度控制器与恢复 | 未开始 | — |
| 4 界面、回放、导出与验证 | 未开始 | — |
| 5 需求标定与基准冻结 | 未开始 | — |
| 6 正式实验、敏感性实验与分析 | 未开始 | — |
| 7 报告、可复现包与演示 | 未开始 | — |
