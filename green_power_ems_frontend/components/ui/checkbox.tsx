import type { InputHTMLAttributes } from "react";

type CheckboxProps = Omit<InputHTMLAttributes<HTMLInputElement>, "type"> & {
  label: string;
};

export function Checkbox({ id, label, ...props }: CheckboxProps) {
  return (
    <label className="gp-checkbox" htmlFor={id}>
      <input className="gp-checkbox__input" id={id} type="checkbox" {...props} />
      <span className="gp-checkbox__box" />
      <span className="gp-checkbox__label">{label}</span>
    </label>
  );
}
