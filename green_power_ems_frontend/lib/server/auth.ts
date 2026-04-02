import { cookies } from "next/headers";

export const ACCESS_TOKEN_COOKIE = "gp_access_token";
export const REFRESH_TOKEN_COOKIE = "gp_refresh_token";
export const CLIENT_ID_COOKIE = "gp_client_id";
export const DASHBOARD_CODE_COOKIE = "gp_dashboard_code";

export async function getSessionCookies() {
  const cookieStore = await cookies();
  return {
    accessToken: cookieStore.get(ACCESS_TOKEN_COOKIE)?.value ?? null,
    refreshToken: cookieStore.get(REFRESH_TOKEN_COOKIE)?.value ?? null,
    clientId: cookieStore.get(CLIENT_ID_COOKIE)?.value ?? null,
    dashboardCode: cookieStore.get(DASHBOARD_CODE_COOKIE)?.value ?? null,
  };
}
