import i18n from "i18next";
import { initReactI18next } from "react-i18next";
import { ar } from "./ar";
import { fr } from "./fr";

export type Lang = "fr" | "ar";
export const DIRECTION: Record<Lang, "ltr" | "rtl"> = { fr: "ltr", ar: "rtl" };
const KEY = "athar.lang";

/** Keeps <html lang dir> in sync, because RTL must be set at the document level. */
export function applyDocumentLanguage(lang: Lang) {
  document.documentElement.lang = lang;
  document.documentElement.dir = DIRECTION[lang];
}

function initial(): Lang {
  try {
    const s = localStorage.getItem(KEY);
    if (s === "fr" || s === "ar") return s;
  } catch { /* storage unavailable */ }
  return "fr";
}

void i18n.use(initReactI18next).init({
  resources: { fr: { translation: fr }, ar: { translation: ar } },
  lng: initial(),
  fallbackLng: "fr",
  interpolation: { escapeValue: false }, // React already escapes
});

// "bidi" wraps inserted names in Unicode isolates (FSI..PDI) so a Latin name inside an Arabic sentence
// (or the reverse) cannot reorder the surrounding text or its punctuation. Used as {{name, bidi}}.
i18n.services.formatter?.add("bidi", (value: unknown) => `\u2068${String(value)}\u2069`);

i18n.on("languageChanged", (l) => {
  if (l === "fr" || l === "ar") {
    applyDocumentLanguage(l);
    try { localStorage.setItem(KEY, l); } catch { /* ignore */ }
  }
});
applyDocumentLanguage(i18n.language as Lang);

/** Dates and numbers keep Latin digits in Arabic (common in Tunisia); change here if the team prefers Arabic-Indic. */
export function formatDate(d: Date | string, opts: Intl.DateTimeFormatOptions = { dateStyle: "medium" }) {
  const locale = i18n.language === "ar" ? "ar-TN-u-nu-latn" : "fr-TN";
  // hourCycle h23: 24-hour clock ("14:00") in both languages; fr-TN would otherwise default to 12-hour.
  return new Intl.DateTimeFormat(locale, { hourCycle: "h23", ...opts }).format(typeof d === "string" ? new Date(d) : d);
}

/** Time only, locale-aware, 24-hour. Format date and time SEPARATELY so each can be isolated in RTL text. */
export function formatTime(d: Date | string) {
  return formatDate(d, { hour: "2-digit", minute: "2-digit" });
}

export default i18n;

/** "today" / "tomorrow" style label for near dates, otherwise a normal date. Locale-aware (FR/AR). */
export function relativeDay(iso: string, now: Date = new Date()): string {
  const startOf = (d: Date) => new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime();
  const days = Math.round((startOf(new Date(iso)) - startOf(now)) / 86_400_000);
  if (Math.abs(days) > 6) return formatDate(iso);
  const locale = i18n.language === "ar" ? "ar-TN-u-nu-latn" : "fr-TN";
  return new Intl.RelativeTimeFormat(locale, { numeric: "auto" }).format(days, "day");
}
