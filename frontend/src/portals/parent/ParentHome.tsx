import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import group from "../../assets/illustrations/group.webp";
import student from "../../assets/illustrations/student.webp";
import { formatDate, formatTime, relativeDay } from "../../i18n";
import { Blob } from "../../ui/Blobs";
import { CountUp } from "../../ui/CountUp";
import { FIGURE } from "../../ui/figures";
import { ProgressBar } from "../../ui/ProgressBar";
import { Reveal } from "../../ui/Reveal";
import { EmptyState } from "../../ui/States";
import { StatusBadge } from "../../ui/StatusBadge";
import type { PendingAction, PendingKind } from "../../types/parent";
import { useParentData } from "./context";

const BASE = "/portal/parent";
const PENDING_TARGET: Record<PendingKind, (p: PendingAction) => string> = {
  questionnaire: (p) => `${BASE}/children/${p.childId}/questionnaires`,
  information_request: (p) => `${BASE}/children/${p.childId}`,
  appointment_reminder: () => `${BASE}/appointments`,
};
const PIC_BG = ["bg-cerulean-tint", "bg-marigold-tint", "bg-leaf-tint"];
const DOT = ["bg-raspberry", "bg-leaf", "bg-cerulean"];

/** Today or overdue gets a warm accent; the wording ("today"/"tomorrow") carries the meaning. */
const isUrgent = (iso: string) => new Date(iso).getTime() < new Date().setHours(23, 59, 59, 999);
const mark = "bg-[linear-gradient(transparent_55%,var(--color-marigold)_55%)] px-1";

/** Fluid layout (no cards/tiles): text flows over soft shapes, illustrations carry the visuals. */
export function ParentHome() {
  const { t } = useTranslation();
  const { data, query } = useParentData();
  const q = query.trim().toLowerCase();
  const children = q ? data.children.filter((c) => c.name.toLowerCase().includes(q)) : data.children;
  const next = [...data.appointments].filter((a) => new Date(a.at) >= new Date()).sort((a, b) => a.at.localeCompare(b.at))[0];
  const unread = data.notifications.filter((x) => x.unread).length;

  return (
    <div className="overflow-x-clip">
      {/* Hero: big type on soft shapes, the team illustration standing on the page */}
      <section className="relative px-4 pb-16 pt-10 sm:px-14 lg:min-h-[540px] lg:pb-36">
        <div aria-hidden="true" className="absolute inset-0 overflow-hidden">
          <Blob shape="a" fill="#E3F4FA" size={640} className="-start-40 -top-28 animate-morph" />
          <Blob shape="b" fill="#FDF5E5" size={620} className="-end-32 top-4 animate-morph-rev" />
          <Blob shape="c" fill="#FBE4EA" size={520} className="end-1/4 -bottom-64 animate-morph" />
        </div>
        <div className="relative z-10 max-w-xl lg:max-w-[46%]">
          <Reveal><p className="text-label font-extrabold uppercase tracking-[0.14em] text-cerulean-ink rtl:tracking-normal">{t("parent.roleLabel")}</p></Reveal>
          <Reveal delay={80}><h1 className={`disp mt-3 ${data.guardianName.length > 16 ? "text-[2.25rem] sm:text-[3.25rem]" : "text-[2.75rem] sm:text-[4.5rem]"}`}>{t("parent.greetingPrefix")} <em className="not-italic text-cerulean-ink"><bdi>{data.guardianName}</bdi></em></h1></Reveal>
          <Reveal delay={160}><p className="mt-4 max-w-lg text-xl text-navy/85">{t("parent.welcomeText")}</p></Reveal>
          <Reveal delay={240} className="mt-7">
            <a href="#children" className="inline-flex min-h-[54px] items-center rounded-full bg-leaf px-8 font-extrabold text-navy shadow-[0_5px_0_var(--color-leaf-ink)] transition hover:-translate-y-1 active:translate-y-0.5 active:shadow-none">{t("parent.seeChildren")}</a>
            {next && <a href={`${BASE}/appointments`} className="ms-6 inline-flex min-h-11 items-center font-extrabold underline decoration-marigold decoration-[3px] underline-offset-[6px]">{t("parent.upcoming")}</a>}
          </Reveal>
        </div>
        <img src={group} alt="" aria-hidden="true" width={1430} height={925}
          className="pointer-events-none relative z-0 mx-auto mt-8 w-full max-w-xl animate-bob lg:absolute lg:bottom-[-20px] lg:end-[3%] lg:mt-0 lg:w-[46%] lg:max-w-[720px]" />
      </section>

      {/* Key numbers: big figures on the page, separated by a coloured rule */}
      <section aria-label={t("parent.summary")} className="relative z-10 grid grid-cols-3 gap-0 px-4 pt-8 sm:px-14 lg:pt-16">
        {[
          { n: data.children.length, label: t("parent.myChildren"), c: "text-cerulean", b: "border-cerulean" },
          { n: data.pendingActions.length, label: t("parent.pendingActions"), c: "text-marigold", b: "border-marigold" },
          { n: unread, label: t("common.unread"), c: "text-leaf", b: "border-leaf" },
        ].map((s, i) => (
          <Reveal key={s.label} delay={i * 90} className={`${i ? `border-s-4 ps-3 sm:ps-7 ${s.b}` : ""}`}>
            <p className={`text-5xl font-extrabold leading-none sm:text-[5.25rem] ${s.c}`}><CountUp to={s.n} /></p>
            <p className="mt-1 text-caption font-bold sm:text-body">{s.label}</p>
          </Reveal>
        ))}
      </section>

      {/* Children: one flowing row each, with the illustration beside the text */}
      <section id="children" tabIndex={-1} aria-labelledby="children-h" className="scroll-mt-4 px-4 pt-16 sm:px-14 lg:pt-20">
        <Reveal><h2 id="children-h" className="disp text-4xl sm:text-5xl"><span className={mark}>{t("parent.myChildren")}</span></h2></Reveal>
        {data.children.length === 0 ? <EmptyState title={t("parent.noChildren")} />
          : children.length === 0 ? <EmptyState title={t("parent.noSearchResults")} />
          : (
            <ul>
              {children.map((c, i) => (
                <li key={c.id}>
                  <Reveal>
                    <Link to={`${BASE}/children/${c.id}`} className={`group flex flex-col items-center gap-6 border-b border-line py-8 text-center sm:text-start ${i % 2 ? "sm:flex-row-reverse" : "sm:flex-row"}`}>
                      <span aria-hidden="true" className="relative size-36 shrink-0">
                        <span className={`absolute inset-0 rounded-full ${PIC_BG[i % 3]} animate-morph`} />
                        <img src={student} alt="" className="relative size-full rounded-full object-cover transition group-hover:scale-105" />
                      </span>
                      <span className="min-w-0 flex-1">
                        <span className="disp block text-3xl !leading-snug"><bdi>{c.name}</bdi></span>
                        <span className="block text-muted"><bdi>{c.grade}</bdi> · <bdi>{c.school}</bdi></span>
                        <span className="mt-2 block"><StatusBadge status={c.status} /></span>
                        <span className="mx-auto mt-3 block max-w-lg sm:mx-0"><ProgressBar completed={c.actionsCompleted} total={c.actionsTotal} label={t("common.progress")} /></span>
                        <span className="mt-1 block text-caption text-muted">{t("common.lastUpdate")} : {formatDate(c.updatedAt)}</span>
                        <span className={`block text-label font-bold ${c.roadmap === "approved" ? "text-leaf-ink" : "text-muted"}`}>
                          {c.roadmap === "approved" ? t("parent.roadmapApproved") : t("parent.roadmapNone")}</span>
                      </span>
                    </Link>
                  </Reveal>
                </li>
              ))}
            </ul>
          )}
      </section>

      {/* Next appointment: dark curved band with the route line and a character */}
      <section className={`relative rounded-ss-[110px] rounded-ee-[110px] bg-navy px-6 text-white sm:px-14 ${next ? "mt-20 pb-56 pt-16 lg:mt-24 lg:pb-16" : "mt-14 rounded-ss-[56px] rounded-ee-[56px] py-10"}`}>
        {next && <svg aria-hidden="true" viewBox="0 0 320 120" fill="none" className="absolute end-[26%] top-14 hidden w-96 lg:block">
          <path d="M6 108C60 108 70 40 130 40s40 56 100 56 52-72 84-84" stroke="rgba(255,255,255,.55)" strokeWidth="3" strokeDasharray="3 9" strokeLinecap="round" />
          <g transform="translate(300 0)"><path d="M12 22s9-8 9-14a9 9 0 1 0-18 0c0 6 9 14 9 14z" fill="#F1AA28" /><circle cx="12" cy="8" r="3" fill="#19273C" /></g>
        </svg>}
        <Reveal className="relative z-10 max-w-xl">
          <h2 className="text-label font-extrabold uppercase tracking-[0.1em] text-[#7fd3f2] rtl:tracking-normal">{t("parent.upcoming")}</h2>
          {!next ? <p className="mt-3 text-lg text-white/85">{t("parent.noAppointments")}</p> : (
            <>
              <p className="disp mt-2 text-4xl sm:text-6xl"><bdi>{formatDate(next.at)}</bdi> <span className="text-marigold">· <bdi>{formatTime(next.at)}</bdi></span></p>
              <p className="mt-3 text-lg text-white/90"><bdi>{next.childName}</bdi> — <bdi>{next.professionalName}</bdi> · {t(`staff.${next.professionalCategory}`)}</p>
              <p className="text-lg text-white/90"><bdi>{next.location}</bdi> · {next.status === "confirmed" ? t("parent.confirmed") : t("parent.requested")}</p>
            </>
          )}
        </Reveal>
        {next && <img src={FIGURE.staff} alt="" aria-hidden="true" className="pointer-events-none absolute bottom-0 start-1/2 h-60 w-auto -translate-x-1/2 rtl:translate-x-1/2 lg:end-[6%] lg:start-auto lg:h-[380px] lg:translate-x-0 rtl:lg:translate-x-0" />}
      </section>

      {/* Pending actions and notifications: plain lists */}
      <section className="grid gap-14 px-4 py-16 sm:px-14 lg:grid-cols-2 lg:gap-20">
        <Reveal>
          <h2 className="disp text-3xl sm:text-4xl"><span className={mark}>{t("parent.pendingActions")}</span></h2>
          {data.pendingActions.length === 0 ? <p className="mt-4 text-muted">{t("parent.noPending")}</p> : (
            <ul className="mt-3">
              {data.pendingActions.map((p, i) => (
                <li key={p.id}>
                  <Link to={PENDING_TARGET[p.kind](p)} className="flex min-h-12 items-start gap-3 border-b border-line py-3 hover:bg-cerulean-tint/50">
                    <span aria-hidden="true" className={`mt-2 size-3 shrink-0 rounded-full ${i % 2 ? "bg-marigold" : "bg-cerulean"}`} />
                    <span className="flex-1">{t(`pendingKind.${p.kind}`, { child: p.childName })}</span>
                    <span className={`shrink-0 text-caption font-extrabold ${isUrgent(p.due) ? "text-marigold-ink" : "text-muted"}`}>{relativeDay(p.due)}</span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </Reveal>
        <Reveal delay={120}>
          <div className="flex items-baseline justify-between gap-3">
            <h2 className="disp text-3xl sm:text-4xl">{t("common.notifications")}</h2>
            <Link to={`${BASE}/notifications`} className="inline-flex min-h-11 items-center text-label font-bold text-cerulean-ink underline">{t("common.viewAll")}</Link>
          </div>
          {data.notifications.length === 0 ? <p className="mt-4 text-muted">{t("common.noNotifications")}</p> : (
            <ul className="mt-3">
              {data.notifications.map((n, i) => (
                <li key={n.id} className="flex gap-3 border-b border-line py-3">
                  <span aria-hidden="true" className={`mt-2 size-3 shrink-0 rounded-full ${n.unread ? DOT[i % 3] : "bg-line"}`} />
                  <span className="flex-1">{n.unread && <span className="sr-only">{t("common.unread")} · </span>}{t(`notifKind.${n.kind}`, { child: n.childName })}
                    <span className="block text-caption text-muted">{relativeDay(n.at)}</span></span>
                </li>
              ))}
            </ul>
          )}
        </Reveal>
        <Reveal className="lg:col-span-2">
          <h2 className="disp text-2xl sm:text-3xl">{t("parent.recent")}</h2>
          {data.activity.length === 0 ? <p className="mt-4 text-muted">{t("parent.noActivity")}</p> : (
            <ul className="mt-2">
              {data.activity.map((a) => (
                <li key={a.id} className="flex items-baseline justify-between gap-3 border-b border-line py-3">
                  <span>{t(`activityKind.${a.kind}`, { child: a.childName })}</span>
                  <span className="shrink-0 text-caption text-muted">{relativeDay(a.at)}</span>
                </li>
              ))}
            </ul>
          )}
        </Reveal>
      </section>
    </div>
  );
}
