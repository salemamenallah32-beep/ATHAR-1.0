import type { ButtonHTMLAttributes } from "react";

type Variant = "primary" | "secondary" | "danger" | "ghost";
// Primary = cerulean fill with NAVY text (5.3:1). White on cerulean fails contrast (2.8:1).
const V: Record<Variant, string> = {
  primary: "bg-cerulean text-navy shadow-[0_3px_0_var(--color-cerulean-ink)] hover:brightness-95 active:translate-y-0.5 active:shadow-none",
  secondary: "border border-navy bg-surface text-navy hover:bg-canvas",
  danger: "border border-raspberry-ink bg-surface text-raspberry-ink hover:bg-raspberry-tint",
  ghost: "text-cerulean-ink hover:bg-cerulean-tint",
};

export function Button({ variant = "primary", className = "", type = "button", ...p }:
  ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant }) {
  return (
    <button type={type} {...p}
      className={`inline-flex min-h-11 items-center justify-center gap-2 rounded-full px-5 py-2 text-label font-bold transition-colors disabled:cursor-not-allowed disabled:opacity-50 ${V[variant]} ${className}`} />
  );
}
