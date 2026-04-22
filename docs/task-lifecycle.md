# 任务生命周期

## 默认状态流

`autoIter` 的默认状态流是：

`queued -> claimed -> running -> reviewing -> review_conflict|fixing|ready_to_finalize -> done|blocked|archived`

此外保留一个调度空闲态：`audit`。

## 关键节点

### queued

任务已经创建并写入 `queue.yml`，但还没有被调度器选中。

### running

调度器已经为任务准备执行上下文。对 `mock-local` 来说，它会立即推进到 `reviewing`；对参考执行器来说，这一阶段用于渲染命令、输入包和路由信息。

### reviewing

执行器已经交付基础证据，独立评审开始读取：

- `verify.json`
- `delivery.md`
- `artifacts/<task-id>/...`
- `reviews/*.json`

### fixing

至少一个必需评审没有通过，任务需要重新执行或补证据。

### ready_to_finalize

所有必需评审均通过，任务达到自动收口条件。

### done

调度器已经完成最终放行，任务从队列中移除。

## 默认 review 矩阵

- `code/spec/docs`
  `scope + technical + product`
- `asset`
  `scope + technical + product + asset`
- `governance/maintenance`
  `scope + technical`

`ux` 不作为通用软件仓库默认必选项。

## 为什么要拆成文件

这样做的好处是：

- 可以被脚本、CI、外部执行器和人工同时读取
- 可以复盘状态推进的依据
- 可以在没有重控制台的情况下完成审计
