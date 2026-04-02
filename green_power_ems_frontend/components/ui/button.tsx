import type { ButtonHTMLAttributes, PropsWithChildren } from "react";

import { cn } from "@/lib/utils/cn";

type ButtonProps = PropsWithChildren<
  ButtonHTMLAttributes<HTMLButtonElement> & {
    loading?: boolean;
  }
>;

export function Button({
  children,
  className,
  disabled,
  loading = false,
  type = "button",
  ...props
}: ButtonProps) {
  return (
    <button
      className={cn(
        "gp-button",
        disabled && "gp-button--disabled",
        className,
      )}
      disabled={disabled || loading}
      type={type}
      {...props}
    >
      <span>{children}</span>
      <span aria-hidden="true" className="gp-button__icon">
        →
      </span>
    </button>
  );
}
