# Plan and Execute

最小可用的规划执行流程框架。

## 运行命令

```bash
# 安装依赖
pip install -r requirements.txt

# 运行演示
python -m plan_and_execute

# 运行演示（带自定义任务）
python -m plan_and_execute "Your custom task here"

# 运行测试
pytest tests/ -v
```

## 验收要点

- [ ] `python -m plan_and_execute` 正常执行三阶段流程（规划→执行→汇总）
- [ ] 步骤按依赖关系顺序执行，无依赖的步骤可并行
- [ ] 汇总步骤正确整合所有步骤结果
- [ ] `pytest` 全部测试通过（拓扑顺序、依赖错误检测）
- [ ] 自依赖 → 抛出 `SelfDependencyError`
- [ ] 依赖不存在 → 抛出 `MissingDependencyError`
- [ ] 循环依赖 → 抛出 `CircularDependencyError`
