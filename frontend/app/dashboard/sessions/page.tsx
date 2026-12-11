"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { LaptopMinimal, MapPin, Monitor, ShieldCheck, Smartphone, Trash2 } from "lucide-react";
import { apiRequest } from "@/lib/api/client";

type Session = {
  id: string;
  device_info: string;
  user_agent: string;
  ip_address: string;
  last_active: string;
  created_at: string;
  current: boolean;
};

export default function SessionsPage() {
  const queryClient = useQueryClient();
  const { data, isLoading, error } = useQuery({
    queryKey: ["sessions"],
    queryFn: () => apiRequest<{ items: Session[] }>("/sessions"),
  });
  const revoke = useMutation({
    mutationFn: (id: string) => apiRequest(`/sessions/${id}`, { method: "DELETE" }),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ["sessions"] }),
  });
  const revokeOthers = useMutation({
    mutationFn: () => apiRequest("/sessions/logout-others", { method: "POST" }),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ["sessions"] }),
  });
  const sessions = data?.items ?? [];

  return <div className="mx-auto max-w-4xl space-y-7">
    <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end"><div><p className="text-sm text-base-content/50">Account security</p><h1 className="mt-1 text-3xl font-semibold">Active sessions</h1><p className="mt-2 text-sm text-base-content/55">Review devices with access to your account and sign out anything unfamiliar.</p></div><button className="btn btn-outline btn-sm" disabled={revokeOthers.isPending || sessions.length <= 1} onClick={() => revokeOthers.mutate()}>Sign out other devices</button></div>
    {error && <div role="alert" className="alert alert-error">{error.message}</div>}
    {revoke.error && <div role="alert" className="alert alert-error">{revoke.error.message}</div>}
    {isLoading ? <div className="grid min-h-40 place-items-center"><span className="loading loading-spinner text-primary" /></div> : sessions.length === 0 ? <div className="rounded-2xl border border-base-300 bg-base-100 p-10 text-center"><ShieldCheck className="mx-auto text-base-content/35" /><h2 className="mt-3 font-semibold">No active sessions found</h2></div> :
      <div className="space-y-3">{sessions.map((session) => <article key={session.id} className="flex flex-col gap-4 rounded-2xl border border-base-300 bg-base-100 p-5 sm:flex-row sm:items-center"><span className="grid size-11 shrink-0 place-items-center rounded-xl bg-primary/10 text-primary">{/mobile|android|iphone/i.test(session.user_agent) ? <Smartphone size={20} /> : <Monitor size={20} />}</span><div className="min-w-0 flex-1"><div className="flex flex-wrap items-center gap-2"><h2 className="truncate font-medium">{session.device_info || "Unknown device"}</h2>{session.current && <span className="badge badge-success badge-sm">This device</span>}</div><p className="mt-1 truncate text-xs text-base-content/50">{session.user_agent || "Browser details unavailable"}</p><p className="mt-2 flex items-center gap-3 text-xs text-base-content/45"><span className="flex items-center gap-1"><MapPin size={12} />{session.ip_address || "Location unavailable"}</span><span className="flex items-center gap-1"><LaptopMinimal size={12} />Last active {new Date(session.last_active).toLocaleString()}</span></p></div>{!session.current && <button className="btn btn-ghost btn-sm text-error" aria-label="Revoke session" onClick={() => revoke.mutate(session.id)} disabled={revoke.isPending}><Trash2 size={16} />Revoke</button>}</article>)}</div>}
    <p className="text-xs leading-5 text-base-content/45">If you don’t recognize a device, revoke its session and update your password.</p>
  </div>;
}
