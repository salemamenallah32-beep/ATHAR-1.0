import { AlertCircle, Inbox, Loader2 } from "lucide-react";
import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { Button } from "./Button";

export function LoadingState({ label }: { label?: string }) {
  const { t } = useTranslation();
  return (
    <p role="status" className="flex items-center gap-2 py-6 text-muted">
      <Loader2 size={18} className="animate-spin" aria-hidden="true" />{label ?? t("common.loading")}
    </p>
  );
}

export function EmptyState({ title, description, action }: { title?: string; description?: string; action?: ReactNode }) {
  const { t } = useTranslation();
  return (
    <div className="flex flex-col items-center gap-2 rounded-3xl border border-dashed border-line p-8 text-center">
      <Inbox aria-hidden="true" className="text-muted" size={28} />
      <p className="font-semibold">{title ?? t("common.emptyTitle")}</p>
      {description && <p className="max-w-sm text-label text-muted">{description}</p>}
      {action}
    </div>
  );
}

export function ErrorState({ message, onRetry }: { message?: string; onRetry?: () => void }) {
  const { t } = useTranslation();
  return (
    <div role="alert" className="flex flex-wrap items-center gap-3 rounded-2xl border border-raspberry bg-raspberry-tint p-4 text-raspberry-ink">
      <AlertCircle aria-hidden="true" size={20} />
      <p className="flex-1 font-medium">{message ?? t("common.errorGeneric")}</p>
      {onRetry && <Button variant="danger" onClick={onRetry}>{t("common.retry")}</Button>}
    </div>
  );
}

export function Alert({ tone = "info", children, compact = false }: { tone?: "info" | "warning"; children: ReactNode; compact?: boolean }) {
  const cls = tone === "warning" ? "border-marigold bg-marigold-tint text-marigold-ink" : "border-cerulean bg-cerulean-tint text-cerulean-ink";
  return <div role="note" className={`rounded-2xl border px-4 text-label ${compact ? "py-1 leading-snug sm:py-2" : "py-2"} ${cls}`}>{children}</div>;
}
