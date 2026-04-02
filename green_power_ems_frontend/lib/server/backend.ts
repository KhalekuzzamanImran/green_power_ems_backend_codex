import "server-only";

import { getBackendBaseUrl } from "@/lib/server/env";
import type {
  ClientBootstrapProfile,
  ClientFrontendBootstrap,
  LoginPayload,
  TokenPair,
} from "@/types/auth";

type QueryValue = string | null | undefined;

function buildUrl(pathname: string, query?: Record<string, QueryValue>) {
  const url = new URL(pathname, `${getBackendBaseUrl()}/`);
  if (query) {
    for (const [key, value] of Object.entries(query)) {
      if (value) {
        url.searchParams.set(key, value);
      }
    }
  }
  return url;
}

async function parseBackendResponse<T>(response: Response): Promise<T> {
  const data = await response.json().catch(() => ({
    detail: "Unexpected backend response.",
  }));

  if (!response.ok) {
    const message =
      typeof data?.detail === "string"
        ? data.detail
        : "Request to backend failed.";
    throw new Error(message);
  }

  return data as T;
}

export async function loginClient(payload: LoginPayload) {
  const response = await fetch(buildUrl("/api/v1/client-auth/login/"), {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      email: payload.email,
      password: payload.password,
    }),
    cache: "no-store",
  });

  return parseBackendResponse<TokenPair>(response);
}

export async function getClientMe(accessToken: string, clientId?: string | null) {
  const response = await fetch(buildUrl("/api/v1/client-auth/me/", {
    client_id: clientId,
  }), {
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    cache: "no-store",
  });

  return parseBackendResponse<ClientBootstrapProfile>(response);
}

export async function getClientBootstrap(
  accessToken: string,
  query?: { clientId?: string | null; dashboardCode?: string | null },
) {
  const response = await fetch(
    buildUrl("/api/v1/client-frontend/bootstrap/", {
      client_id: query?.clientId,
      dashboard_code: query?.dashboardCode,
    }),
    {
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
      cache: "no-store",
    },
  );

  return parseBackendResponse<ClientFrontendBootstrap>(response);
}
