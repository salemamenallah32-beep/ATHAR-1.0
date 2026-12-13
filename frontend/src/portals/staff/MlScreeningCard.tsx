import { useTranslation } from "react-i18next";
import type { MlClass } from "../../api/orchestratorApi";

interface Props {
  pAbnormal: number; abnormal: boolean; classes: MlClass[]; note: string; modelVersion: string;
  indicators?: { attendance_rate: number; math_score: number }; source?: string;
}

/** Result of the two-stage ML/DL cascade, shown as a vigilance signal with its explanations (never a diagnosis). */
export function MlScreeningCard({ pAbnormal, abnormal, classes, note, modelVersion, indicators, source }: Props) {
  const { t } = useTranslation();
  const pct = (x: number) => `${Math.round(x * 100)} %`;
  return (
    <div className="rounded-3xl border border-line bg-surface p-5" data-testid="ml-card">
      <p className={`text-label font-extrabold uppercase tracking-[0.14em] rtl:tracking-normal ${abnormal ? "text-raspberry-ink" : "text-leaf-ink"}`}>
        {abnormal ? t("ai.ml.needsAttention") : t("ai.ml.noSignal")} · {t("ai.ml.stage1")} {pct(pAbnormal)}
      </p>
      <ul className="mt-4 space-y-3">
        {classes.map((c) => (
          <li key={c.name}>
            <div className="flex items-baseline justify-between gap-3">
              <span className={c.flagged ? "font-extrabold" : "text-muted"}>{c.label_fr}</span>
              <span className="text-caption font-bold">{pct(c.probability)}</span>
            </div>
            <div className="mt-1 h-2 rounded-full bg-canvas" role="img" aria-label={`${c.label_fr} ${pct(c.probability)}`}>
              <div className={`h-2 rounded-full ${c.flagged ? "bg-marigold" : "bg-cerulean/40"}`} style={{ width: pct(c.probability).replace(" ", "") }} />
            </div>
            {c.flagged && c.top_factors.length > 0 && (
              <p className="mt-1 text-caption text-muted">{t("ai.ml.factors")} : <bdi>{c.top_factors.join(", ")}</bdi></p>)}
          </li>))}
      </ul>
      {indicators && (
        <p className="mt-4 text-caption">{t("ai.ml.attendance")} : <b>{indicators.attendance_rate} %</b> · {t("ai.ml.math")} : <b>{indicators.math_score}/20</b></p>)}
      {source && <p className="mt-1 text-caption text-muted">{t("ai.ml.source")} : <bdi>{source}</bdi></p>}
      <p className="mt-3 text-caption text-muted"><bdi>{modelVersion}</bdi></p>
      <p className="mt-1 text-caption text-muted">{note}</p>
    </div>
  );
}
