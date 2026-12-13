import type { ReactNode } from "react";

export interface Column<T> { key: string; header: string; cell: (row: T) => ReactNode; primary?: boolean }

/**
 * Responsive table: a real <table> from md up, a stack of labelled cards below.
 * Avoids horizontal scrolling on phones. Pagination/sorting will be added when real data exists.
 */
export function DataTable<T>({ columns, rows, rowKey, caption }:
  { columns: Column<T>[]; rows: T[]; rowKey: (r: T) => string; caption: string }) {
  const primary = columns.find((c) => c.primary) ?? columns[0];
  return (
    <>
      <table className="hidden w-full text-start md:table">
        <caption className="sr-only">{caption}</caption>
        <thead>
          <tr className="border-b border-line text-caption uppercase tracking-wide text-muted">
            {columns.map((c) => <th key={c.key} scope="col" className="px-3 py-2 text-start font-semibold">{c.header}</th>)}
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={rowKey(r)} className="border-b border-line last:border-0">
              {columns.map((c) => <td key={c.key} className="px-3 py-3 align-middle">{c.cell(r)}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
      <ul aria-label={caption} className="space-y-3 md:hidden">
        {rows.map((r) => (
          <li key={rowKey(r)} className="rounded-3xl border border-line bg-surface p-5 shadow-card">
            <div className="font-semibold">{primary.cell(r)}</div>
            <dl className="mt-2 space-y-1 text-label">
              {columns.filter((c) => c !== primary).map((c) => (
                <div key={c.key} className="flex justify-between gap-3">
                  <dt className="text-muted">{c.header}</dt><dd className="text-end">{c.cell(r)}</dd>
                </div>
              ))}
            </dl>
          </li>
        ))}
      </ul>
    </>
  );
}
