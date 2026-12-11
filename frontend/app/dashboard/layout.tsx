import { DashboardShell } from "@/components/layouts/dashboard-shell";

export default function Layout({ children }: { children: React.ReactNode }) {
  return <DashboardShell>{children}</DashboardShell>;
}
