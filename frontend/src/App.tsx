import { Navigate, Route, Routes } from "react-router-dom";
import { DesignGallery } from "./dev/DesignGallery";
import { LayoutPreview } from "./dev/LayoutPreview";
import { ForgotPassword } from "./pages/ForgotPassword";
import { Login } from "./pages/Login";
import { AdminPortal } from "./portals/admin/AdminPortal";
import { ParentPortal } from "./portals/parent/ParentPortal";
import { StaffPortal } from "./portals/staff/StaffPortal";

/**
 * Every area is a portal in the v2 fluid style, reached only through the login (the backend decides the role).
 * The old demo shell (manual persona switcher, /pro/cases, /admin/registrations, /parent) is no longer routed:
 * its files remain in pages/ and components/Shell.tsx as dead code, to be deleted once the team agrees.
 */
export default function App() {
  return (
    <Routes>
      <Route path="login" element={<Login />} />
      <Route path="forgot-password" element={<ForgotPassword />} />
      <Route path="portal/parent/*" element={<ParentPortal />} />
      <Route path="portal/staff/*" element={<StaffPortal />} />
      <Route path="portal/admin/*" element={<AdminPortal />} />
      {/* Dev-only previews of the design system (absent from production builds) */}
      {import.meta.env.DEV && <Route path="dev/design" element={<DesignGallery />} />}
      {import.meta.env.DEV && <Route path="dev/layout/*" element={<LayoutPreview />} />}
      <Route path="*" element={<Navigate to="/login" replace />} />
    </Routes>
  );
}
