import { redirect } from "next/navigation";

import { DashboardShell } from "@/components/dashboard/dashboard-shell";
import { getClientBootstrap } from "@/lib/server/backend";
import { getSessionCookies } from "@/lib/server/auth";

export default async function DashboardPage() {
  const { accessToken, clientId, dashboardCode } = await getSessionCookies();

  if (!accessToken) {
    redirect("/login");
  }

  try {
    const bootstrap = await getClientBootstrap(accessToken, {
      clientId,
      dashboardCode,
    });

    return <DashboardShell bootstrap={bootstrap} />;
  } catch {
    redirect("/login");
  }
}
