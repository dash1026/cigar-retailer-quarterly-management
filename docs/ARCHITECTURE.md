# 架构

系统采用 Python 模块化单体。

- 后端：FastAPI、SQLAlchemy 2、Alembic、PostgreSQL 数据库 Session、openpyxl、Argon2
- 前端：Vue 3、TypeScript、Vite、Pinia、Vue Router、Axios、Element Plus
- 部署：Docker Compose、Nginx、PostgreSQL、Certbot

核心边界：

- API 路由只处理 HTTP 参数、权限和响应。
- Excel 解析在 `backend/app/domain/importer`。
- 数据沉淀和发布事务在 `backend/app/services/import_service.py`。
- 跨季度比较通过 SQL CTE/FULL OUTER JOIN 完成，不把两个季度全量加载到 Python 内存。
- 历史查询读取 `cigar_grade_records` 季度快照，不读取历史 Excel 文件。
- 当前版本不依赖 Redis。登录 Session 存储在 PostgreSQL `user_sessions` 表中；原始 Token 只存在浏览器 HttpOnly Cookie，数据库保存哈希。
- 未来如需缓存或任务队列，可在模块边界内重新接入 Redis，但当前版本不要求安装或启动 Redis。
