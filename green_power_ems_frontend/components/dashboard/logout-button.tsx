"use client";

import { useRouter } from "next/navigation";
import { useTransition } from "react";

export function LogoutButton({
  clientInitial,
  clientName,
}: {
  clientInitial: string;
  clientName: string;
}) {
  const router = useRouter();
  const [isPending, startTransition] = useTransition();

  return (
    <button
      aria-label="Sign out"
      className="dashboard-topbar__profile"
      disabled={isPending}
      onClick={() => {
        startTransition(async () => {
          await fetch("/api/auth/logout", {
            method: "POST",
          });
          router.push("/login");
          router.refresh();
        });
      }}
      type="button"
    >
      <span className="dashboard-topbar__avatar">{clientInitial}</span>
      <span className="dashboard-topbar__profile-label">
        {isPending ? "Signing out..." : clientName}
      </span>
    </button>
  );
}
