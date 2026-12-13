import { AlertTriangle, CheckCircle2, Clock, HeartHandshake, type LucideIcon } from "lucide-react";
import { useTranslation } from "react-i18next";

export type SituationStatus = "stable" | "attention" | "in_support" | "waiting_parent";

// Meaning is carried by icon + wording, never by colour alone.
const MAP: Record<SituationStatus, { Icon: LucideIcon; cls: string }> = {
  stable:         { Icon: CheckCircle2,   cls: "bg-leaf-tint text-leaf-ink border-leaf" },
  attention:      { Icon: AlertTriangle,  cls: "bg-marigold-tint text-marigold-ink border-marigold" },
  in_support:     { Icon: HeartHandshake, cls: "bg-cerulean-tint text-cerulean-ink border-cerulean" },
  waiting_parent: { Icon: Clock,          cls: "bg-marigold-tint text-marigold-ink border-marigold border-dashed" },
};

export function StatusBadge({ status }: { status: SituationStatus }) {
  const { t } = useTranslation();
  const { Icon, cls } = MAP[status];
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-caption font-semibold ${cls}`}>
      <Icon size={14} aria-hidden="true" />
      {t(`status.${status}`)}
    </span>
  );
}
