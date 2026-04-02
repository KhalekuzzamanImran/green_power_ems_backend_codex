# Green Power EMS Frontend

Next.js client dashboard frontend for Green Power EMS.

## Scope

This app is intended for `CLIENT` users only.

Primary backend flow:

1. `POST /api/v1/client-auth/login/`
2. `GET /api/v1/client-auth/me/`
3. `GET /api/v1/client-frontend/bootstrap/`

## Local setup

1. Copy `.env.example` to `.env.local`
2. Install dependencies
3. Start the dev server

```bash
npm install
npm run dev
```

Default frontend URL:

```text
http://127.0.0.1:3030
```

## Environment

- `API_BASE_URL`
  Server-side backend origin used by Next.js route handlers and server components
- `NEXT_PUBLIC_API_BASE_URL`
  Public backend origin if the client later needs direct browser-side reads

## Structure

- `app/(auth)/login`
  Figma-based login screen
- `app/(dashboard)/dashboard`
  Protected placeholder dashboard page wired to backend bootstrap
- `app/api/auth/*`
  Internal auth proxy routes and cookie handling
- `components/auth`
  Auth-specific UI
- `components/ui`
  Reusable primitives
- `lib/server`
  Backend and session helpers
- `types`
  Shared frontend API types

## Docker

Build the image from the frontend directory:

```bash
docker build -t green-power-ems-frontend .
```

Run it independently:

```bash
docker run --rm -p 3030:3030 \
  -e API_BASE_URL=http://127.0.0.1:8088 \
  -e NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8088 \
  green-power-ems-frontend
```

If the backend is not running on the same machine, replace the backend URL with the correct host or domain.

For a simpler one-command run, use Docker Compose from the frontend directory:

```bash
docker compose up --build
```

This compose file defaults to `http://host.docker.internal:8088` for the backend, which works for Docker on this Linux setup because the host gateway mapping is included.

If you want a different backend URL, run:

```bash
API_BASE_URL=http://139.59.22.47:8088 \
NEXT_PUBLIC_API_BASE_URL=http://139.59.22.47:8088 \
docker compose up --build
```
