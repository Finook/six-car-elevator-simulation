# 阶段 0 · 仓库与开题材料

阶段 0 为后续开发建立可追溯的起点。开题报告第 3.4 节说明版本管理方法，第 4.2 节给出后续十二周安排。[开题报告](../proposal/proposal.md)

## 交付与验收

- Word 原件置于 `docs/proposal/`。原件与工作目录中保留的源文件 SHA-256 均为 `a7065fae1318b191aa7dae10db00ca5acbe8db412bb473f9aa2517da1c40afb5`。
- Markdown 版保留四章、八张编号表、六幅编号图、两条公式及九条参考文献。另存的封面图和六幅正文图与 Word 内嵌图片逐字节一致。
- [风险审查](../proposal/review.md) 按影响列出六项待讨论问题。[进度](PROGRESS.md) 与[决策日志](DECISIONS.md) 区分已完成工作和待确认方案。
- 根目录包含环境说明、依赖版本、忽略规则与交接入口。初始目录按仿真代码、测试、配置、冻结输入和论文材料划分。

## 复核方法

在项目根目录运行以下 PowerShell 命令，可复核原件、忽略规则和已发布的基线。阶段 0 的验收对象是材料、目录和版本记录。仿真代码及其 pytest 用例属于后续阶段。

```powershell
Get-FileHash -Algorithm SHA256 -Path docs/proposal/*.docx
git check-ignore outputs/example.json .venv/example tests/__pycache__/example.pyc
git show --no-patch stage-0-complete
git ls-remote origin refs/heads/main refs/heads/stage-0-setup 'refs/tags/stage-0-complete^{}'
```

首次提交同时作为阶段 0 和 `main` 的起点。环境版本按第 3.3.1 节记录，本机 Python 3.13.7 与三项已安装 Python 包版本已核对。下一阶段待确认后从需求目录、模型边界和可见信息开始，优先讨论清空轿厢时的载重预测及等待 120 秒的触发规则。
