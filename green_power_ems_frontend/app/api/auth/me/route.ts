import { NextResponse } from "next/server";

import { getClientMe } from "@/lib/server/backend";
import { getSessionCookies } from "@/lib/server/auth";

export async function GET() {
  const { accessToken } = await getSessionCookies();

  if (!accessToken) {
    return NextResponse.json({ detail: "Not authenticated." }, { status: 401 });
  }

  try {
    const me = await getClientMe(accessToken);
    return NextResponse.json(me);
  } catch (error) {
    return NextResponse.json(
      {
        detail:
          error instanceof Error
            ? error.message
            : "Unable to fetch current session.",
      },
      { status: 401 },
    );
  }
}
