# 备份与恢复

```bash
cd /opt/cigar-retailer-quarterly-management
bash deploy/scripts/backup-db.sh
bash deploy/scripts/backup-files.sh
```

恢复：

```bash
cd /opt/cigar-retailer-quarterly-management
bash deploy/scripts/restore-db.sh data/backups/db_YYYYmmdd_HHMMSS.dump
```

恢复脚本会校验 SHA-256、要求二次确认，并先备份当前数据库。

当前机器已有 Docker/PostgreSQL，并已启动项目 PostgreSQL 容器；备份恢复脚本尚未在测试数据库完成恢复演练。脚本已使用 `set -Eeuo pipefail`，恢复使用输入重定向避免管道错误被吞掉。
