"use client";

import { ShieldCheck, Sparkles } from "lucide-react";
import Link from "next/link";
import { useTheme } from "@/providers/theme-provider";

export function AuthLayout({ children }: { children: React.ReactNode }) {
  const { branding } = useTheme();
  return (
    <main className="grid min-h-screen bg-base-100 lg:grid-cols-[1fr_0.92fr]">
      <section className="relative hidden overflow-hidden bg-slate-950 p-12 text-white lg:flex lg:flex-col lg:justify-between">
        <div className="absolute -left-24 top-1/4 size-96 rounded-full bg-blue-500/20 blur-[100px]" />
        <div className="absolute -bottom-28 right-0 size-96 rounded-full bg-violet-500/20 blur-[110px]" />
        <Link href="/" className="relative flex items-center gap-3 text-lg font-semibold"><span className="grid size-10 place-items-center rounded-xl bg-white/10"><ShieldCheck size={22} /></span>{branding.app_name}</Link>
        <div className="relative max-w-xl">
          <div className="mb-7 inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/5 px-3 py-1.5 text-xs text-white/70"><Sparkles size={14} className="text-blue-300" />A more considered way to work</div>
          <h2 className="text-5xl font-semibold leading-[1.12] tracking-tight">{branding.app_tagline || "Give your team a place to do its best work."}</h2>
          <p className="mt-6 max-w-md text-base leading-7 text-white/55">Bring people, projects, and the details that matter into one calm, secure workspace.</p>
          <div className="mt-10 flex items-center gap-4 text-sm text-white/65"><span className="flex -space-x-2">{["A", "M", "J"].map((letter) => <span key={letter} className="grid size-8 place-items-center rounded-full border-2 border-slate-950 bg-white/10 text-xs">{letter}</span>)}</span><span>Made for teams that care about the details.</span></div>
        </div>
        <p className="relative text-xs text-white/35">Secure by design · Your workspace, your rules</p>
      </section>
      <section className="flex items-center justify-center px-6 py-12">
        <div className="w-full max-w-[420px]">{children}</div>
      </section>
    </main>
  );
}
