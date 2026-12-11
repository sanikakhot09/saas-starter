import { ArrowRight, Check, Command, Layers3, Palette, ShieldCheck, Sparkles, UsersRound } from "lucide-react";
import Link from "next/link";
import { Suspense } from "react";
import { defaultBranding, loadPublicBranding } from "@/lib/branding";

function HomeContent({ appName, appTagline }: { appName: string; appTagline: string }) {
  return (
    <main className="min-h-screen bg-base-100">
      <header className="mx-auto flex h-20 max-w-7xl items-center justify-between px-6">
        <Link href="/" className="flex items-center gap-2.5 font-semibold tracking-tight"><span className="grid size-9 place-items-center rounded-xl bg-primary text-primary-content"><Command size={19} /></span>{appName}</Link>
        <nav className="flex items-center gap-3"><Link href="/auth/login" className="btn btn-ghost btn-sm">Sign in</Link><Link href="/auth/register" className="btn btn-primary btn-sm">Get started <ArrowRight size={15} /></Link></nav>
      </header>
      <section className="mx-auto grid max-w-7xl items-center gap-14 px-6 pb-20 pt-16 lg:grid-cols-[1.05fr_.95fr] lg:pb-28 lg:pt-24">
        <div>
          <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-primary/15 bg-primary/5 px-3 py-1.5 text-xs font-semibold text-primary"><Sparkles size={14} />The workspace starter for your next big thing</div>
          <h1 className="max-w-2xl text-5xl font-semibold leading-[1.08] tracking-[-.045em] sm:text-6xl">Everything your team needs. <span className="text-primary">Nothing it doesn’t.</span></h1>
          <p className="mt-6 max-w-xl text-lg leading-8 text-base-content/65">{appTagline} A secure, beautifully adaptable SaaS foundation with authentication, team roles, real-time branding, and a dashboard that’s ready for your product.</p>
          <div className="mt-9 flex flex-wrap gap-3"><Link href="/auth/register" className="btn btn-primary px-6">Build your workspace <ArrowRight size={17} /></Link><Link href="/auth/login" className="btn btn-ghost">Explore the dashboard</Link></div>
          <div className="mt-10 flex flex-wrap gap-x-6 gap-y-3 text-xs text-base-content/55">{["Secure sessions", "Role-based access", "Your brand, everywhere"].map((item) => <span key={item} className="flex items-center gap-2"><Check size={14} className="text-success" />{item}</span>)}</div>
        </div>
        <div className="relative">
          <div className="absolute -inset-8 rounded-[2.5rem] bg-gradient-to-br from-primary/10 via-transparent to-secondary/10 blur-2xl" />
          <div className="relative overflow-hidden rounded-3xl border border-base-300 bg-base-100 shadow-2xl shadow-primary/10">
            <div className="flex items-center justify-between border-b border-base-200 px-5 py-4"><div className="flex items-center gap-2"><span className="size-2.5 rounded-full bg-error/70" /><span className="size-2.5 rounded-full bg-warning/70" /><span className="size-2.5 rounded-full bg-success/70" /></div><span className="text-[11px] text-base-content/40">northstar.app / overview</span><span className="size-5" /></div>
            <div className="grid grid-cols-[150px_1fr] sm:grid-cols-[175px_1fr]">
              <div className="border-r border-base-200 bg-base-200/30 p-3"><div className="mb-7 flex items-center gap-2 px-2 py-3 text-xs font-bold"><span className="grid size-6 place-items-center rounded-md bg-primary text-primary-content"><Command size={13} /></span>Northstar</div>{["Overview", "Projects", "Team", "Settings"].map((label, index) => <div key={label} className={`mb-1 flex items-center gap-2 rounded-lg px-2 py-2 text-[11px] ${index === 0 ? "bg-primary/10 font-semibold text-primary" : "text-base-content/55"}`}>{[<Layers3 key="a" size={13} />, <Command key="b" size={13} />, <UsersRound key="c" size={13} />, <ShieldCheck key="d" size={13} />][index]}{label}</div>)}</div>
              <div className="p-4 sm:p-6"><div className="mb-5 flex items-start justify-between"><div><p className="text-[10px] text-base-content/45">MONDAY, MAY 12</p><p className="mt-1 text-sm font-semibold">Good morning, Alex</p></div><div className="avatar avatar-placeholder"><div className="flex size-7 items-center justify-center rounded-full bg-primary/10 text-[10px] leading-none text-primary">A</div></div></div><div className="grid grid-cols-2 gap-3">{[["Active users", "2,840", "+12.8%"], ["Projects", "18", "+3 this week"]].map(([label, value, trend]) => <div key={label} className="rounded-xl border border-base-200 p-3"><p className="text-[10px] text-base-content/50">{label}</p><p className="mt-2 text-xl font-semibold">{value}</p><p className="mt-1 text-[9px] text-success">{trend}</p></div>)}</div><div className="mt-4 rounded-xl border border-base-200 p-3"><div className="flex justify-between"><p className="text-[10px] font-semibold">Team activity</p><span className="text-[9px] text-base-content/45">Last 7 days</span></div><div className="mt-4 flex h-20 items-end gap-2">{[38, 58, 46, 74, 54, 88, 65, 92, 63, 76, 49, 82].map((height, index) => <span key={index} className={`flex-1 rounded-t-sm ${index === 7 ? "bg-primary" : "bg-primary/20"}`} style={{ height: `${height}%` }} />)}</div></div><div className="mt-4 flex items-center gap-3 rounded-xl bg-success/5 p-3"><span className="grid size-7 place-items-center rounded-full bg-success/10 text-success"><ShieldCheck size={14} /></span><span className="text-[10px]"><b className="block">Your workspace is protected</b><span className="text-base-content/50">All systems running as they should.</span></span></div></div>
            </div>
          </div>
        </div>
      </section>
      <section className="border-y border-base-200 bg-base-200/30"><div className="mx-auto grid max-w-7xl gap-5 px-6 py-10 md:grid-cols-3">{[[ShieldCheck, "Security from day one", "Sessions, refresh rotation, and role-based access are ready."], [Palette, "A brand that feels like yours", "Make every screen your own with instant palette and logo updates."], [UsersRound, "Built for real teams", "Thoughtful user, profile, and device management in one place."]].map(([Icon, title, copy]) => <article key={String(title)} className="rounded-2xl border border-base-300 bg-base-100 p-5"><Icon size={20} className="text-primary" /><h2 className="mt-4 font-semibold">{String(title)}</h2><p className="mt-2 text-sm leading-6 text-base-content/60">{String(copy)}</p></article>)}</div></section>
      <footer className="mx-auto flex max-w-7xl flex-col justify-between gap-4 px-6 py-7 text-xs text-base-content/45 sm:flex-row"><span>© 2026 Northstar workspace</span><span>FastAPI · Next.js · PostgreSQL</span></footer>
    </main>
  );
}

async function BrandedHome() {
  const branding = await loadPublicBranding();
  return <HomeContent appName={branding.app_name} appTagline={branding.app_tagline} />;
}

export default function Home() {
  return (
    <Suspense fallback={<HomeContent appName={defaultBranding.app_name} appTagline={defaultBranding.app_tagline} />}>
      <BrandedHome />
    </Suspense>
  );
}
