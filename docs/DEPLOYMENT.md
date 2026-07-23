# Ubuntu 22.04+ 部署

## 安装基础软件

```bash
sudo apt update && sudo apt -y upgrade
sudo apt install -y ca-certificates curl gnupg git ufw fail2ban unattended-upgrades
sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | sudo tee /etc/apt/sources.list.d/docker.list
sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
```

## 创建部署用户

```bash
sudo adduser deploy
sudo usermod -aG docker deploy
sudo mkdir -p /opt/cigar-retailer-quarterly-management
sudo chown -R deploy:deploy /opt/cigar-retailer-quarterly-management
```

建议使用 SSH Key，禁用 root 登录和密码登录前保留当前 SSH 会话。

## 部署应用

```bash
cd /opt
git clone <your-repo-url> cigar-retailer-quarterly-management
cd /opt/cigar-retailer-quarterly-management
cp .env.example .env
chmod 600 .env
mkdir -p data/uploads data/exports data/temp data/backups
docker compose build
docker compose up -d postgres
docker compose run --rm backend alembic upgrade head
docker compose exec backend python -m app.scripts.create_admin
docker compose up -d
docker compose ps
docker compose logs -f backend
docker compose logs -f nginx
```

自动验证：

```bash
cd /opt/cigar-retailer-quarterly-management
bash deploy/scripts/verify-compose.sh
bash deploy/scripts/smoke-test.sh http://localhost
```

## HTTPS

先确保 DNS 指向服务器，并在 `.env` 设置 `DOMAIN` 和 `LETSENCRYPT_EMAIL`。

```bash
cd /opt/cigar-retailer-quarterly-management
docker compose run --rm certbot certonly --webroot -w /var/www/certbot -d "$DOMAIN" --email "$LETSENCRYPT_EMAIL" --agree-tos --no-eff-email
docker compose exec nginx nginx -s reload
docker compose run --rm certbot renew --dry-run
```

生产 HTTPS server 块可在 `deploy/nginx/conf.d/default.conf` 基础上添加 `listen 443 ssl http2`、证书路径和 80 到 443 跳转。TLS 至少启用 1.2 和 1.3。

## 基础安全

```bash
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
sudo systemctl enable --now fail2ban
sudo dpkg-reconfigure unattended-upgrades
```

PostgreSQL 仅在 Docker 内网暴露，生产 compose 不映射公网端口。当前版本不需要 Redis。

## Session 清理 Cron

```bash
sudo tee /etc/cron.d/cigar-session-cleanup >/dev/null <<'EOF'
15 3 * * * deploy cd /opt/cigar-retailer-quarterly-management && /usr/bin/docker compose exec -T backend python -m app.scripts.cleanup_sessions >> /var/log/cigar-session-cleanup.log 2>&1
EOF
sudo chmod 644 /etc/cron.d/cigar-session-cleanup
sudo cat /etc/cron.d/cigar-session-cleanup
```
