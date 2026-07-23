# 数据库

迁移：`backend/alembic/versions/0001_initial.py`

核心表：

- `users`
- `roles`
- `permissions`
- `user_roles`
- `role_permissions`
- `reporting_periods`
- `import_batches`
- `retailers`
- `customer_base_snapshots`
- `cigar_grade_records`
- `import_staging_rows`
- `scoring_rule_versions`
- `audit_logs`
- `login_logs`
- `user_sessions`

关键约束：

- `reporting_periods.year + quarter` 唯一
- `import_batches.period_id + version_number` 唯一
- `import_batches` 使用 PostgreSQL 部分唯一索引保证同一季度仅一个 `is_current = true`
- `customer_base_snapshots.batch_id + customer_code` 唯一
- `cigar_grade_records.batch_id + source_row_number` 唯一

金额和分数均使用 `NUMERIC`，不使用浮点类型。

`user_sessions` 保存数据库 Session。浏览器 Cookie 保存随机原始 Token，数据库只保存 HMAC-SHA256 Token 哈希和 CSRF Token 哈希，并记录用户、过期时间、最后访问时间、撤销时间、IP 和 User-Agent。

真实迁移验证命令：

```bash
cd /opt/cigar-retailer-quarterly-management/backend
alembic upgrade head
alembic current
alembic history
alembic downgrade -1
alembic upgrade head
```

当前机器未安装 PostgreSQL，以上命令尚未在本机验证。
