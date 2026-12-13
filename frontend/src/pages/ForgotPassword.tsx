import { useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { Alert } from "../ui/States";
import { Button } from "../ui/Button";
import { TextField } from "../ui/Fields";
import { LogoTile } from "../ui/LogoTile";
import { LanguageSelect } from "../ui/TopBar";

/** No reset service exists yet: submitting says so honestly and sends nothing. */
export function ForgotPassword() {
  const { t } = useTranslation();
  const [email, setEmail] = useState("");
  const [sent, setSent] = useState(false);
  function onSubmit(e: FormEvent) { e.preventDefault(); setSent(true); }
  return (
    <div className="min-h-screen">
    <div className="relative flex items-center justify-between overflow-hidden rounded-b-3xl bg-cerulean p-4 pb-10 sm:p-6 sm:pb-12">
      <div aria-hidden="true" className="pointer-events-none absolute inset-x-0 bottom-0 h-8">
        <span className="absolute -bottom-5 end-8 size-12 rounded-full bg-white/40" />
        <span className="absolute bottom-1 end-24 size-5 rounded-full bg-marigold" />
        <span className="absolute -bottom-4 end-36 size-10 rounded-full bg-raspberry" />
        <span className="absolute bottom-2 end-48 size-4 rounded-md bg-leaf" />
      </div>
      <span className="relative"><LogoTile size={56} /></span><span className="relative"><LanguageSelect /></span>
    </div>
    <main className="mx-auto flex max-w-md flex-col px-4 py-8">
      <h1 className="text-display font-extrabold">{t("forgot.title")}</h1>
      <p className="mt-1 text-muted">{t("forgot.text")}</p>
      <form onSubmit={onSubmit} className="mt-6 space-y-4">
        <TextField label={t("login.email")} type="email" autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} />
        <Button type="submit" className="w-full">{t("forgot.send")}</Button>
      </form>
      {sent && <div role="status" className="mt-4"><Alert tone="warning">{t("forgot.unavailable")}</Alert></div>}
      <Link to="/login" className="mt-6 inline-flex min-h-11 items-center text-label font-semibold text-cerulean-ink underline">{t("forgot.back")}</Link>
    </main>
    </div>
  );
}
