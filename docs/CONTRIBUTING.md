# 贡献指南

> 欢迎为灵播 MVP 做出贡献！本文档说明贡献流程与规范。

---

## 📜 行为准则

- **尊重**：友善、包容、专业
- **建设性**：提 Issue 时给出可复现步骤
- **包容失败**：错误是学习的机会

---

## 🐛 报告 Bug

提交 Issue 前请确认：
- [ ] 搜索过现有 Issue
- [ ] 使用最新代码复现
- [ ] 准备好复现步骤 + 截图

**Bug 报告模板**：
```markdown
## 描述
简要描述 Bug

## 复现步骤
1. 打开 xxx
2. 点击 xxx
3. 看到 xxx

## 期望
应该看到 xxx

## 实际
实际看到 xxx

## 环境
- 操作系统: macOS 14.5
- 浏览器: Chrome 125
- 后端版本: commit abc123
- 前端版本: commit def456

## 截图
（如果适用）

## 错误日志
```
traceback...
```
```

---

## ✨ 提 Feature Request

**模板**：
```markdown
## 背景
为什么需要这个功能？解决什么问题？

## 提案
具体怎么实现？

## 替代方案
考虑过哪些其他方案？

## 优先级
P0 / P1 / P2 / P3
```

---

## 🔧 提 Pull Request

### 1. 准备工作
- Fork 仓库
- 创建分支：`feat/your-feature` 或 `fix/your-bug`
- 阅读 [ONBOARDING.md](./ONBOARDING.md)

### 2. 开发
- 遵循 [代码规范](./ONBOARDING.md#代码规范)
- 写测试
- 更新文档

### 3. 提交
```bash
git commit -m "feat(scope): description"
# 遵循 Conventional Commits
```

### 4. PR 描述模板
```markdown
## 关联 Issue
Closes #123

## 改动类型
- [ ] Bug fix
- [ ] New feature
- [ ] Breaking change
- [ ] Documentation

## 改动说明
简要描述

## 测试
- [ ] 单元测试已加
- [ ] 本地跑通
- [ ] E2E 测试（如适用）

## 截图
（如适用）

## Checklist
- [ ] 代码通过 CI
- [ ] Self-review
- [ ] 文档已更新
```

### 5. Review 流程
- 至少 1 人 approve
- CI 必须通过
- 解决所有 conversation
- Squash 合并

---

## 🌟 贡献者

贡献将被记录在 [CONTRIBUTORS.md](./CONTRIBUTORS.md) 中（项目首次发布时生成）。

---

**最后更新**：2026-06-04
