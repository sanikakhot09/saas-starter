
 "use client";
import { useQuery } from "@tanstack/react-query";
import { Activity, ArrowUpRight, Palette, UsersRound } from "lucide-react";
import Link from "next/link";
import { apiRequest } from "@/lib/api/client";
import { useAuth } from "@/providers/auth-provider";

type Overview = {
  total_users: number;
  active_sessions: number;
  app_name: string;
  active_theme: string;
};

export default function DashboardPage() {
  const { user } = useAuth();
  const { data, isLoading, error } = useQuery({
    queryKey: ["dashboard-overview"],
    queryFn: () => apiRequest<Overview>("/dashboard/overview"),
  });

  return (
    <div className="space-y-8">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div><p className="text-sm text-base-content/50">Your workspace at a glance</p><h1 className="mt-1 text-3xl font-semibold tracking-tight">Good to see you, {user?.full_name.split(" ")[0]}.</h1><p className="mt-2 text-sm text-base-content/55">Here’s what’s happening across your team today.</p></div>
        <span className="badge badge-outline h-8 gap-2 px-3 text-xs"><span className="size-2 rounded-full bg-success" />All systems operational</span>
      </div>
      {error && <div role="alert" className="alert alert-error">{error.message}</div>}
      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {[
          { title: "Total users", value: data?.total_users, icon: UsersRound, hint: "Across your workspace", tone: "text-primary bg-primary/10" },
          { title: "Active sessions", value: data?.active_sessions, icon: Activity, hint: "Your signed-in devices", tone: "text-success bg-success/10" },
          { title: "Workspace theme", value: data?.active_theme ?? "—", icon: Palette, hint: "Live across the app", tone: "text-secondary bg-secondary/10" },
          { title: "Your access", value: user?.role.replace("_", " "), icon: ArrowUpRight, hint: "Role-based permissions", tone: "text-warning bg-warning/10" },
        ].map(({ title, value, icon: Icon, hint, tone }) => (
          <article key={title} className="rounded-2xl border border-base-300 bg-base-100 p-5 shadow-sm">
            <div className="flex items-start justify-between"><span className="text-sm text-base-content/55">{title}</span><span className={`grid size-9 place-items-center rounded-xl ${tone}`}><Icon size={17} /></span></div>
            <p className="mt-4 text-2xl font-semibold capitalize">{isLoading ? <span className="loading loading-dots loading-sm" /> : value ?? "—"}</p><p className="mt-1 text-xs text-base-content/45">{hint}</p>
          </article>
        ))}
      </section>
      <section className="grid gap-5 xl:grid-cols-[1.4fr_.8fr]">
        <article className="rounded-2xl border border-base-300 bg-base-100 p-6">
          <div className="flex items-start justify-between"><div><h2 className="font-semibold">Your workspace is ready</h2><p className="mt-1 text-sm text-base-content/55">A few useful places to get started.</p></div><span className="badge badge-success badge-outline">Setup complete</span></div>
          <div className="mt-6 grid gap-3 sm:grid-cols-2">
            <Link href="/dashboard/profile" className="group rounded-xl border border-base-200 p-4 transition hover:border-primary/30 hover:bg-primary/5"><span className="text-xs font-semibold text-primary">01 / PROFILE</span><p className="mt-2 font-medium">Make it yours</p><p className="mt-1 text-xs leading-5 text-base-content/55">Add your name, photo, and preferences.</p><ArrowUpRight size={16} className="mt-3 text-base-content/40 transition group-hover:text-primary" /></Link>
            <Link href="/dashboard/sessions" className="group rounded-xl border border-base-200 p-4 transition hover:border-primary/30 hover:bg-primary/5"><span className="text-xs font-semibold text-primary">02 / SECURITY</span><p className="mt-2 font-medium">Review your devices</p><p className="mt-1 text-xs leading-5 text-base-content/55">Keep track of where you’re signed in.</p><ArrowUpRight size={16} className="mt-3 text-base-content/40 transition group-hover:text-primary" /></Link>
          </div>
        </article>
        <article className="rounded-2xl border border-base-300 bg-base-100 p-6">
          <div className="flex items-center gap-3"><span className="grid size-10 place-items-center rounded-xl bg-primary/10 text-primary"><Palette size={18} /></span><div><h2 className="font-semibold">Make it feel like yours</h2><p className="text-xs text-base-content/50">Personalize your experience</p></div></div>
          <p className="mt-5 text-sm leading-6 text-base-content/60">Choose a theme that suits your team, or set your personal display preference.</p>
          <Link href={user?.role === "MEMBER" ? "/dashboard/profile" : "/dashboard/settings/branding"} className="btn btn-primary btn-sm mt-5">Open settings <ArrowUpRight size={15} /></Link>
        </article>
      </section>
    </div>
  );
}