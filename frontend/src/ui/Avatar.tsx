import student from "../assets/illustrations/student.webp";
import parent from "../assets/illustrations/parent.webp";
import teacher from "../assets/illustrations/teacher.webp";
import staff from "../assets/illustrations/staff.webp";

/**
 * Role avatars use the team's illustrated characters (not photographs of real people). They depend on the ROLE,
 * not on the individual, so two students share the same illustration: a distinct avatar per person would need more
 * illustrations. Without a role (or for roles with no illustration yet, e.g. administrators) initials are shown.
 */
export type AvatarRole = "student" | "parent" | "teacher" | "staff";

const ART: Record<AvatarRole, { src: string; bg: string }> = {
  student: { src: student, bg: "bg-cerulean" },
  parent: { src: parent, bg: "bg-marigold" },
  teacher: { src: teacher, bg: "bg-leaf" },
  staff: { src: staff, bg: "bg-raspberry" },
};

/** Supervisor, medical staff and social counsellors share the "staff" illustration; teachers have their own. */
export function roleForStaff(category: "teacher" | "supervisor" | "medical" | "social_counselor"): AvatarRole {
  return category === "teacher" ? "teacher" : "staff";
}

export function initialsOf(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return "?";
  const first = Array.from(parts[0])[0] ?? "";
  const last = parts.length > 1 ? Array.from(parts[parts.length - 1])[0] ?? "" : "";
  return (first + last).toUpperCase();
}

const SIZE = { sm: "size-9 text-caption", md: "size-14 text-label", lg: "size-20 text-h3" } as const;

export function Avatar({ name, size = "md", role }: { name: string; size?: keyof typeof SIZE; role?: AvatarRole }) {
  if (role) {
    const a = ART[role];
    return (
      <span aria-hidden="true" data-avatar-role={role} className={`inline-flex shrink-0 overflow-hidden rounded-full ${a.bg} ${SIZE[size]}`}>
        <img src={a.src} alt="" width={96} height={96} loading="lazy" className="size-full object-cover" />
      </span>
    );
  }
  return (
    <span aria-hidden="true" className={`inline-flex shrink-0 items-center justify-center rounded-full bg-cerulean-tint font-semibold text-cerulean-ink ${SIZE[size]}`}>
      {initialsOf(name)}
    </span>
  );
}
