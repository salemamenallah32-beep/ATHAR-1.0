import type { ReactNode } from "react";

export function Card({ children, className = "", as: Tag = "section" }:
  { children: ReactNode; className?: string; as?: "section" | "div" | "article" }) {
  return <Tag className={`rounded-3xl border border-white bg-white/80 p-5 shadow-soft backdrop-blur-sm sm:p-6 ${className}`}>{children}</Tag>;
}

export function CardHeader({ title, action }: { title: ReactNode; action?: ReactNode }) {
  return (
    <div className="mb-3 flex items-center justify-between gap-3">
      <h2 className="text-h3 font-bold">{title}</h2>
      {action}
    </div>
  );
}
