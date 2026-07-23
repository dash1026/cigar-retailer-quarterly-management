# 雪茄零售户季度分档数据管理系统

英文标识：`cigar-retailer-quarterly-management`

## 技术栈

- Backend：Python 3.12、FastAPI、SQLAlchemy 2、Alembic、PostgreSQL、openpyxl、Argon2
- Frontend：Vue 3、TypeScript、Vite、Pinia、Element Plus、Axios
- Deploy：Docker Compose、Nginx、Certbot

## 本地开发

```bash
cd /home/leon/cigar-retailer-quarterly-management
cp .env.example .env
docker compose -f docker-compose.dev.yml up --build
```

## 生产启动

```bash
cd /opt/cigar-retailer-quarterly-management
cp .env.example .env
chmod 600 .env
docker compose build
docker compose up -d postgres
docker compose run --rm backend alembic upgrade head
docker compose exec backend python -m app.scripts.create_admin
docker compose up -d
```

## 测试

```bash
cd /home/leon/cigar-retailer-quarterly-management
PYTHONPATH=backend pytest backend/tests/unit -q
```

当前环境真实结果：`11 passed in 37.03s`。前端 `npm run build` 已通过。

## 集成验证

当前机器没有 Docker/PostgreSQL，未完成真实集成验收。具备 Docker 的 Ubuntu 环境执行：

```bash
cd /opt/cigar-retailer-quarterly-management
bash deploy/scripts/verify-compose.sh
bash deploy/scripts/smoke-test.sh http://localhost
```

生产候选状态：未达到。原因见 `docs/INTEGRATION_TEST_REPORT.md` 和 `docs/DEPENDENCY_SECURITY.md`。

## 备份与恢复

```bash
cd /opt/cigar-retailer-quarterly-management
bash deploy/scripts/backup-db.sh
bash deploy/scripts/backup-files.sh
bash deploy/scripts/restore-db.sh data/backups/db_YYYYmmdd_HHMMSS.dump
```

详细部署、安全、HTTPS 和运维说明见 `docs/DEPLOYMENT.md`、`docs/OPERATIONS.md`、`docs/BACKUP_AND_RESTORE.md`。
