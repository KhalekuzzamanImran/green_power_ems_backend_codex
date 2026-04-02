import { redirect } from "next/navigation";

import { getClientMe } from "@/lib/server/backend";
import { getSessionCookies } from "@/lib/server/auth";

export default async function HomePage() {
  const { accessToken } = await getSessionCookies();
  if (!accessToken) {
    redirect("/login");
  }

  try {
    await getClientMe(accessToken);
    redirect("/dashboard");
  } catch {
    redirect("/login");
  }
}
