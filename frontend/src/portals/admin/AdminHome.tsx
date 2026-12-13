import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import group from "../../assets/illustrations/group.webp";
import { FIGURE } from "../../ui/figures";
import { ROLE_ORDER, summarizeUsers } from "../../api/adminData";
import { currentDisplayName } from "../../api/httpClient";
import { formatDate, relativeDay } from "../../i18n";
import { Blob } from "../../ui/Blobs";
import { CountUp } from "../../ui/CountUp";
import { Reveal } from "../../ui/Reveal";
import { useAdminData } from "./context";

const BASE = "/portal/admin";
const mark = "bg-[linear-gradient(transparent_55%,var(--color-marigold)_55%)] px-1";
const knownRole = (r: string) => (ROLE_ORDER as readonly string[]).includes(r);

/** Fluid layout like the parent portal: big type on soft shapes, plain lists, a dark curved band. No cards. */
export function AdminHome() {
  const { t } = useTranslation();
  const { data } = useAdminData();
  const s = summarizeUsers(data.users);
  const available = data.resources.filter((r) => r.available);
  const sample = data.resources.some((r) => r.is_sample);
  const { impact } = data;
  const roleName = (r: string) => (knownRole(r) ? t(`role.${r}`) : r);

  return (
    <div className="overflow-x-clip">
      <section className="relative px-4 pb-16 pt-10 sm:px-14 lg:min-h-[500px] lg:pb-32">
        <div aria-hidden="true" className="absolute inset-0 overflow-hidden">
          <Blob shape="a" fill="#E3F4FA" size={640} className="-start-40 -top-28 animate-morph" />
          <Blob shape="b" fill="#FDF5E5" size={620} className="-end-32 top-4 animate-morph-rev" />
          <Blob shape="c" fill="#EDF5E9" size={520} className="end-1/4 -bottom-64 animate-morph" />
        </div>
        <div className="relative z-10 max-w-xl lg:max-w-[46%]">
          <Reveal><p className="text-label font-extrabold uppercase tracking-[0.14em] text-cerulean-ink rtl:tracking-normal">{t("admin.roleLabel")}</p></Reveal>
          <Reveal delay={80}><h1 className="disp mt-3 text-[2.5rem] sm:text-[4rem]">{t("admin.greetingPrefix")} <em className="not-italic text-cerulean-ink"><bdi>{currentDisplayName()}</bdi></em></h1></Reveal>
          <Reveal delay={160}><p className="mt-4 max-w-lg text-xl text-navy/85">{t("admin.welcome")}</p></Reveal>
          <Reveal delay={240} className="mt-7">
            <Link to={`${BASE}/accounts`} className="inline-flex min-h-[54px] items-center rounded-full bg-leaf px-8 font-extrabold text-navy shadow-[0_5px_0_var(--color-leaf-ink)] transition hover:-translate-y-1 active:translate-y-0.5 active:shadow-none">{t("admin.seeAccounts")}</Link>
          </Reveal>
        </div>
        <img src={group} alt="" aria-hidden="true" width={1430} height={925}
          className="pointer-events-none relative z-0 mx-auto mt-8 w-full max-w-xl animate-bob lg:absolute lg:bottom-[-20px] lg:end-[3%] lg:mt-0 lg:w-[46%] lg:max-w-[720px]" />
      </section>

      {/* Key numbers (real counts from the accounts list and the resources directory) */}
      <section aria-label={t("admin.summary")} className="relative z-10 grid grid-cols-3 px-4 pt-8 sm:px-14 lg:pt-14">
        {[
          { n: s.active, label: t("admin.activeAccounts"), c: "text-cerulean-ink", b: "border-cerulean" },
          { n: s.suspended, label: t("admin.suspendedAccounts"), c: "text-marigold-ink", b: "border-marigold" },
          { n: available.length, label: t("admin.availableResources"), c: "text-leaf-ink", b: "border-leaf" },
        ].map((x, i) => (
          <Reveal key={x.label} delay={i * 90} className={i ? `border-s-4 ps-3 sm:ps-7 ${x.b}` : ""}>
            <p className={`text-5xl font-extrabold leading-none sm:text-[5rem] ${x.c}`}><CountUp to={x.n} /></p>
            <p className="mt-1 text-caption font-bold sm:text-body">{x.label}</p>
          </Reveal>
        ))}
      </section>

      {/* Accounts by role: plain rows with a thin bar */}
      <section aria-labelledby="roles-h" className="px-4 pt-16 sm:px-14 lg:pt-20">
        <Reveal><h2 id="roles-h" className="disp text-4xl sm:text-5xl"><span className={mark}>{t("admin.byRole")}</span></h2></Reveal>
        <ul className="mt-4 max-w-3xl">
          {s.byRole.map((r, i) => (
            <li key={r.role}>
              <Reveal delay={i * 40} className="flex items-center gap-4 border-b border-line py-3">
                <span className="w-44 shrink-0 font-semibold sm:w-56">{roleName(r.role)}</span>
                <span aria-hidden="true" className="h-2 flex-1 overflow-hidden rounded-full bg-line">
                  <span className="block h-full rounded-full bg-cerulean" style={{ width: `${Math.round((r.count / Math.max(s.total, 1)) * 100)}%` }} />
                </span>
                <span className="w-10 text-end font-extrabold">{r.count}</span>
              </Reveal>
            </li>
          ))}
        </ul>
      </section>

      {/* Dark curved band: the resources directory (flagged when it is sample data) */}
      <section className="relative mt-20 rounded-ss-[110px] rounded-ee-[110px] bg-navy px-6 pb-56 pt-16 text-white sm:px-14 lg:mt-24 lg:pb-16">
        <svg aria-hidden="true" viewBox="0 0 320 120" fill="none" className="absolute end-[26%] top-14 hidden w-96 lg:block">
          <path d="M6 108C60 108 70 40 130 40s40 56 100 56 52-72 84-84" stroke="rgba(255,255,255,.55)" strokeWidth="3" strokeDasharray="3 9" strokeLinecap="round" />
          <g transform="translate(300 0)"><path d="M12 22s9-8 9-14a9 9 0 1 0-18 0c0 6 9 14 9 14z" fill="#F1AA28" /><circle cx="12" cy="8" r="3" fill="#19273C" /></g>
        </svg>
        <Reveal className="relative z-10 max-w-xl">
          <h2 className="text-label font-extrabold uppercase tracking-[0.1em] text-[#7fd3f2] rtl:tracking-normal">{t("admin.resources")}</h2>
          <p className="disp mt-2 text-3xl sm:text-5xl">{t("admin.resourcesCount", { total: data.resources.length, available: available.length })}</p>
          <ul className="mt-5">
            {data.resources.slice(0, 5).map((r) => (
              <li key={r.id ?? r.name} className="flex flex-wrap items-baseline gap-x-3 border-b border-white/15 py-2 text-white/90">
                <span className="font-semibold"><bdi>{r.name}</bdi></span>
                <span className="text-caption text-white/70"><bdi>{r.city}</bdi> · {t("admin.verified")} {formatDate(r.last_verified)}</span>
                {!r.available && <span className="text-caption font-bold text-marigold">{t("admin.unavailable")}</span>}
              </li>
            ))}
          </ul>
          {sample && <p className="mt-4 text-caption text-white/80">{t("admin.sampleNote")}</p>}
        </Reveal>
        <img src={FIGURE.staff} alt="" aria-hidden="true" className="pointer-events-none absolute bottom-0 start-1/2 h-60 w-auto -translate-x-1/2 rtl:translate-x-1/2 lg:end-[6%] lg:start-auto lg:h-[360px] lg:translate-x-0 rtl:lg:translate-x-0" />
      </section>

      {/* To watch + follow-up indicators: plain lists */}
      <section className="grid gap-14 px-4 py-16 sm:px-14 lg:grid-cols-2 lg:gap-20">
        <Reveal>
          <h2 className="disp text-3xl sm:text-4xl"><span className={mark}>{t("admin.toWatch")}</span></h2>
          <h3 className="mt-5 font-extrabold">{t("admin.suspendedList")}</h3>
          {s.suspendedList.length === 0 ? <p className="mt-2 text-muted">{t("admin.none")}</p> : (
            <ul className="mt-1">{s.suspendedList.map((u) => <li key={u.id} className="flex gap-3 border-b border-line py-3"><span aria-hidden="true" className="mt-2 size-3 shrink-0 rounded-full bg-marigold" /><span className="flex-1"><bdi>{u.display_name}</bdi> · <span className="text-muted">{roleName(u.role)}</span></span></li>)}</ul>
          )}
          <h3 className="mt-6 font-extrabold">{t("admin.neverLoggedIn")}</h3>
          {s.neverLoggedIn.length === 0 ? <p className="mt-2 text-muted">{t("admin.none")}</p> : (
            <ul className="mt-1">{s.neverLoggedIn.slice(0, 6).map((u) => <li key={u.id} className="flex gap-3 border-b border-line py-3"><span aria-hidden="true" className="mt-2 size-3 shrink-0 rounded-full bg-cerulean" /><span className="flex-1"><bdi>{u.display_name}</bdi> · <span className="text-muted">{roleName(u.role)}</span></span></li>)}</ul>
          )}
          <Link to={`${BASE}/accounts`} className="mt-4 inline-flex min-h-11 items-center text-label font-bold text-cerulean-ink underline">{t("admin.viewAll")}</Link>
        </Reveal>
        <Reveal delay={120}>
          <h2 className="disp text-3xl sm:text-4xl">{t("admin.followUp")}</h2>
          <dl className="mt-3">
            <Row label={t("admin.actionsDone")} value={impact.actions_total > 0 ? `${impact.actions_completed} / ${impact.actions_total}` : t("common.noData")} />
            <Row label={t("admin.casesClosed")} value={String(impact.cases_closed)} />
            <Row label={t("admin.avgDelay")} value={impact.avg_days_signal_to_approved_plan == null ? t("common.noData") : `${impact.avg_days_signal_to_approved_plan} ${t("admin.days")}`} />
            <Row label={t("admin.humanDecisions")} value={String(impact.human_decisions)} />
          </dl>
          <h3 className="mt-6 font-extrabold">{t("admin.unmetNeeds")}</h3>
          {data.unmet.length === 0 ? <p className="mt-2 text-muted">{t("admin.noUnmet")}</p> : (
            <ul className="mt-1">{data.unmet.slice(0, 5).map((u, i) => <li key={`${u.plan_id}-${i}`} className="border-b border-line py-3"><bdi>{u.need}</bdi><span className="block text-caption text-muted">{relativeDay(u.created_at)}</span></li>)}</ul>
          )}
        </Reveal>
      </section>
    </div>
  );
}

function Row({ label, value }: { label: string; value: string }) {
  return <div className="flex items-baseline justify-between gap-4 border-b border-line py-3"><dt>{label}</dt><dd className="font-extrabold">{value}</dd></div>;
}
