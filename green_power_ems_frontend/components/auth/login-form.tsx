"use client";

import type { FormEvent } from "react";
import { useMemo, useState, useTransition } from "react";
import { useRouter } from "next/navigation";

import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Input } from "@/components/ui/input";

function PasswordVisibilityIcon({ visible }: { visible: boolean }) {
  return (
    <svg
      aria-hidden="true"
      className="gp-field__icon"
      fill="none"
      viewBox="0 0 18 18"
      xmlns="http://www.w3.org/2000/svg"
    >
      <path
        d="M1.5 9C2.86 6.33 5.55 4.5 9 4.5C12.45 4.5 15.14 6.33 16.5 9C15.14 11.67 12.45 13.5 9 13.5C5.55 13.5 2.86 11.67 1.5 9Z"
        stroke="currentColor"
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth="1.2"
      />
      <path
        d="M9 11.25C10.2426 11.25 11.25 10.2426 11.25 9C11.25 7.75736 10.2426 6.75 9 6.75C7.75736 6.75 6.75 7.75736 6.75 9C6.75 10.2426 7.75736 11.25 9 11.25Z"
        stroke="currentColor"
        strokeWidth="1.2"
      />
      {visible ? (
        <path
          d="M3 15L15 3"
          stroke="currentColor"
          strokeLinecap="round"
          strokeWidth="1.2"
        />
      ) : null}
    </svg>
  );
}

export function LoginForm() {
  const router = useRouter();
  const [isPending, startTransition] = useTransition();
  const [showPassword, setShowPassword] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [rememberMe, setRememberMe] = useState(true);

  const isSubmitDisabled = useMemo(() => {
    return !email.trim() || !password.trim() || isPending;
  }, [email, isPending, password]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErrorMessage(null);

    startTransition(async () => {
      try {
        const response = await fetch("/api/auth/login", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            email,
            password,
            rememberMe,
          }),
        });

        const data = await response.json().catch(() => ({
          detail: "Unable to sign in right now.",
        }));

        if (!response.ok) {
          setErrorMessage(
            typeof data?.detail === "string"
              ? data.detail
              : "Unable to sign in right now.",
          );
          return;
        }

        router.push("/dashboard");
        router.refresh();
      } catch {
        setErrorMessage("Network error while contacting the authentication service.");
      }
    });
  }

  return (
    <form className="login-card__form" onSubmit={handleSubmit}>
      <Input
        autoComplete="username"
        id="email"
        label="Email address"
        name="email"
        onChange={(event) => setEmail(event.target.value)}
        placeholder="name@example.com"
        required
        type="text"
        value={email}
      />

      <Input
        action={
          <button
            aria-label={showPassword ? "Hide password" : "Show password"}
            className="gp-field__icon-button"
            onClick={(event) => {
              event.preventDefault();
              setShowPassword((current) => !current);
            }}
            type="button"
          >
            <PasswordVisibilityIcon visible={showPassword} />
          </button>
        }
        autoComplete="current-password"
        hint="Forgot password?"
        id="password"
        label="Password"
        name="password"
        onChange={(event) => setPassword(event.target.value)}
        placeholder="Enter your password"
        required
        type={showPassword ? "text" : "password"}
        value={password}
      />

      <Checkbox
        checked={rememberMe}
        id="remember-me"
        label="Remember me for 30 days"
        onChange={(event) => setRememberMe(event.target.checked)}
      />

      {errorMessage ? <p className="login-card__error">{errorMessage}</p> : null}

      <Button className="login-card__submit" loading={isPending} type="submit">
        {isPending ? "Signing in" : "Sign in"}
      </Button>

      <p className="login-card__signup">
        Don&apos;t have an account? <span>Sign up</span>
      </p>
    </form>
  );
}
