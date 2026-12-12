"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Activity, CircleUserRound, LoaderCircle, Trash2 } from "lucide-react";
import { apiRequest } from "@/lib/api/client";
import { useAuth } from "@/providers/auth-provider";

type AuditLog = {
  id: string;
  user_id: string | null;
  user_name: string | null;
  action: string;
  entity_type: string;
  entity_id: string;
  created_at: string;
};

export default function AuditPage() {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const { data, isLoading, error } = useQuery({
    queryKey: ["audit-logs"],
    queryFn: () => apiRequest<{ items: AuditLog[] }>("/dashboard/audit-logs?limit=50"),
  });
  const clearLogs = useMutation({
    mutationFn: () =>
      apiRequest<{ deleted_count: number }>("/dashboard/audit-logs", {
        method: "DELETE",
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["audit-logs"] }),
  });

  const handleClearLogs = () => {
    if (
      window.confirm(
        "Permanently delete all audit logs? The clear action itself will be retained in the audit log.",
      )
    ) {
      clearLogs.mutate();
    }
  };

  return <div className="space-y-7">
    <div className="flex flex-wrap items-end justify-between gap-4"><div><p className="text-sm text-base-content/50">Workspace administration</p><h1 className="mt-1 text-3xl font-semibold">Audit activity</h1><p className="mt-2 text-sm text-base-content/55">A record of important events across your workspace.</p></div>{user?.role === "SUPER_ADMIN" && <button className="btn btn-error btn-sm" type="button" onClick={handleClearLogs} disabled={clearLogs.isPending || !data?.items.length}>{clearLogs.isPending ? <LoaderCircle className="animate-spin" size={16} /> : <Trash2 size={16} />}{clearLogs.isPending ? "Clearing..." : "Clear all logs"}</button>}</div>
    {error && <div role="alert" className="alert alert-error">{error.message}</div>}
    {clearLogs.error && <div role="alert" className="alert alert-error">{clearLogs.error.message}</div>}
    {clearLogs.isSuccess && <div role="status" className="alert alert-success">Cleared {clearLogs.data.deleted_count} audit log entries. The clear action was recorded.</div>}
    <section className="rounded-2xl border border-base-300 bg-base-100">
      <div className="flex items-center gap-3 border-b border-base-200 p-5"><span className="grid size-9 place-items-center rounded-xl bg-primary/10 text-primary"><Activity size={17} /></span><div><h2 className="font-semibold">Recent events</h2><p className="text-xs text-base-content/50">Latest 50 account and configuration actions</p></div></div>
      {isLoading ? <div className="grid min-h-40 place-items-center"><span className="loading loading-spinner text-primary" /></div> : !data?.items.length ? <p className="p-8 text-center text-sm text-base-content/50">No activity recorded yet.</p> : <ul className="divide-y divide-base-200">{data.items.map((row) => <li key={row.id} className="flex items-center gap-3 px-5 py-4"><span className="grid size-9 shrink-0 place-items-center rounded-full bg-base-200 text-base-content/55"><CircleUserRound size={17} /></span><div className="min-w-0 flex-1"><p className="truncate text-sm font-medium">{row.action.replaceAll(".", " ").replaceAll("_", " ")}</p><p className="mt-1 truncate text-xs text-base-content/50">{row.user_name || "System"}{row.entity_type && ` · ${row.entity_type}`}{row.entity_id && ` · ${row.entity_id}`}</p></div><time className="shrink-0 text-xs text-base-content/45">{new Date(row.created_at).toLocaleString()}</time></li>)}</ul>}
    </section>
  </div>;
}
