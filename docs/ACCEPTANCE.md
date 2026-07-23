# 验收状态

已完成：

- monorepo 目录结构
- FastAPI 后端基础
- PostgreSQL SQLAlchemy 模型和 Alembic 初始迁移
- PostgreSQL 数据库 Session
- RBAC 权限校验
- Excel 样表实际分析
- 客户基础信息表解析
- 雪茄分档明细表解析
- 多个“指标得分”语义识别
- Decimal 评分
- 终端类型判断
- 导入暂存、确认入库、发布当前版本
- 季度明细查询
- 零售户历史查询
- SQL 跨季度终端类型比较
- 数据库查询生成 Excel 导出
- Vue 3 基础页面
- Docker Compose、Nginx、备份、恢复、部署和回滚脚本
- CSRF 中间件与前端 Header 接入
- Nginx 登录/上传 IP 限流配置
- 源文件鉴权下载
- Excel 导出公式注入防护
- 依赖安全升级

当前真实测试结果：

```text
PYTHONPATH=backend /home/leon/.tmp-cigar-venv/bin/python -m pytest backend/tests/unit -q
11 passed in 37.03s
```

前端构建结果：

```text
npm run build
✓ built in 5.97s
```

已知限制：

- 当前已在本机启动 Docker PostgreSQL，并完成 Alembic、健康检查、数据库 Session 和 CSRF 集成测试。
- Docker Compose 中 PostgreSQL 与 backend 已实机验证；Nginx、完整 Compose、备份恢复仍未完成实机验证。
- `npm audit` 已清零；`pip-audit` 当前未发现已知漏洞。
- 上传入库、发布、季度比较和导出仍需要真实 PostgreSQL 端到端测试。
- 审计日志已覆盖关键操作，但审计失败回滚策略仍需统一。

生产候选结论：未达到。
