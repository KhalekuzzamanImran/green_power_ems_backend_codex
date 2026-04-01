# Green Power EMS Backend API

Base URL: `/api/v1/`

Authentication:
- JWT Bearer tokens
- Obtain tokens from `POST /api/v1/auth/login/`
- Refresh tokens from `POST /api/v1/auth/refresh/`
- Bootstrap current user from `GET /api/v1/auth/me/`

Recommended request flow:
1. Authenticate with `POST /api/v1/auth/login/`
2. Call `GET /api/v1/auth/me/`
3. If the authenticated user is a client with multiple assignments, call `GET /api/v1/clients/my-clients/` and choose a `client_id`
4. Pass `client_id` to client-scoped device, dashboard, topic, and topic-data endpoints where needed

Primary role model:
- `ADMIN`: manage users, assignments, clients, devices, dashboards, thresholds, and audit visibility
- `OM`: read assigned clients/devices/data, view dashboards, update thresholds on accessible devices
- `CLIENT`: read only their client scope and assigned dashboards

Core endpoints:
- `GET|POST|PATCH|DELETE /api/v1/users/`
- `GET /api/v1/users/?role=ADMIN|OM|CLIENT`
- `GET|POST|PATCH|DELETE /api/v1/clients/`
- `GET /api/v1/clients/my/`
- `GET /api/v1/clients/my-clients/`
- `GET|POST|PATCH|DELETE /api/v1/devices/`
  Supports filters: `?client_id=...`, `?device_type=SOLAR`
- `GET /api/v1/devices/{id}/topics/`
- `GET|POST|PATCH|DELETE /api/v1/topics/`
  Supports filters: `?client_id=...`, `?device_id=...`
- `GET /api/v1/topics/{id}/data/`
  Supports filters: `?from=...`, `?to=...`, `?limit=...`
- `GET /api/v1/topics/{id}/data/latest/`
- `GET|POST /api/v1/topic-data/`
  Supports filters: `?topic_code=mqtt_rt_data`, `?topic_id=...`, `?device_id=...`
- `GET /api/v1/client-types/`
- `GET /api/v1/dashboard-scopes/`
- `GET /api/v1/dashboards/`
  Supports filters: `?client_type=GRID_TIED&scope=MANAGEMENT`
- `GET /api/v1/dashboards/my/`
- `GET|POST|PATCH|DELETE /api/v1/assignments/om-client/`
- `GET|POST|PATCH|DELETE /api/v1/user-client-accesses/`
- `GET|POST|PATCH|DELETE /api/v1/thresholds/`
- `GET /api/v1/audit-logs/`
  Supports filters: `?action=LOGIN`, `?actor=<uuid>`, `?target_type=Device`, `?target_id=<id>`, `?created_from=...`, `?created_to=...`

Audit coverage:
- successful JWT logins
- successful Django admin/session logins
- user, client, device, topic, topic-data, threshold, and assignment mutations

Role notes:
- `ADMIN` can use the full API surface
- `OM` can only see assignments, clients, devices, topics, topic-data, and thresholds within assigned clients
- `CLIENT` should use `/auth/me/`, `/clients/my/`, `/clients/my-clients/`, `/dashboards/my/`, `/devices/`, `/topics/`, and `/topic-data/` with the selected `client_id`

Management commands:
- `python manage.py bootstrap_superuser --username admin --email admin@example.com --password strongpass`
- `python manage.py seed_master_dashboards`
- `python manage.py seed_integration_data --password ChangeMe123!`

Seeded integration users:
- `admin_demo`
- `om_demo`
- `client_grid_management`
- `client_industry_board`

Docs routes:
- OpenAPI schema: `/api/schema/`
- Swagger UI: `/api/docs/swagger/`
- Redoc UI: `/api/docs/redoc/`
