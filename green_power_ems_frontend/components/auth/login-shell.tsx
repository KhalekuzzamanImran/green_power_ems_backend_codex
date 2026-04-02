import { LoginForm } from "@/components/auth/login-form";

const sellingPoints = [
  {
    title: "24/7 Monitoring",
    description: "Track your infrastructure in real-time",
  },
  {
    title: "Instant Alerts",
    description: "Get notified of critical events immediately",
  },
  {
    title: "Secure Access",
    description: "Enterprise-grade security and encryption",
  },
];

export function LoginShell() {
  return (
    <main className="login-page">
      <div className="login-page__ring" aria-hidden="true" />
      <div className="login-page__ring login-page__ring--secondary" aria-hidden="true" />
      <div className="login-page__grid" aria-hidden="true" />

      <section className="login-page__hero">
        <div className="login-page__hero-copy">
          <h1>
            Login into
            <br />
            your account
          </h1>
          <p>
            Real time service monitoring and management for your data center
            infrastructure
          </p>

          <ul className="login-page__selling-points">
            {sellingPoints.map((item) => (
              <li key={item.title}>
                <span className="login-page__check" aria-hidden="true">
                  ✓
                </span>
                <div>
                  <strong>{item.title}</strong>
                  <span>{item.description}</span>
                </div>
              </li>
            ))}
          </ul>
        </div>
      </section>

      <section className="login-card" aria-label="Sign in">
        <div className="login-card__logo-wrap">
          <img
            alt="Green Power"
            className="login-card__logo"
            height="84"
            src="/green_power_logo.svg"
            width="160"
          />
        </div>
        <header className="login-card__header">
          <h2>Welcome back</h2>
          <p>Please enter your credentials to continue</p>
        </header>
        <LoginForm />
      </section>

      <footer className="login-page__footer">
        © 2025 <strong>ADN DigiNet</strong>. All Rights Reserved.
      </footer>
    </main>
  );
}
