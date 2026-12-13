/** DEV-ONLY design system gallery. Not part of the product; mounted only when import.meta.env.DEV. */
import { Bell, Users } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { demoStudents } from "../mock/demoStudents";
import { Avatar } from "../ui/Avatar";
import { Button } from "../ui/Button";
import { Card, CardHeader } from "../ui/Card";
import { DataTable } from "../ui/DataTable";
import { ConfirmDialog } from "../ui/Dialog";
import { SelectField, TextareaField, TextField } from "../ui/Fields";
import { ProgressBar } from "../ui/ProgressBar";
import { Alert, EmptyState, ErrorState, LoadingState } from "../ui/States";
import { StatCard } from "../ui/StatCard";
import { StatusBadge } from "../ui/StatusBadge";
import { StudentCard } from "../ui/StudentCard";
import { Tabs } from "../ui/Tabs";
import { LanguageSelect } from "../ui/TopBar";

const FR = "Bonjour ! Voici un aperçu de la situation de vos enfants et des actions en attente.";
const AR = "مرحبًا! إليكم نظرة عامة على وضع أبنائكم والإجراءات المنتظرة.";

function TypeSample({ family, title }: { family: string; title: string }) {
  return (
    <div className="rounded-lg border border-line bg-surface p-4" style={{ fontFamily: family }}>
      <p className="mb-2 text-caption text-muted" style={{ fontFamily: "system-ui" }}>{title}</p>
      <p className="text-display font-bold">Bonjour Hiba</p>
      <p className="mt-1 text-body">{FR}</p>
      <p className="mt-3 text-display font-bold" dir="rtl" lang="ar">أثر — كل تلميذ مهم</p>
      <p className="mt-1 text-body" dir="rtl" lang="ar">{AR}</p>
      <p className="mt-3 text-label font-semibold">Label 600 · <span className="font-normal">Regular 400</span> · <span className="font-bold">Bold 700</span></p>
      <p className="mt-1 text-caption" dir="rtl" lang="ar">١٢٣ · 123 · الأحد ١٣ ديسمبر ٢٠٢٦</p>
    </div>
  );
}

export function DesignGallery() {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  return (
    <div className="mx-auto max-w-6xl space-y-8 p-6">
      <header className="flex items-center justify-between">
        <h1 className="text-display font-bold">ATHAR · design system (dev)</h1>
        <LanguageSelect />
      </header>
      <Alert tone="warning">{t("common.demoData")} · page de développement, absente du produit.</Alert>

      <section aria-labelledby="ty" className="space-y-3">
        <h2 id="ty" className="text-h2 font-semibold">Typography trial · Readex Pro vs system fallback</h2>
        <div className="grid gap-4 md:grid-cols-2">
          <TypeSample family='"Readex Pro"' title="Readex Pro (candidate)" />
          <TypeSample family='ui-sans-serif, system-ui, "Segoe UI", sans-serif' title="System fallback (reference)" />
        </div>
      </section>

      <section aria-labelledby="co" className="space-y-3">
        <h2 id="co" className="text-h2 font-semibold">Palette</h2>
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
          {[["navy", "#19273C"], ["cerulean", "#19A5D8"], ["marigold", "#F1AA28"], ["raspberry", "#DE1B54"], ["leaf", "#68AF45"]].map(([n, h]) => (
            <div key={n} className="overflow-hidden rounded-lg border border-line bg-surface">
              <div className="h-14" style={{ background: h }} /><p className="p-2 text-caption">{n} {h}</p>
            </div>
          ))}
        </div>
      </section>

      <section aria-labelledby="ui" className="space-y-4">
        <h2 id="ui" className="text-h2 font-semibold">Components</h2>
        <div className="flex flex-wrap gap-2">
          <Button>Primary</Button><Button variant="secondary">Secondary</Button>
          <Button variant="danger">Danger</Button><Button variant="ghost">Ghost</Button><Button disabled>Disabled</Button>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <StatusBadge status="stable" /><StatusBadge status="attention" /><StatusBadge status="in_support" />
          <StatusBadge status="waiting_parent" /><Avatar name="Élève Démo" /><Avatar name="تلميذ تجريبي" />
        </div>
        <div className="grid gap-3 sm:grid-cols-3">
          <StatCard label="Élèves (démo)" value={24} Icon={Users} />
          <StatCard label="Alertes (démo)" value={2} Icon={Bell} />
          <StatCard label="Valeur inconnue" value={null} />
        </div>
        <div className="grid gap-3 md:grid-cols-3">{demoStudents.map((s) => <StudentCard key={s.id} s={s} onOpen={() => {}} />)}</div>
        <Card><CardHeader title="Progress" /><div className="space-y-3">
          <ProgressBar completed={4} total={5} label={t("common.progress")} />
          <ProgressBar completed={0} total={0} label={t("common.progress")} /></div></Card>
        <Card>
          <CardHeader title="Forms" />
          <div className="grid gap-4 md:grid-cols-2">
            <TextField label="Nom" hint="Tel qu'il figure à l'école." />
            <TextField label="E-mail" error="Adresse e-mail invalide." defaultValue="abc" />
            <SelectField label="Catégorie"><option>Scolaire</option><option>Comportement</option></SelectField>
            <TextareaField label="Description" />
          </div>
        </Card>
        <Tabs label="Exemple" tabs={[
          { id: "a", label: t("nav.home"), content: <p>Contenu 1</p> },
          { id: "b", label: t("nav.documents"), content: <p>Contenu 2</p> },
          { id: "c", label: t("nav.history"), content: <p>Contenu 3</p> },
        ]} />
        <Card>
          <DataTable caption="Élèves (démo)" rowKey={(r) => r.id} rows={demoStudents} columns={[
            { key: "n", header: "Nom", primary: true, cell: (r) => r.name },
            { key: "g", header: "Classe", cell: (r) => r.grade },
            { key: "s", header: "Situation", cell: (r) => <StatusBadge status={r.status} /> },
          ]} />
        </Card>
        <div className="grid gap-3 md:grid-cols-3">
          <LoadingState /><EmptyState description="Les éléments apparaîtront ici." /><ErrorState onRetry={() => {}} />
        </div>
        <Button variant="secondary" onClick={() => setOpen(true)}>Ouvrir la confirmation</Button>
        <ConfirmDialog open={open} title="Confirmer l'action" message="Ceci est une démonstration." confirmLabel={t("common.confirm")}
          onConfirm={() => setOpen(false)} onClose={() => setOpen(false)} />
      </section>
    </div>
  );
}
