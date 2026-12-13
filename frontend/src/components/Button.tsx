import type { ButtonHTMLAttributes } from "react";

type Variant = "primary" | "secondary" | "danger";
const V: Record<Variant, string> = {
  primary: "bg-navy text-white hover:bg-navy/90",
  secondary: "border border-navy bg-surface text-navy hover:bg-canvas",
  danger: "border border-raspberry-ink bg-surface text-raspberry-ink hover:bg-raspberry/10",
};

export function Button({ variant = "primary", className = "", ...p }:
  ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant }) {
  return (
    <button
      {...p}
      className={`min-h-11 rounded-lg px-4 py-2 text-sm font-semibold disabled:cursor-not-allowed disabled:opacity-50 ${V[variant]} ${className}`}
    />
  );
}
