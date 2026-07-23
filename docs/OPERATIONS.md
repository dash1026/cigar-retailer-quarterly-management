# 运维

常用命令：

```bash
cd /opt/cigar-retailer-quarterly-management
docker compose ps
docker compose logs -f backend
docker compose logs -f nginx
docker compose restart backend
docker compose down
docker compose up -d
```

健康与烟测试：

```bash
cd /opt/cigar-retailer-quarterly-management
curl -fsS http://localhost/health/live
curl -fsS http://localhost/health/ready
bash deploy/scripts/smoke-test.sh http://localhost
```

管理员创建：

```bash
cd /opt/cigar-retailer-quarterly-management
docker compose exec backend python -m app.scripts.create_admin
```

Session 清理：

```bash
cd /opt/cigar-retailer-quarterly-management
docker compose exec -T backend python -m app.scripts.cleanup_sessions --dry-run
docker compose exec -T backend python -m app.scripts.cleanup_sessions
```

Ubuntu cron：

```bash
sudo tee /etc/cron.d/cigar-session-cleanup >/dev/null <<'EOF'
15 3 * * * deploy cd /opt/cigar-retailer-quarterly-management && /usr/bin/docker compose exec -T backend python -m app.scripts.cleanup_sessions >> /var/log/cigar-session-cleanup.log 2>&1
EOF
sudo chmod 644 /etc/cron.d/cigar-session-cleanup
sudo cat /etc/cron.d/cigar-session-cleanup
```

依赖安全检查：

```bash
cd /opt/cigar-retailer-quarterly-management/frontend
npm audit
cd ../backend
pip-audit
```
