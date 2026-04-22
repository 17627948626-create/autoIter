# 模板接入指南

## 目标

把 `autoIter` 注入到一个已有 Git 仓库，且不要求你重构业务代码目录。

## 注入结果

执行：

```bash
python3 -m autoiter.cli bootstrap-existing-repo --target /path/to/repo
```

后，目标仓库会新增：

- `.autoiter/config/`
- `.autoiter/tasks/`
- `.autoiter/artifacts/`
- `.autoiter/runtime/`
- `.autoiter/worktrees/`
- `scripts/autoiter`

同时，`bootstrap` 会尝试把以下忽略规则补进目标仓库 `.gitignore`：

```gitignore
.autoiter/worktrees/
.autoiter/runtime/tick.json
```

## 建议接入顺序

1. 先执行 `bootstrap-existing-repo`
2. 检查 `.autoiter/config/context.yml`，把项目说明、架构说明和规则说明路径改成目标仓库自己的真源文档
3. 检查 `.autoiter/config/executors.yml`，确认默认执行器是 `mock-local` 还是你的实际执行器
4. 提交这批脚手架文件
5. 再开始用 `new-task` 和 `tick`

## 为什么不把全部内容都暴露在根目录

因为 `autoIter` 的目标是“低侵入控制层”，而不是接管业务仓库命名空间。核心真源和运行态放进 `.autoiter/`，业务仓库根部只保留少量显式入口，更容易长期维护。
