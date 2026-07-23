# 依赖安全报告

检查时间：2026-07-08

## 后端 Python

执行命令：

```bash
cd /home/leon/cigar-retailer-quarterly-management
/home/leon/.tmp-cigar-venv/bin/python -m pip show fastapi starlette pydantic
/home/leon/.tmp-cigar-venv/bin/python -m pip_audit
```

最终版本：

```text
fastapi   0.139.0
starlette 1.3.1
pydantic  2.11.7
```

修复方式：

- 删除 `backend/pyproject.toml` 中对 `starlette==0.49.3` 的直接固定。
- 保留 `fastapi==0.139.0`，由 FastAPI 的兼容范围解析到 `starlette==1.3.1`。
- 没有单独强行升级 Starlette 到与 FastAPI 不兼容的组合。
- 将后端开发检查依赖固定为本次实际使用版本：`pytest==9.0.3`、`pytest-asyncio==1.4.0`、`ruff==0.15.20`、`mypy==2.2.0`、`types-openpyxl==3.1.5.20260518`。

复查结果：

```text
/home/leon/.tmp-cigar-venv/bin/python -m pip_audit
No known vulnerabilities found
```

兼容性检查：

```text
PYTHONPATH=backend python -m compileall -q backend/app -> 通过
GET /health/live -> 200
GET /openapi.json -> 200
GET /api/v1/auth/me -> 401
OpenAPI paths -> 41
PYTHONPATH=backend python -m pytest backend/tests/unit -q -> 11 passed
pytest tests/integration/test_database_sessions.py tests/api/test_auth.py tests/api/test_csrf.py --run-integration -q -> 7 passed
PYTHONPATH=backend python -m ruff check backend -> All checks passed
PYTHONPATH=backend python -m mypy backend/app -> Success: no issues found in 42 source files
```

注意：

- TestClient 输出 `StarletteDeprecationWarning: Using httpx with starlette.testclient is deprecated; install httpx2 instead`，当前不影响测试结果。
- 数据库 Session 和 CSRF 已在 Docker PostgreSQL 测试库验证；上传业务链路尚未端到端验证。

## 前端 npm

执行命令：

```bash
cd /home/leon/cigar-retailer-quarterly-management/frontend
npm run lint
npm run test
npm run build
npm audit --audit-level=moderate
```

结果：

```text
npm run lint -> 0 errors, 371 Vue template style warnings
npm run test -> 1 file passed, 2 tests passed
npm run build -> built in 5.94s
npm audit --audit-level=moderate -> found 0 vulnerabilities
```

本轮新增：

- `eslint.config.js`，适配 ESLint 9 flat config。
- `frontend/src/api/http.spec.ts`，验证 Axios 对写请求携带 `X-CSRF-Token`，GET 不携带。
- 开发依赖 `@eslint/js@9.30.1`、`typescript-eslint@8.49.0`。

剩余事项：

- Vue 单文件组件存在大量格式 warning，未作为本轮阻断处理；后续可单独做格式化提交。
- Vite 构建提示单包超过 500kB，建议后续路由级代码分割；这不是安全漏洞。
