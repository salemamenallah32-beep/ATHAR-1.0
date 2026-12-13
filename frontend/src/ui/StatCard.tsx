import type { LucideIcon } from "lucide-react";

const TONE = { cerulean: "bg-cerulean", marigold: "bg-marigold", leaf: "bg-leaf" } as const;

/** Solid logo-colour tile with navy text (5.3:1 or better on all three fills). `value` must come from real or clearly-labelled demo data; pass null while unknown. */
export function StatCard({ label, value, Icon, tone = "cerulean" }: { label: string; value: number | string | null; Icon?: LucideIcon; tone?: keyof typeof TONE }) {
  return (
    <div className={`flex items-center gap-3 rounded-3xl p-5 text-navy ${TONE[tone]}`}>
      {Icon && (
        <span aria-hidden="true" className="inline-flex size-11 items-center justify-center rounded-2xl bg-white/40">
          <Icon size={22} />
        </span>
      )}
      <div>
        <p className="text-caption font-semibold">{label}</p>
        <p className="text-h1 font-extrabold leading-tight">{value ?? "—"}</p>
      </div>
    </div>
  );
}
