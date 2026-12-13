import student from "../assets/illustrations/full-student.webp";
import parent from "../assets/illustrations/full-parent.webp";
import teacher from "../assets/illustrations/full-teacher.webp";
import staff from "../assets/illustrations/full-staff.webp";
import type { AvatarRole } from "./Avatar";

/** Full-body illustrated characters, one per role (decorative). */
export const FIGURE: Record<AvatarRole, string> = { student, parent, teacher, staff };
