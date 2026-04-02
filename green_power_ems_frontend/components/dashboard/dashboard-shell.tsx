import { LogoutButton } from "@/components/dashboard/logout-button";
import type { ClientFrontendBootstrap } from "@/types/auth";

function toTitleCase(value: string) {
  return value
    .toLowerCase()
    .split(/[_\s-]+/)
    .filter(Boolean)
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" ");
}

function deriveSourceTabs(bootstrap: ClientFrontendBootstrap) {
  const trackedCodes = bootstrap.analytics.cards.tracked_topic_codes.join(" ").toLowerCase();
  const clientType = bootstrap.client.client_type_code.toLowerCase();
  const scopeCode = bootstrap.client.dashboard_scope_code.toLowerCase();
  const isGridTiedMainDashboard =
    (clientType === "grid_tied" || clientType === "grid-tied") &&
    (scopeCode === "main" || scopeCode === "main_dashboard" || scopeCode === "main-dashboard");

  if (!isGridTiedMainDashboard) {
    return [];
  }

  const available = {
    Solar: trackedCodes.includes("solar") || trackedCodes.includes("mqtt") || clientType.includes("grid"),
    Grid: trackedCodes.includes("grid"),
    BESS: trackedCodes.includes("bess") || trackedCodes.includes("battery"),
    "DG Set": trackedCodes.includes("dg") || trackedCodes.includes("diesel"),
  };

  return Object.entries(available).map(([label, isAvailable]) => ({
    label,
    isAvailable,
  }));
}

function DashboardBrand() {
  return (
    <div className="dashboard-topbar__brand">
      <span className="dashboard-topbar__brand-icon">GP</span>
      <span className="dashboard-topbar__brand-text">GPL EMS</span>
    </div>
  );
}

export function DashboardShell({
  bootstrap,
}: {
  bootstrap: ClientFrontendBootstrap;
}) {
  const sourceTabs = deriveSourceTabs(bootstrap);
  const showSourceTabs = sourceTabs.length > 0;
  const clientInitial =
    bootstrap.client.site_name.trim().charAt(0).toUpperCase() || "C";

  return (
    <main className="dashboard-shell">
      <header className="dashboard-topbar">
        <div className="dashboard-topbar__inner">
          <DashboardBrand />

          <nav aria-label="Primary" className="dashboard-topbar__nav">
            <a className="dashboard-topbar__link dashboard-topbar__link--active" href="/dashboard">
              <span className="dashboard-topbar__link-icon" />
              <span>Main</span>
            </a>

            {showSourceTabs ? <span className="dashboard-topbar__divider" /> : null}

            {showSourceTabs ? (
              <div className="dashboard-topbar__source-group">
                <span className="dashboard-topbar__source-label">Sources</span>
                {sourceTabs.map((tab) => (
                  <button
                    className="dashboard-topbar__source-tab"
                    data-available={tab.isAvailable ? "true" : "false"}
                    key={tab.label}
                    type="button"
                  >
                    <span className="dashboard-topbar__source-dot" />
                    <span>{tab.label}</span>
                  </button>
                ))}
              </div>
            ) : null}
          </nav>

          <div className="dashboard-topbar__actions">
            <div className="dashboard-topbar__site-chip">
              <span className="dashboard-topbar__site-chip-dot" />
              <span>{bootstrap.client.site_name}</span>
            </div>
            <LogoutButton
              clientInitial={clientInitial}
              clientName={bootstrap.client.site_name}
            />
          </div>
        </div>
      </header>

      <div className="dashboard-shell__body">
        <aside className="dashboard-shell__sidebar" aria-hidden="true" />

        <section className="dashboard-shell__content">
          <div className="dashboard-shell__status-bar">
            <div className="dashboard-shell__heading">
              <h1>{toTitleCase(bootstrap.dashboard.name)}</h1>
              <p>Real-time monitoring and analytics</p>
            </div>

            <div className="dashboard-shell__license">
              <span className="dashboard-shell__license-icon" />
              <span>Green Power Licensed</span>
            </div>
          </div>

          <div className="dashboard-shell__canvas">
            <div className="dashboard-shell__canvas-overlay">
              <div className="dashboard-shell__context-card">
                <span className="dashboard-shell__context-label">Authenticated Client</span>
                <strong>{bootstrap.client.site_name}</strong>
                <p>
                  {bootstrap.dashboard.name} is loaded for {bootstrap.client.client_type}.
                </p>
              </div>

              <div className="dashboard-shell__context-metrics">
                <article>
                  <span>Devices</span>
                  <strong>{bootstrap.analytics.cards.device_count}</strong>
                </article>
                <article>
                  <span>Topics</span>
                  <strong>{bootstrap.analytics.cards.active_topic_count}</strong>
                </article>
                <article>
                  <span>Data Points</span>
                  <strong>{bootstrap.analytics.cards.data_point_count}</strong>
                </article>
              </div>
            </div>
          </div>
        </section>
      </div>

      <footer className="dashboard-footer">
        <div className="dashboard-footer__inner">
          <span>
            © 2026 Green Power License Dashboard - Energy Management System
          </span>
          <span>v1.0.0 • ADN Diginet</span>
        </div>
      </footer>
    </main>
  );
}
