# API

统一前缀：`/api/v1`

已实现：

- `POST /auth/login`
- `POST /auth/logout`
- `GET /auth/me`
- `POST /auth/change-password`
- `GET /auth/csrf`
- `GET /dashboard/summary`
- `GET /periods`
- `POST /periods`
- `GET /periods/{period_id}`
- `PATCH /periods/{period_id}`
- `POST /periods/{period_id}/close`
- `POST /periods/{period_id}/reopen`
- `POST /periods/{period_id}/archive`
- `POST /import-batches`
- `GET /import-batches`
- `GET /import-batches/{batch_id}`
- `GET /import-batches/{batch_id}/preview`
- `GET /import-batches/{batch_id}/errors`
- `POST /import-batches/{batch_id}/confirm`
- `POST /import-batches/{batch_id}/publish`
- `POST /import-batches/{batch_id}/cancel`
- `POST /import-batches/{batch_id}/archive`
- `GET /import-batches/{batch_id}/source-files/customer`
- `GET /import-batches/{batch_id}/source-files/scoring`
- `GET /cigar-records`
- `GET /cigar-records/{record_id}`
- `GET /cigar-records/summary`
- `GET /cigar-records/export`
- `GET /retailers`
- `GET /retailers/{retailer_id}`
- `GET /retailers/by-code/{customer_code}`
- `GET /retailers/{retailer_id}/history`
- `GET /retailers/{retailer_id}/trend`
- `GET /comparisons/terminal-type`
- `GET /comparisons/summary`
- `GET /comparisons/export`
- `GET /users`
- `POST /users`
- `GET /users/{user_id}`
- `PATCH /users/{user_id}`
- `POST /users/{user_id}/reset-password`
- `POST /users/{user_id}/roles`
- `GET /audit-logs`
- `GET /login-logs`
- `GET /health`
- `GET /health/live`
- `GET /health/ready`

当前已实现季度明细和季度比较 Excel 导出。其他专项导出可以基于同一 exporter 扩展。
