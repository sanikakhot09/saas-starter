"use client";

import {
  Activity, ChevronLeft, ChevronRight, KeyRound, LayoutDashboard, LogOut, Menu,
  Palette, ShieldCheck, Users, UserRound, LaptopMinimal,
} from "lucide-react";
import Image from "next/image";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useState } from "react";
import { AuthGate } from "@/components/auth/auth-gate";
import { UserAvatar } from "@/components/common/user-avatar";
import { assetUrl } from "@/lib/assets";
import { useAuth } from "@/providers/auth-provider";
import { useTheme } from "@/providers/theme-provider";

const navigation = [
  { href: "/dashboard", label: "Overview", icon: LayoutDashboard, admin: true },
  { href: "/dashboard/users", label: "User management", icon: Users, admin: true },
  { href: "/dashboard/roles", label: "Role management", icon: KeyRound, admin: true },
  { href: "/dashboard/profile", label: "My profile", icon: UserRound },
  { href: "/dashboard/sessions", label: "Active sessions", icon: LaptopMinimal },
  { href: "/dashboard/settings/branding", label: "Branding", icon: Palette, admin: true },
  { href: "/dashboard/audit", label: "Audit activity", icon: Activity, admin: true },
];

export function DashboardShell({ children }: { children: React.ReactNode }) {
  const [collapsed, setCollapsed] = useState(false);
  const pathname = usePathname();
  const router = useRouter();
  const { user, signOut } = useAuth();
  const { branding } = useTheme();
  const logo = assetUrl(branding.app_logo);
  const isAdmin = user?.role === "ADMIN" || user?.role === "SUPER_ADMIN";
  const adminRoute = pathname === "/dashboard" ||
    pathname.startsWith("/dashboard/users") ||
    pathname.startsWith("/dashboard/roles") ||
    pathname.startsWith("/dashboard/settings/branding") ||
    pathname.startsWith("/dashboard/audit");

  return (
    <AuthGate roles={adminRoute ? ["ADMIN", "SUPER_ADMIN"] : undefined}>
      <div className="min-h-screen bg-base-200/50">
        <aside className={`fixed inset-y-0 left-0 z-30 hidden border-r border-base-300 bg-base-100 transition-all lg:flex lg:flex-col ${collapsed ? "w-20" : "w-64"}`}>
          <div className="flex h-[76px] items-center gap-3 border-b border-base-200 px-5">
            {logo ? <Image unoptimized src={logo} alt="" width={36} height={36} className="size-9 shrink-0 rounded-xl object-contain" /> : <span className="grid size-9 shrink-0 place-items-center rounded-xl bg-primary text-primary-content"><ShieldCheck size={19} /></span>}
            {!collapsed && <span className="truncate font-semibold">{branding.app_name}</span>}
          </div>
          <nav className="flex-1 space-y-1 px-3 py-5">
            {!collapsed && <p className="px-3 pb-2 text-[10px] font-bold uppercase tracking-[.18em] text-base-content/40">Workspace</p>}
            {navigation.filter((item) => !item.admin || isAdmin).map(({ href, label, icon: Icon }) => {
              const active = pathname === href || (href !== "/dashboard" && pathname.startsWith(`${href}/`));
              return <Link key={href} href={href} title={collapsed ? label : undefined} className={`flex h-11 items-center gap-3 rounded-xl px-3 text-sm transition ${active ? "bg-primary/10 font-semibold text-primary" : "text-base-content/65 hover:bg-base-200 hover:text-base-content"}`}>
                <Icon size={18} />{!collapsed && <span>{label}</span>}
              </Link>;
            })}
          </nav>
          <div className="border-t border-base-200 p-3">
            <button onClick={() => setCollapsed(!collapsed)} className="btn btn-ghost btn-sm w-full justify-start gap-3 text-base-content/60">
              {collapsed ? <ChevronRight size={17} /> : <><ChevronLeft size={17} />Collapse menu</>}
            </button>
          </div>
        </aside>
        <div className={`transition-all ${collapsed ? "lg:pl-20" : "lg:pl-64"}`}>
          <header className="sticky top-0 z-20 flex h-[76px] items-center justify-between border-b border-base-300 bg-base-100/90 px-5 backdrop-blur md:px-8">
            <div className="flex items-center gap-3">
              <span className="grid size-9 place-items-center rounded-xl bg-primary/10 text-primary lg:hidden"><ShieldCheck size={19} /></span>
              <div className="dropdown dropdown-bottom lg:hidden">
                <button tabIndex={0} aria-label="Open navigation" className="btn btn-ghost btn-square btn-sm"><Menu size={18} /></button>
                <ul tabIndex={0} className="menu dropdown-content z-30 mt-3 w-56 rounded-box border border-base-300 bg-base-100 p-2 shadow-xl">
                  {navigation.filter((item) => !item.admin || isAdmin).map(({ href, label, icon: Icon }) => <li key={href}><Link href={href}><Icon size={16} />{label}</Link></li>)}
                </ul>
              </div>
              <div><p className="text-xs text-base-content/50">Workspace / <span className="text-base-content">{pathname.split("/").filter(Boolean).slice(1).join(" / ") || "overview"}</span></p><p className="mt-0.5 text-sm font-semibold">{branding.app_name}</p></div>
            </div>
            <div className="flex items-center gap-2">
              <div className="dropdown dropdown-end">
                <button tabIndex={0} className="btn btn-ghost btn-sm gap-2">
                  <UserAvatar
                    fullName={user?.full_name}
                    email={user?.email}
                    avatarUrl={user?.avatar_url}
                    size="sm"
                  />
                  <span className="hidden text-left sm:block"><span className="block text-xs font-semibold">{user?.full_name}</span><span className="block text-[10px] text-base-content/50">{user?.role.replace("_", " ")}</span></span>
                </button>
                <ul tabIndex={0} className="menu dropdown-content z-30 mt-3 w-52 rounded-box border border-base-300 bg-base-100 p-2 shadow-xl">
                  <li><Link href="/dashboard/profile"><UserRound size={16} />Profile</Link></li>
                  <li><button onClick={async () => { await signOut(); router.replace("/auth/login"); }}><LogOut size={16} />Sign out</button></li>
                </ul>
              </div>
            </div>
          </header>
          <main className="mx-auto max-w-[1500px] px-4 py-8 md:px-8">{children}</main>
          <footer className="px-8 pb-6 text-center text-xs text-base-content/40">{branding.footer_text}</footer>
        </div>
      </div>
    </AuthGate>
  );
}
