# Green Power EMS Backend API

Root URL:
- `GET /`
  Returns service status plus the primary API, docs, dashboard, analytics, and realtime entrypoints.

Base API URL: `/api/v1/`

Authentication:
- JWT Bearer tokens
- Obtain tokens from `POST /api/v1/auth/login/`
- Refresh tokens from `POST /api/v1/auth/refresh/`
- Bootstrap current user from `GET /api/v1/auth/me/`

Client frontend authentication:
- Use `POST /api/v1/client-auth/login/` for the client dashboard app
- Use `GET /api/v1/client-auth/me/` to bootstrap the client dashboard shell
- Use `GET /api/v1/client-frontend/bootstrap/` for a single-call initial render payload
- `ADMIN` and `OM` users are intentionally rejected from the client frontend auth/bootstrap flow

Recommended request flow:
1. Authenticate with `POST /api/v1/client-auth/login/`
2. Call `GET /api/v1/client-auth/me/`
3. If the authenticated user is a client with multiple assignments, call `GET /api/v1/clients/my-clients/` and choose a `client_id`
4. Call `GET /api/v1/client-frontend/bootstrap/?client_id=...` to receive client profile, selected dashboard, dashboard config, analytics cards, and the first widget dataset in one response
5. Use `GET /api/v1/dashboards/config/?client_id=...` and `GET /api/v1/dashboards/analytics/?client_id=...` only when the frontend needs to refresh those sections independently
6. Pass `client_id` to client-scoped device, dashboard, topic, and topic-data endpoints where needed
7. Open `GET /api/v1/realtime/topic-data/stream/?topic_code=...&client_id=...` as an SSE stream when a live widget needs an initial snapshot, update events, and heartbeats

Primary role model:
- `ADMIN`: manage users, assignments, clients, devices, dashboards, thresholds, and audit visibility
- `OM`: read assigned clients/devices/data, view dashboards, update thresholds on accessible devices
- `CLIENT`: read only their client scope and assigned dashboards

Core endpoints:
- `GET /`
- `POST /api/v1/client-auth/login/`
- `GET /api/v1/client-auth/me/`
- `GET /api/v1/client-frontend/bootstrap/`
- `GET|POST|PATCH|DELETE /api/v1/users/`
- `GET /api/v1/users/?role=ADMIN|OM|CLIENT`
- `GET|POST|PATCH|DELETE /api/v1/clients/`
- `GET /api/v1/clients/my/`
- `GET /api/v1/clients/my-clients/`
- `GET|POST|PATCH|DELETE /api/v1/devices/`
  Supports filters/search/order/pagination:
  `?client_id=...`, `?device_type=SOLAR`, `?search=...`, `?ordering=name`, `?page=1&page_size=25`
- `GET /api/v1/devices/{id}/topics/`
- `GET|POST|PATCH|DELETE /api/v1/topics/`
  Supports filters/search/order/pagination:
  `?client_id=...`, `?device_id=...`, `?topic_code=...`, `?search=...`, `?ordering=code`, `?page=1&page_size=25`
- `GET /api/v1/topics/{id}/data/`
  Supports filters: `?from=...`, `?to=...`, `?limit=...`
- `GET /api/v1/topics/{id}/data/latest/`
- `GET|POST /api/v1/topic-data/`
  Supports filters/search/order/pagination:
  `?topic_code=mqtt_rt_data`, `?topic_id=...`, `?device_id=...`, `?search=...`, `?ordering=-recorded_at`, `?page=1&page_size=25`
- `GET /api/v1/realtime/topic-data/stream/`
  SSE endpoint. Requires `topic_code`; optional `client_id`. Emits `snapshot`, `update`, and `heartbeat` events
- `GET /api/v1/client-types/`
- `GET /api/v1/dashboard-scopes/`
- `GET /api/v1/dashboards/`
  Supports filters/search/order/pagination:
  `?client_type=GRID_TIED&scope=MAIN`, `?search=grid`, `?ordering=name`, `?page=1&page_size=25`
- `GET /api/v1/dashboards/my/`
- `GET /api/v1/dashboards/config/`
  Returns a frontend-oriented widget layout, topic bindings, and client context for a dashboard code or inferred client dashboard
- `GET /api/v1/dashboards/analytics/`
  Returns cards and chart-ready series for the selected client and dashboard
- `GET|POST|PATCH|DELETE /api/v1/assignments/om-client/`
- `GET|POST|PATCH|DELETE /api/v1/user-client-accesses/`
- `GET|POST|PATCH|DELETE /api/v1/thresholds/`
  Supports filters/search/order/pagination:
  `?device_id=...`, `?key=...`, `?search=...`, `?ordering=-updated_at`, `?page=1&page_size=25`
- `GET /api/v1/audit-logs/`
  Supports filters/search/order/pagination:
  `?action=LOGIN`, `?actor=<uuid>`, `?target_type=Device`, `?target_id=<id>`, `?created_from=...`, `?created_to=...`, `?search=device`, `?ordering=-created_at`, `?page=1&page_size=25`

Frontend-oriented additions:
- `client-auth/login` and `client-auth/me` define a client-only frontend contract separate from system admin/O&M operations
- `client-frontend/bootstrap` is the primary initial render endpoint for the client app
- `GET /api/v1/dashboards/config/` removes the need for the frontend to hardcode widget layouts per dashboard
- `GET /api/v1/dashboards/analytics/` reduces chart/card bootstrapping from raw topic traversal
- `topic_metadata` on `/api/v1/topics/` describes display semantics such as `display_type`, `value_key`, and `unit`
- `normalized_payload` on `/api/v1/topic-data/` gives the frontend a consistent value/unit view over generic payload JSON
- optional pagination is now available on list endpoints without breaking existing unpaginated consumers; pagination activates only when `page` or `page_size` is sent
- list endpoints now support DRF search and ordering for frontend tables and admin tools

Audit coverage:
- successful JWT logins
- successful Django admin/session logins
- user, client, device, topic, topic-data, threshold, and assignment mutations

Role notes:
- `ADMIN` can use the full API surface
- `OM` can only see assignments, clients, devices, topics, topic-data, and thresholds within assigned clients
- `CLIENT` should use `/client-auth/login/`, `/client-auth/me/`, `/client-frontend/bootstrap/`, `/clients/my/`, `/clients/my-clients/`, `/dashboards/my/`, `/dashboards/config/`, `/dashboards/analytics/`, `/devices/`, `/topics/`, `/topic-data/`, and the realtime stream with the selected `client_id`
- `ADMIN` and `OM` should use Django admin and management APIs, not the client dashboard frontend endpoints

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
- API root: `/`
- OpenAPI schema: `/api/schema/`
- Swagger UI: `/api/docs/swagger/`
- Redoc UI: `/api/docs/redoc/`
