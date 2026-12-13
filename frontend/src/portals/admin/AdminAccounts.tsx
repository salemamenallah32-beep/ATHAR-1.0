import { useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { ROLE_ORDER, avatarForRole } from "../../api/adminData";
import { currentUserId, type UserOut } from "../../api/httpClient";
import { relativeDay } from "../../i18n";
import { Avatar } from "../../ui/Avatar";
import { Button } from "../../ui/Button";
import { ConfirmDialog } from "../../ui/Dialog";
import { SelectField } from "../../ui/Fields";
import { Alert, EmptyState } from "../../ui/States";
import { useAdminData } from "./context";

const PAGE = 25;
const mark = "bg-[linear-gradient(transparent_55%,var(--color-marigold)_55%)] px-1";

/** Accounts list: search (header) + role filter, suspend / reactivate with confirmation. No account creation yet. */
export function AdminAccounts() {
  const { t } = useTranslation();
  const { data, query, setUserActive } = useAdminData();
  const [role, setRole] = useState("");
  const [shown, setShown] = useState(PAGE);
  const [target, setTarget] = useState<UserOut | null>(null);
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState<{ ok: boolean; text: string } | null>(null);
  const me = currentUserId();
  const roleName = (r: string) => ((ROLE_ORDER as readonly string[]).includes(r) ? t(`role.${r}`) : r);

  const roles = useMemo(() => [...new Set(data.users.map((u) => u.role))], [data.users]);
  const q = query.trim().toLowerCase();
  const rows = data.users.filter((u) => (!role || u.role === role)
    && (!q || u.display_name.toLowerCase().includes(q) || u.email.toLowerCase().includes(q) || u.id.toLowerCase().includes(q)));

  async function confirm() {
    if (!target) return;
    setBusy(true); setNote(null);
    try { await setUserActive(target.id, !target.active); setNote({ ok: true, text: t("admin.accounts.updated") }); }
    catch (e) { setNote({ ok: false, text: e instanceof Error ? e.message : t("common.errorGeneric") }); }
    finally { setBusy(false); setTarget(null); }
  }

  return (
    <div className="px-4 pb-16 pt-10 sm:px-14">
      <h1 className="disp text-4xl sm:text-6xl"><span className={mark}>{t("admin.accounts.title")}</span></h1>
      <p className="mt-4 max-w-2xl text-lg text-navy/85">{t("admin.accounts.subtitle")}</p>

      <div className="mt-6 max-w-xs">
        <SelectField label={t("admin.accounts.roleFilter")} value={role} onChange={(e) => { setRole(e.target.value); setShown(PAGE); }}>
          <option value="">{t("admin.accounts.allRoles")}</option>
          {roles.map((r) => <option key={r} value={r}>{roleName(r)}</option>)}
        </SelectField>
      </div>

      <div role="status" aria-live="polite" className="mt-4">
        {note && <Alert tone={note.ok ? "info" : "warning"} compact>{note.text}</Alert>}
      </div>

      {rows.length === 0 ? <EmptyState title={t("admin.accounts.noResults")} /> : (
        <>
          <ul className="mt-2">
            {rows.slice(0, shown).map((u) => {
              const self = u.id === me;
              return (
                <li key={u.id} className="flex flex-wrap items-center gap-4 border-b border-line py-4">
                  <Avatar name={u.display_name} role={avatarForRole(u.role)} size="md" />
                  <div className="min-w-0 flex-1">
                    <p className="font-extrabold"><bdi>{u.display_name}</bdi>{self && <span className="ms-2 text-caption font-semibold text-muted">{t("admin.accounts.you")}</span>}</p>
                    <p className="text-label text-muted"><bdi>{u.email}</bdi> · {roleName(u.role)}</p>
                    <p className="text-caption text-muted">{t("admin.accounts.lastLogin")} : {u.last_login_at ? relativeDay(u.last_login_at) : t("admin.accounts.never")}</p>
                  </div>
                  <span className={`inline-flex items-center gap-2 text-label font-bold ${u.active ? "text-leaf-ink" : "text-marigold-ink"}`}>
                    <span aria-hidden="true" className={`size-3 rounded-full ${u.active ? "bg-leaf" : "bg-marigold"}`} />
                    {u.active ? t("admin.accounts.active") : t("admin.accounts.suspended")}
                  </span>
                  <Button variant={u.active ? "secondary" : "ghost"} disabled={self || busy} title={self ? t("admin.accounts.cannotSelf") : undefined}
                    aria-label={`${u.active ? t("admin.accounts.suspend") : t("admin.accounts.reactivate")} ${u.display_name}`}
                    onClick={() => setTarget(u)}>
                    {u.active ? t("admin.accounts.suspend") : t("admin.accounts.reactivate")}
                  </Button>
                </li>
              );
            })}
          </ul>
          <p className="mt-4 text-caption text-muted">{t("admin.accounts.count", { shown: Math.min(shown, rows.length), total: rows.length })}</p>
          {rows.length > shown && <Button variant="secondary" className="mt-3" onClick={() => setShown((n) => n + PAGE)}>{t("admin.accounts.showMore")}</Button>}
        </>
      )}

      <ConfirmDialog open={!!target} danger={!!target?.active} onClose={() => setTarget(null)} onConfirm={confirm}
        title={target?.active ? t("admin.accounts.confirmSuspendTitle") : t("admin.accounts.confirmReactivateTitle")}
        message={target ? t(target.active ? "admin.accounts.confirmSuspend" : "admin.accounts.confirmReactivate", { name: target.display_name }) : ""}
        confirmLabel={target?.active ? t("admin.accounts.suspend") : t("admin.accounts.reactivate")} />
    </div>
  );
}
