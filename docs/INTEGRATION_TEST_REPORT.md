# 集成测试报告

报告时间：2026-07-08

## 当前机器依赖环境

实际检测：

```text
Ubuntu 类型：WSL2 Ubuntu 24.04.4 LTS
Docker：29.6.1
Docker Compose：v5.3.1
系统 PostgreSQL：16.14，监听 127.0.0.1:5432
项目 PostgreSQL：Docker Compose postgres:16.4-bookworm，未映射宿主端口
Redis：当前版本不使用，Compose 中不存在 Redis 服务
```

本轮创建了本地 `.env`，使用随机生成的本地开发密钥和数据库密码，未输出敏感值。`data/uploads`、`data/exports`、`data/temp`、`data/backups` 已调整为本地容器可写权限。

## 已执行

Docker/PostgreSQL：

```text
docker compose config --quiet -> 通过
docker compose config --services -> certbot, postgres, backend, nginx
docker compose up -d postgres -> postgres healthy
docker compose build backend -> 通过
docker compose up -d backend -> backend healthy
GET /health/live -> 200
GET /health/ready -> 200，database/uploadWritable/exportWritable/alembicHead 均为 true
```

Alembic：

```text
alembic history -> 0001_initial, 0002_database_sessions, 0003_staging_row_uniqueness
alembic heads -> 0003_staging_row_uniqueness
alembic upgrade head -> 通过
alembic current -> 0003_staging_row_uniqueness (head)
alembic downgrade -1 && alembic upgrade head -> 通过
```

数据库约束验证：

```text
user_sessions.token_hash 唯一索引 -> ix_user_sessions_token_hash
import_batches(period_id, version_number) 唯一 -> import_batches_period_id_version_number_key
import_batches(period_id, customer_file_sha256, scoring_file_sha256) 唯一 -> uq_batch_period_file_sha
同季度仅一个 is_current=true -> uq_import_batches_current_period 部分唯一索引
cigar_grade_records(batch_id, source_row_number) 唯一 -> cigar_grade_records_batch_id_source_row_number_key
import_staging_rows(batch_id, source_row_number) 唯一 -> uq_staging_batch_source_row
```

后端检查：

```text
PYTHONPATH=backend /home/leon/.tmp-cigar-venv/bin/python -m ruff check backend
All checks passed!

PYTHONPATH=backend /home/leon/.tmp-cigar-venv/bin/python -m mypy backend/app
Success: no issues found in 42 source files

PYTHONPATH=backend /home/leon/.tmp-cigar-venv/bin/python -m pytest backend/tests/unit -q
11 passed in 49.58s

pytest tests/integration/test_database_sessions.py tests/api/test_auth.py tests/api/test_csrf.py --run-integration -q
7 passed in 3.43s
```

Session 与认证真实 PostgreSQL 验证：

```text
登录创建 user_sessions -> 已测试
Cookie 保存原始随机 Token -> 已测试
数据库只保存 HMAC-SHA256 Token 哈希 -> 已测试
数据库不保存原始 Token -> 已测试
/auth/me 识别登录状态 -> 已测试
退出后 Session 撤销 -> 已测试
退出响应删除 Cookie -> 已测试
过期 Session 不可使用 -> 已测试
禁用用户后旧 Session 失效 -> 已测试
修改密码后旧 Session 失效 -> 已测试
CSRF Token 与具体 Session 绑定 -> 已测试
账号登录失败锁定 -> 已测试
```

前端：

```text
node --version -> v22.22.2
npm --version -> 11.17.0
npm ci -> 通过，found 0 vulnerabilities
npm run lint -> 0 errors, 371 warnings
npm run type-check -> 失败，脚本不存在
npm run typecheck -> 通过
npm run test -> 1 file passed, 2 tests passed
npm run build -> 通过
npm audit -> found 0 vulnerabilities
```

## 本轮发现并修复

- 修复 `pytest==9.0.3` 与 `pytest-asyncio==1.0.0` 的依赖冲突，升级为 `pytest-asyncio==1.4.0`。
- 修复 backend editable/package discovery，显式只打包 `app*`。
- 新增 `0003_staging_row_uniqueness`，补齐 `import_staging_rows(batch_id, source_row_number)` 唯一约束。
- 修复登录/退出 Cookie 写入丢失问题。
- 增加改密后旧 Session 失效逻辑。
- 新增数据库 Session、认证、CSRF 集成测试。

## 尚未完成

- 真实样表上传、暂存、预览、确认入库、发布、查询、导出链路尚未完成端到端验收。
- 同季度 V1/V2 发布、并发发布和审计日志尚未完成真实测试。
- 2026-Q1/Q2 季度比较与导出尚未完成真实测试。
- 完整 `docker compose up -d` 启动 Nginx/前端、Nginx 代理和重启持久化尚未完成。
- 备份恢复脚本尚未在测试数据库做恢复演练。
- 前端尚未连接真实后端做浏览器端到端验证。
