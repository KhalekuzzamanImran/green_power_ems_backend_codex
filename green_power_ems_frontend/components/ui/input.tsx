import type { InputHTMLAttributes, ReactNode } from "react";
import { forwardRef } from "react";

import { cn } from "@/lib/utils/cn";

type InputProps = InputHTMLAttributes<HTMLInputElement> & {
  label: string;
  hint?: string;
  action?: ReactNode;
};

export const Input = forwardRef<HTMLInputElement, InputProps>(function Input(
  { action, className, hint, id, label, ...props },
  ref,
) {
  return (
    <label className="gp-field" htmlFor={id}>
      <span className="gp-field__label-row">
        <span className="gp-field__label">{label}</span>
        {hint ? <span className="gp-field__hint">{hint}</span> : null}
      </span>
      <span className="gp-field__input-shell">
        <input
          className={cn("gp-input", className)}
          id={id}
          ref={ref}
          {...props}
        />
        {action ? <span className="gp-field__action">{action}</span> : null}
      </span>
    </label>
  );
});
