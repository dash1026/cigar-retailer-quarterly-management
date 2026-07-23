# 安全检查清单

## 已实现或已补强

- `.env` 已在 `.gitignore` 和 `.dockerignore` 中排除。
- 数据目录已从 Docker build context 排除。
- 生产环境默认密钥会拒绝启动。
- 生产环境禁止 `CORS_ORIGINS=*` 与凭证组合。
- Session Cookie 使用 HttpOnly、SameSite=Lax，生产可配置 Secure。
- PostgreSQL 数据库 Session，不使用长期 JWT 存 localStorage。
- CSRF：写请求要求 `X-CSRF-Token`，Token 与 Session 绑定。
- 限流：登录和上传由 Nginx `limit_req` 做 IP 限流；确认和发布依靠 PostgreSQL 行锁与唯一索引保证并发安全。
- 文件上传：扩展名、ZIP 结构、大小和 ZIP Bomb 检查。
- 文件保存：UUID 服务端文件名，原文件名清理。
- 源文件下载：只通过 batch_id，路径限制在 `UPLOAD_ROOT`。
- Excel 导出：转义 `= + - @` 开头字符串，客户编码按文本输出。
- Nginx：禁止 `.env`、`.git`、备份文件、隐藏文件；设置安全响应头。
- 审计日志：登录、退出、改密、用户、季度、导入、发布、下载、导出、比较等关键操作已接入。

## 尚需验证或补强

- CSRF 已通过真实 PostgreSQL Session 集成测试。
- 审计失败回滚策略尚未统一封装。
- OpenAPI 文档生产环境限制尚未实现。
- Docker backend 容器非 root 已启动验证；本地挂载目录需要确保 app 用户可写。
- HTTPS server 块需要在真实域名证书签发后验证。
- `pip-audit` 当前未发现 FastAPI/Starlette/Pydantic 已安装组合存在已知漏洞。
