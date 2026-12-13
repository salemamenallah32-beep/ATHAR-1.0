import type { SourceRef } from "../types/contracts";

const KIND_LABEL: Record<SourceRef["kind"], string> = {
  school_indicator: "School indicator", teacher_observation: "Teacher observation",
  parent_report: "Family report", survey_response: "Survey response",
  support_staff_report: "Support staff report", authorized_assessment: "Authorized assessment",
  system_rule: "System rule",
};

export function SourceList({ sources }: { sources: SourceRef[] }) {
  return (
    <ul className="mt-2 space-y-1 text-sm text-muted">
      {sources.map((s) => (
        <li key={s.ref_id}>
          <span className="font-medium text-navy">{KIND_LABEL[s.kind]}</span> · {s.description}
          {s.authorized && <span className="ms-2 text-xs font-semibold text-leaf-ink">(authorized source)</span>}
        </li>
      ))}
    </ul>
  );
}
