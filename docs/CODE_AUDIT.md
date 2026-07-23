# 代码审计

审计时间：2026-07-08  
审计范围：`backend/app/`、`backend/alembic/`、`backend/tests/`、`frontend/src/`、`docker-compose*.yml`、`deploy/nginx/`、`deploy/scripts/`、`.env.example`、`README.md`、`docs/`。

## 环境检查

- Docker：不可用，`docker: command not found`
- Docker Compose：不可用，`docker: command not found`
- Podman：不可用，`podman: command not found`
- PostgreSQL 客户端/服务：`psql: command not found`
- Nginx：不可用，`nginx: command not found`
- Redis：当前版本已取消依赖，不要求安装或启动。

结论：当前机器不能执行真实 PostgreSQL/Docker 集成验收。本轮只能完成静态审计、单元测试、前端构建和可运行测试配置；真实集成测试需要在安装 PostgreSQL 或 Docker 的环境执行。

## 已真实实现

- FastAPI 应用启动和路由注册，当前 OpenAPI 检查显示 41 个 path。
- SQLAlchemy 2 模型覆盖核心业务表。
- Alembic 初始迁移脚本存在，并初始化角色、权限和评分规则。
- Excel 客户基础信息表和雪茄分档表解析。
- 重复“指标得分”列按业务字段右侧语义定位。
- Decimal 评分、诚信分、终端类型规则。
- 上传保存、暂存、预览、确认入库、发布当前版本。
- 季度明细查询、零售户历史、跨季度 SQL 比较。
- 数据库查询生成 Excel 导出。
- PostgreSQL 数据库 Session 代码、CSRF 中间件、Nginx 登录/上传 IP 限流配置。
- FastAPI 0.139.0 与 Starlette 1.3.1 基本兼容检查，`pip-audit` 无已知漏洞。
- 后端 `ruff`、`mypy` 和单元测试通过。
- 前端 ESLint 9 配置和 Axios CSRF Header 单元测试。
- 源文件受控下载接口。
- Vue 前端基础页面和 Axios 封装。
- Docker Compose、Nginx、备份恢复脚本和部署文档。

## 骨架或不完整项

- 未在真实 PostgreSQL 上执行 Alembic 升降级验证。
- 未在真实 PostgreSQL 上验证 Session 和 CSRF。
- API 集成测试文件仍不足，完整业务链路未端到端验证。
- 前端已构建，但未连接真实后端完成端到端联调。
- 审计日志已覆盖更多关键操作，但普通查询失败审计、审计失败回滚策略仍不完整。
- CSRF 已实现服务端校验和前端 Header，但尚未用真实浏览器/PostgreSQL 验证。
- 登录和上传限流已交给 Nginx `limit_req`；确认/发布依靠 PostgreSQL 并发控制。
- Docker/Nginx/备份恢复脚本未在当前机器执行。

## 路由注册

路由均通过 `backend/app/api/v1/router.py` 注册。新增并确认注册：

- `GET /api/v1/auth/csrf`
- `GET /api/v1/import-batches/{batch_id}/source-files/{file_type}`
- `GET /api/v1/cigar-records/export`
- `GET /api/v1/comparisons/export`

## 模型与迁移一致性

静态检查发现模型和迁移总体对应，但存在需要真实 PostgreSQL 验证的问题：

- UUID 主键模型使用 Python default，迁移没有 server default。应用插入正常，数据库直写不会自动生成 UUID。
- 部分唯一索引 `uq_import_batches_current_period` 在模型和迁移中均存在，需要真实 PostgreSQL 验证。
- 时间字段为 `DateTime(timezone=True)`，迁移使用 timestamptz，需要真实库验证。
- 状态字段目前使用字符串而非 PostgreSQL enum，代码和迁移一致。

生产应用未调用 `Base.metadata.create_all()` 代替迁移。

## 安全审计发现与修复

已修复：

- Starlette 安全漏洞：删除直接固定的 `starlette==0.49.3`，使用 `FastAPI 0.139.0 + Starlette 1.3.1`，`pip-audit` 复查无已知漏洞。
- 后端静态检查：修复 ruff 问题，补齐多处资源不存在时的统一 404，mypy 通过。
- Session 清理脚本：支持 `--dry-run`、撤销保留期、扫描/清理/耗时输出和数据库失败非零退出。
- 前端检查：新增 ESLint 9 flat config 和 Axios CSRF Header Vitest。
- 缺少 CSRF：新增 `CSRFMiddleware`、`GET /auth/csrf`、前端 `X-CSRF-Token`。
- 取消 Redis 限流：登录/上传改由 Nginx `limit_req`，确认/发布由 PostgreSQL 并发控制。
- 源文件下载缺失：新增受控下载，只从数据库路径读取并限制在 `UPLOAD_ROOT` 内。
- OPERATOR 下载越权风险：默认只能下载自己上传的源文件；ADMIN/AUDITOR 可下载。
- 批次取消接口权限过宽：改为需要 `batch:confirm`。
- 导出 Excel 公式注入：对 `= + - @` 开头字符串转义，客户编码按文本格式。
- Docker build context 未排除数据目录：新增 `.dockerignore`。
- `selectinload("*")` 不明确：改为显式加载角色权限。
- 重复确认可能重复入库：确认逻辑增加已完成/已有记录幂等返回。
- 同季度版本/发布并发：增加对季度行 `FOR UPDATE` 锁，数据库唯一约束继续兜底。

仍需补强：

- 审计日志写入失败时，重要写操作尚未统一强制回滚。
- 源文件下载审计写入与 FileResponse 已解耦，下载过程中断不会回滚审计。
- OpenAPI 生产限制尚未实现。
- 前端 Vue 模板存在 371 个格式 warning；无 lint error，但建议后续单独格式化。

## 文件和路径

- 上传文件名通过 `sanitize_filename` 清理，服务端文件名使用 UUID 前缀。
- 下载接口不接受服务器路径参数，只接受 `batch_id` 和 `customer/scoring`。
- 下载路径使用 `Path.resolve()` 并检查 `relative_to(UPLOAD_ROOT)`，防止 `../`。
- Nginx 禁止 `.env`、`.git`、备份文件和隐藏文件访问。

## 前端 API 对齐

- 前端 `auth.login` 已读取后端返回的 `csrfToken`。
- 前端 Axios 对 POST/PATCH/DELETE 自动带 `X-CSRF-Token`。
- 页面字段大体匹配后端响应，但尚未做真实 API 联调。
- 上传页面字段名与后端 multipart 一致：`year`、`quarter`、`customerFile`、`scoringFile`、`remark`。
- `frontend/src/api/http.spec.ts` 已验证写请求携带 CSRF Header、GET 不携带。

## Docker/Nginx

- 生产 compose 中 PostgreSQL 未暴露公网端口。
- Nginx `/api/` 代理目标为 `backend:8000`。
- 前端生产镜像由 `frontend/Dockerfile` 构建，不依赖宿主机 `dist`。
- 当前机器无 Docker，未执行 `docker compose config/build/up`。

## 文档一致性

- 文档已经记录当前限制，不把未运行的 Docker/集成测试写为通过。
- `docs/INTEGRATION_TEST_REPORT.md`、`docs/DEPENDENCY_SECURITY.md`、`docs/SECURITY_CHECKLIST.md` 已存在并更新到当前状态。
