import { Eye, EyeOff } from "lucide-react";
import { useEffect, useState, type FormEvent } from "react";
import { Trans, useTranslation } from "react-i18next";
import { Link, useNavigate } from "react-router-dom";
import { authService, routeForRole } from "../session/authService";
import { Alert } from "../ui/States";
import { Button } from "../ui/Button";
import { TextField } from "../ui/Fields";
import logo from "../assets/brand/athar-logo-white.png";
import { Blob } from "../ui/Blobs";
import { FIGURE } from "../ui/figures";
import type { AvatarRole } from "../ui/Avatar";
import { LanguageSelect } from "../ui/TopBar";

const ROLES: AvatarRole[] = ["staff", "student", "parent", "teacher"];
const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export function Login() {
  const { t } = useTranslation();
  const nav = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [show, setShow] = useState(false);
  const [errors, setErrors] = useState<{ email?: string; password?: string }>({});
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<"unavailable" | "invalid" | null>(null);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    const next: typeof errors = {};
    if (!email.trim()) next.email = t("login.emailRequired");
    else if (!EMAIL.test(email.trim())) next.email = t("login.emailInvalid");
    if (!password) next.password = t("login.passwordRequired");
    setErrors(next); setNotice(null);
    if (Object.keys(next).length) return;
    setBusy(true);
    try {
      const r = await authService.login(email.trim(), password);
      if (r.status === "ok") nav(routeForRole(r.role), { replace: true });
      else setNotice(r.status);
    } finally { setBusy(false); }
  }

  const [i, setI] = useState(0);
  const [fade, setFade] = useState(true);
  useEffect(() => {
    if (typeof window.matchMedia !== "function" || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const id = setInterval(() => { setFade(false); setTimeout(() => { setI((v) => (v + 1) % ROLES.length); setFade(true); }, 400); }, 6000);
    return () => clearInterval(id);
  }, []);
  const hour = new Date().getHours();
  const greeting = hour < 12 ? t("login.greetMorning") : hour < 18 ? t("login.greetAfternoon") : t("login.greetEvening");
  // The app does not know the role before sign-in, so the characters just take turns: nobody is guessed.

  return (
    <div className="relative flex min-h-screen flex-col overflow-hidden bg-[#fffdf9] lg:flex-row">
      <header className="absolute end-4 top-4 z-30 lg:end-6 lg:top-6"><LanguageSelect /></header>
      <Blob shape="b" fill="#FDF5E5" size={640} className="-end-28 -top-20 animate-morph" />
      <Blob shape="a" fill="#E3F4FA" size={560} className="-bottom-52 end-[10%] animate-morph-rev" />

      <aside className="relative z-10 flex min-h-[470px] flex-col items-center overflow-hidden rounded-b-[70px] bg-navy px-5 pt-5 lg:min-h-screen lg:basis-1/2 lg:rounded-b-none lg:rounded-se-[140px] lg:px-10 lg:pt-9">
        <img src={logo} alt="ATHAR أثر" width={170} height={170} className="relative z-10 w-32 lg:w-44" />
        <p className="disp relative z-10 mt-2 hidden max-w-lg text-center text-4xl text-white lg:block">
          <Trans i18nKey="login.tagline" components={{ k1: <span className="text-marigold" />, k2: <span className="text-[#7fd3f2]" /> }} />
        </p>
        <div className="relative flex w-full flex-1 items-end justify-center pt-24 lg:pt-32">
          <span aria-hidden="true" className="absolute -bottom-24 size-[330px] rounded-full bg-cerulean animate-morph lg:size-[560px]" />
          <span aria-hidden="true" className="absolute bottom-14 end-[8%] size-14 rounded-full bg-marigold animate-morph-rev lg:size-28" />
          <div className="animate-talk absolute end-[3%] top-3 z-20 max-w-[170px] rounded-[30px] rounded-es-md bg-white px-4 py-3 text-navy shadow-pop transition-opacity duration-300 lg:max-w-[270px] lg:px-5 lg:py-4 rtl:rounded-es-[30px] rtl:rounded-ee-md" style={{ opacity: fade ? 1 : 0 }} role="status">
            <p className="disp text-lg lg:text-2xl">{greeting}</p>
            <p className="text-caption text-muted lg:text-label">{t("login.greetSub")}</p>
          </div>
          <img src={FIGURE[ROLES[i]]} alt="" aria-hidden="true" className="relative z-10 me-[26%] h-[300px] w-auto animate-nod transition-opacity duration-300 lg:me-[22%] lg:h-[470px]" style={{ opacity: fade ? 1 : 0 }} />
        </div>
      </aside>

      <main className="relative z-10 flex flex-1 flex-col">
                <div className="mx-auto flex w-full max-w-md flex-1 flex-col justify-center px-5 pb-10 pt-8 sm:px-6 lg:pt-0">
          <h1 className="disp text-4xl sm:text-6xl">{t("login.title")}</h1>
          <p className="mt-2 text-lg text-navy/85">{t("login.subtitle")}</p>

          <form onSubmit={onSubmit} noValidate className="mt-6 space-y-4">
            <TextField label={t("login.email")} type="email" autoComplete="username" inputMode="email"
              value={email} onChange={(e) => setEmail(e.target.value)} error={errors.email} />
            <div>
              <TextField label={t("login.password")} type={show ? "text" : "password"} autoComplete="current-password"
                value={password} onChange={(e) => setPassword(e.target.value)} error={errors.password} />
              <button type="button" onClick={() => setShow((s) => !s)} aria-pressed={show}
                className="mt-1 inline-flex min-h-11 items-center gap-2 text-label font-semibold text-cerulean-ink">
                {show ? <EyeOff size={16} aria-hidden="true" /> : <Eye size={16} aria-hidden="true" />}
                {show ? t("login.hide") : t("login.show")}
              </button>
            </div>

            {notice === "unavailable" && <div role="alert"><Alert tone="warning">{t("login.unavailable")}</Alert></div>}
            {notice === "invalid" && <div role="alert"><Alert tone="warning">{t("login.invalid")}</Alert></div>}

            <Button type="submit" disabled={busy} className="w-full">{busy ? t("login.submitting") : t("login.submit")}</Button>
            <p className="text-center">
              <Link to="/forgot-password" className="inline-flex min-h-11 items-center text-label font-semibold text-cerulean-ink underline">{t("login.forgot")}</Link>
            </p>
          </form>

          <p className="mt-6 text-caption text-muted">{t("login.noRegistration")}</p>

          {/* Visual demo, deliberately separate from authentication. Present in development builds only. */}
          {import.meta.env.DEV && (
            <div className="mt-8 rounded-2xl border border-dashed border-marigold bg-marigold-tint p-4 text-marigold-ink">
              <p className="font-semibold">{t("login.demoTitle")}</p>
              <p className="mt-1 text-label">{t("login.demoText")}</p>
              <Link to="/portal/parent" className="mt-2 inline-flex min-h-11 items-center text-label font-semibold underline">{t("login.demoLink")}</Link>
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
