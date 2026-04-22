# 架构总览

## 定位

`autoIter` 不是业务框架，而是一层嵌入式自治控制面。它负责管理任务、调度、隔离执行、独立评审、证据沉淀和自动收口。

目标是让一个普通软件仓库具备以下能力：

- 任务有明确真源，而不是散落在聊天记录和临时备注里
- 任务执行与主工作区隔离
- 评审与执行器分离，避免“自己写、自己验”
- 状态推进有证据，而不是靠口头判断

## 核心分层

### 1. 配置层

位于 `.autoiter/config/`。

- `system.yml`
  系统默认行为，例如默认分支、是否自动 `finalize`、是否强制 `worktree`
- `context.yml`
  当前业务仓库的项目说明、架构说明、规则说明等输入文件路径
- `reviews.yml`
  各任务类型默认需要哪些 review
- `executors.yml`
  执行器类型、描述和命令模板

### 2. 任务层

位于 `.autoiter/tasks/<task-id>/`。

每个任务是一个独立目录，至少包含：

- `task.yml`
- `plan.md`
- `delivery.md`
- `verify.json`
- `reviews/*.json`

### 3. 运行层

位于 `.autoiter/runtime/`。

- `queue.yml`
  当前待执行任务队列
- `tick.json`
  最近一次调度循环的结构化输出

### 4. 证据层

位于 `.autoiter/artifacts/<task-id>/`。

用于沉淀执行器输出、构建结果、输入包和日志。

### 5. 隔离执行层

位于 `.autoiter/worktrees/<task-id>/`。

每个任务默认进入独立 `worktree`。业务代码的真实改动应该在这个目录内完成，而不是直接写主工作区。

## 默认角色

- `scheduler / gatekeeper`
  读取队列、选择任务、推动状态、汇总证据、决定是否放行
- `builder`
  在隔离工作区中生成实现与任务级证据
- `reviewers`
  对范围、技术、产品或资产目标做独立判断

## 默认原则

- 强制 `worktree` 隔离
- 默认自动 `finalize`
- 通用软件仓库优先
- 执行器无关，参考实现优先
- 文档和文件真源优先于临时上下文
