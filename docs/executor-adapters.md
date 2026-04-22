# 执行器适配说明

## 原则

`autoIter` 的内核不负责决定“必须由哪个 AI 或自动化工具执行任务”。内核只要求执行器能接收这些输入：

- 任务标识
- 任务类型
- 隔离工作区路径
- 业务上下文路径
- 任务级输入包

并交付这些输出：

- 构建或执行结果
- 结构化验证信息
- 可供评审读取的任务级证据

## 内置参考执行器

### mock-local

用途：

- 在本地或 CI 中演练完整闭环
- 不依赖外部模型即可推进任务到评审阶段
- 验证模板接入和状态流是否正确

### codex

用途：

- 提供一套“如何渲染外部 Agent 命令”的参考实现
- 保留 worktree、任务输入包、命令模板三者之间的接口关系

默认命令模板位于 `.autoiter/config/executors.yml`：

```yaml
codex:
  kind: codex
  command: codex exec --cwd {worktree} --json --input-file {packet}
```

## 适配新执行器时要守住什么

- 不要把执行器名字写死进调度器语义
- 不要让执行器直接决定最终放行
- 不要跳过 `verify.json`、`delivery.md` 和 review 文件
- 不要绕过 `worktree`
