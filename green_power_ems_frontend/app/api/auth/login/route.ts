import { NextResponse } from "next/server";

import {
  ACCESS_TOKEN_COOKIE,
  CLIENT_ID_COOKIE,
  DASHBOARD_CODE_COOKIE,
  REFRESH_TOKEN_COOKIE,
} from "@/lib/server/auth";
import { getClientMe, loginClient } from "@/lib/server/backend";
import type { LoginPayload } from "@/types/auth";

const ACCESS_TOKEN_MAX_AGE = 60 * 30;
const REFRESH_TOKEN_MAX_AGE = 60 * 60 * 24;

export async function POST(request: Request) {
  try {
    const payload = (await request.json()) as LoginPayload;
    const tokenPair = await loginClient(payload);
    let me = await getClientMe(tokenPair.access);

    if (!me.client_id && me.accessible_clients.length > 0) {
      me = await getClientMe(tokenPair.access, me.accessible_clients[0].id);
    }

    if (!me.accessible_clients.length) {
      return NextResponse.json(
        {
          detail:
            "This client account is authenticated but no client access is assigned yet. Please contact the administrator.",
        },
        { status: 403 },
      );
    }

    const response = NextResponse.json({ ok: true });

    response.cookies.set(ACCESS_TOKEN_COOKIE, tokenPair.access, {
      httpOnly: true,
      sameSite: "lax",
      secure: process.env.NODE_ENV === "production",
      path: "/",
      maxAge: payload.rememberMe ? REFRESH_TOKEN_MAX_AGE : ACCESS_TOKEN_MAX_AGE,
    });
    response.cookies.set(REFRESH_TOKEN_COOKIE, tokenPair.refresh, {
      httpOnly: true,
      sameSite: "lax",
      secure: process.env.NODE_ENV === "production",
      path: "/",
      maxAge: payload.rememberMe ? REFRESH_TOKEN_MAX_AGE : ACCESS_TOKEN_MAX_AGE,
    });

    if (me.client_id) {
      response.cookies.set(CLIENT_ID_COOKIE, me.client_id, {
        httpOnly: true,
        sameSite: "lax",
        secure: process.env.NODE_ENV === "production",
        path: "/",
        maxAge: payload.rememberMe ? REFRESH_TOKEN_MAX_AGE : ACCESS_TOKEN_MAX_AGE,
      });
    }

    if (me.dashboard?.code) {
      response.cookies.set(DASHBOARD_CODE_COOKIE, me.dashboard.code, {
        httpOnly: true,
        sameSite: "lax",
        secure: process.env.NODE_ENV === "production",
        path: "/",
        maxAge: payload.rememberMe ? REFRESH_TOKEN_MAX_AGE : ACCESS_TOKEN_MAX_AGE,
      });
    }

    return response;
  } catch (error) {
    return NextResponse.json(
      {
        detail:
          error instanceof Error ? error.message : "Unable to sign in right now.",
      },
      { status: 401 },
    );
  }
}
