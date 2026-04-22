# autoIter

[![CI](https://img.shields.io/github/actions/workflow/status/17627948626-create/autoIter/ci.yml?branch=main&label=CI)](https://github.com/17627948626-create/autoIter/actions/workflows/ci.yml)
[![Pages](https://img.shields.io/github/actions/workflow/status/17627948626-create/autoIter/pages.yml?branch=main&label=Pages)](https://github.com/17627948626-create/autoIter/actions/workflows/pages.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)

`autoIter` 是一套面向通用软件仓库的自主开发系统骨架。它不试图规定你的业务架构，而是把任务真源、调度、隔离执行、独立评审、证据沉淀和自动收口整理成一套可以直接接入仓库的工程控制层。

- 仓库地址：[17627948626-create/autoIter](https://github.com/17627948626-create/autoIter)
- 可视化说明页：[GitHub Pages](https://17627948626-create.github.io/autoIter/)
- 文档入口：[docs/README.md](./docs/README.md)

## 为什么存在

很多“AI 辅助开发”仓库只解决了某个模型怎么调用，却没有解决以下问题：

- 任务如何进入队列、如何排序、如何定义状态
- 产出如何在独立上下文里执行，避免直接污染主工作区
- 评审如何独立于执行器存在，而不是“自己写、自己验收”
- 什么证据足以放行，什么情况必须回到修复或阻塞
- 已有业务仓库如何以最低侵入成本接入自治能力

`autoIter` 的回答不是做一个重前端控制台，而是先把仓库内的真源、目录约定和自动化闭环做扎实。

## 核心能力

- 模板优先：提供可复用的 `.autoiter/` 骨架与默认配置
- 强制隔离：每个任务默认在独立 `worktree` 中执行
- 证据驱动：任务状态与放行决策都落成文件，不依赖隐式对话上下文
- 自动收口：所需评审全部通过后，调度器默认自动 `finalize`
- 执行器无关：内核不绑死具体 AI 工具，只内置 `Codex` 参考执行器与 `mock-local` 测试执行器
- 兼容两类接入：既能作为新仓库模板起步，也能注入到已有仓库

## 系统架构

完整说明见 [架构总览](./docs/architecture-overview.md)。核心分层如下：

1. `.autoiter/config/`
   任务类型、默认状态流、评审矩阵、业务上下文和执行器配置真源。
2. `.autoiter/tasks/`
   每个任务的 `task.yml`、计划、交付说明、验证结果和评审结果。
3. `.autoiter/artifacts/`
   构建执行、证据包、日志等任务级运行产物。
4. `.autoiter/runtime/`
   调度器运行态，例如 `queue.yml` 和最近一次 `tick.json`。
5. `.autoiter/worktrees/`
   独立执行工作区。默认不进入版本控制。

推荐的主流程是：

`new-task -> tick -> isolated execution -> independent reviews -> ready_to_finalize -> tick -> done`

详细状态说明见 [任务生命周期](./docs/task-lifecycle.md)。

## 快速开始

### 方式一：以模板方式启动新仓库

1. 克隆 `autoIter` 仓库并保留 `template/` 作为接入蓝图。
2. 将 `template/` 中的骨架复制到你的业务仓库，或直接使用仓库内的 bootstrap 脚本。
3. 安装命令行工具：

```bash
python3 -m pip install git+https://github.com/17627948626-create/autoIter.git
```

4. 在业务仓库中注入基础骨架：

```bash
python3 -m autoiter.cli bootstrap-existing-repo --target /path/to/your-repo
```

5. 创建任务并推进一次闭环：

```bash
cd /path/to/your-repo
python3 -m autoiter.cli new-task --title "Add login flow" --type code --priority P1 --executor mock-local
python3 -m autoiter.cli tick
python3 -m autoiter.cli mark-review-complete --task-id TASK-0001 --review scope --decision pass
python3 -m autoiter.cli mark-review-complete --task-id TASK-0001 --review technical --decision pass
python3 -m autoiter.cli mark-review-complete --task-id TASK-0001 --review product --decision pass
python3 -m autoiter.cli tick
```

### 方式二：接入已有仓库

详细说明见 [模板接入指南](./docs/template-adoption.md)。最小要求只有两个：

- 目标目录必须已经是一个 Git 仓库
- 目标仓库允许在 `.autoiter/worktrees/` 下创建任务级 `worktree`

注入完成后，根目录会新增：

- `.autoiter/`
- `scripts/autoiter`

其中 `scripts/autoiter` 是一个轻量包装器，内部调用 `python -m autoiter.cli`。

## 默认接口与目录

### 命令入口

- `scripts/autoiter`
- `python -m autoiter.cli`
- `autoiter`（安装 Python package 后可直接使用）

### 默认配置

- `.autoiter/config/system.yml`
- `.autoiter/config/context.yml`
- `.autoiter/config/reviews.yml`
- `.autoiter/config/executors.yml`

### 任务真源

- `.autoiter/tasks/<task-id>/task.yml`
- `.autoiter/tasks/<task-id>/plan.md`
- `.autoiter/tasks/<task-id>/delivery.md`
- `.autoiter/tasks/<task-id>/verify.json`
- `.autoiter/tasks/<task-id>/reviews/*.json`

### 运行与证据

- `.autoiter/runtime/queue.yml`
- `.autoiter/runtime/tick.json`
- `.autoiter/artifacts/<task-id>/...`
- `.autoiter/worktrees/<task-id>/...`

## 执行器策略

`autoIter` 的内核只关心“任务如何排队和放行”，不关心“必须由哪个模型完成任务”。因此 `v1` 保持执行器抽象，并内置两个参考项：

- `mock-local`
  用于测试、演练和 CI，能够在不调用外部模型的情况下把任务推进到评审阶段。
- `codex`
  作为参考执行器保留命令渲染能力，展示如何把任务上下文、worktree 路径和输入包交给一个外部 Agent CLI。

详细说明见 [执行器适配说明](./docs/executor-adapters.md)。

## 可视化说明页

`autoIter` 自带一个纯静态、零外部依赖的 GitHub Pages 文档页，用来讲清楚角色、状态机、模板结构和任务闭环：

- 在线地址：[https://17627948626-create.github.io/autoIter/](https://17627948626-create.github.io/autoIter/)
- 源文件：[site/index.html](./site/index.html)

如果你需要在团队内部演示为什么这套系统强调“独立评审”和“证据放行”，优先发这个页面，而不是让对方直接翻源码。

## FAQ

### 它是不是一个业务框架？

不是。它不定义你的前端、后端或数据层结构，只定义自治控制面。

### 它是不是一个 Web 控制台？

不是。`v1` 主形态是仓库内真源 + CLI + 文档站，而不是运行时操作后台。

### 默认为什么强制 `worktree`？

因为自治执行如果直接修改主工作区，边界会迅速模糊，回滚和审计都会变难。

### 为什么默认自动 `finalize`？

因为 `autoIter` 的设计前提是：放行由证据与独立评审控制，而不是靠手工点击“确认”。只要前置规则够清楚，收口就应该自动化。

## 路线图

- 增加更完整的执行器适配示例
- 提供更丰富的 review profile 组合
- 支持更细粒度的任务路由与重试策略
- 增加对已有仓库的冲突检测与接入预检
- 提供更完整的 CI / remote runner 扩展接口

## 贡献

欢迎基于 issue 或 pull request 提出改进。提交前请至少完成：

```bash
python3 -m pytest -q
python3 scripts/check-no-legacy-terms.py
```

## License

本项目基于 [MIT](./LICENSE) 许可证发布。
