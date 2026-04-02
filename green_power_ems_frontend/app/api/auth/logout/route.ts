import { cookies } from "next/headers";
import { NextResponse } from "next/server";

import {
  ACCESS_TOKEN_COOKIE,
  CLIENT_ID_COOKIE,
  DASHBOARD_CODE_COOKIE,
  REFRESH_TOKEN_COOKIE,
} from "@/lib/server/auth";

export async function POST() {
  const cookieStore = await cookies();

  cookieStore.delete(ACCESS_TOKEN_COOKIE);
  cookieStore.delete(REFRESH_TOKEN_COOKIE);
  cookieStore.delete(CLIENT_ID_COOKIE);
  cookieStore.delete(DASHBOARD_CODE_COOKIE);

  return NextResponse.json({ ok: true });
}
