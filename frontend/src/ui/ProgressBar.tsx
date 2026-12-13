import { useTranslation } from "react-i18next";

/**
 * Progress must come from RECORDED actions (completed / total), never from an AI prediction.
 * Pass completed + total; with total 0 the bar says "no data" instead of showing 0%.
 */
export function ProgressBar({ completed, total, label }: { completed: number; total: number; label: string }) {
  const { t } = useTranslation();
  if (total <= 0) return <p className="text-caption text-muted">{label}: {t("common.noData")}</p>;
  const pct = Math.round((Math.min(completed, total) / total) * 100);
  return (
    <div>
      <div className="mb-1 flex justify-between text-caption text-muted">
        <span>{label}</span>
        <span className="font-semibold text-navy">{pct}%</span>
      </div>
      <div role="progressbar" aria-label={label} aria-valuemin={0} aria-valuemax={100} aria-valuenow={pct}
           aria-valuetext={`${completed} / ${total}`} className="h-2 overflow-hidden rounded-full bg-line">
        <div className="h-full rounded-full bg-cerulean" style={{ width: `${pct}%` }} />
      </div>
    </div>
  );
}
